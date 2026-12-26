"""DataUpdateCoordinator for Trumore."""
from __future__ import annotations

from datetime import timedelta
import asyncio
import logging
from functools import partial
from time import monotonic

import aiohttp
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    CONF_MODEL,
    CONF_SCAN_INTERVAL,
    CONF_VIN,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    MIN_SCAN_INTERVAL,
    USER_AGENT,
)
from .remote_control import TrumoreRemoteControl, TrumoreRemoteControlError
from .trumore_api import TrumoreApiError, TrumoreAuthError, TrumoreClient

_LOGGER = logging.getLogger(__name__)

type TrumoreConfigEntry = ConfigEntry[TrumoreCoordinator]

# warranty data is effectively static; refetch once a day
_WARRANTY_TTL = 86400.0
# package subscriptions / appointment list change rarely; refetch every 30 minutes
_SUBSCRIPTIONS_TTL = 1800.0
_APPOINTMENTS_TTL = 1800.0


def scan_interval_minutes(entry: TrumoreConfigEntry) -> int:
    return max(
        MIN_SCAN_INTERVAL,
        int(entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)),
    )


class TrumoreCoordinator(DataUpdateCoordinator[dict]):
    """Poll the Trumore cloud for vehicle telemetry."""

    config_entry: TrumoreConfigEntry

    def __init__(self, hass: HomeAssistant, entry: TrumoreConfigEntry) -> None:
        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=timedelta(minutes=scan_interval_minutes(entry)),
        )
        session: aiohttp.ClientSession = async_get_clientsession(hass)
        self.client = TrumoreClient(session, entry.data["username"], entry.data["password"])
        self._warranty: dict = {}
        self._warranty_at = 0.0
        self._subscriptions: dict = {}
        self._subscriptions_at = 0.0
        self._appointments: dict = {}
        self._appointments_at = 0.0
        # A/C target staged by the number entity, sent with the next start
        self.climate_pending_target: float | None = None
        state = entry.data.get("token_state")
        if state:
            self.client.load_token_state(state)

    async def _async_update_data(self) -> dict:
        try:
            info = await self.client.vehicle_info(self.config_entry.data[CONF_VIN])
        except TrumoreAuthError as err:
            raise ConfigEntryAuthFailed(str(err)) from err
        except TrumoreApiError as err:
            raise UpdateFailed(str(err)) from err

        # persist rotated tokens so restarts don't force a fresh login
        state = self.client.token_state()
        if state != self.config_entry.data.get("token_state"):
            new_data = {**self.config_entry.data, "token_state": state}
            self.hass.config_entries.async_update_entry(self.config_entry, data=new_data)
        data = self.client.extract(info)
        await self._async_data_volume(data)
        await self._async_subscriptions(data)
        await self._async_appointments(data)
        await self._async_warranty_status(data)
        await self._async_climate_status(data)
        return data

    async def _async_data_volume(self, data: dict) -> None:
        """Merge the monthly cellular data volume; failures leave telemetry intact."""
        try:
            payload = await self.client.data_volume(self.config_entry.data[CONF_VIN])
            data.update(self.client.extract_data_volume(payload))
        except Exception as err:  # noqa: BLE001  (keep telemetry alive)
            _LOGGER.debug("data volume unavailable: %s", err)

    async def _async_subscriptions(self, data: dict) -> None:
        """Merge Digital Premium / ADAS package status (cached 30 min)."""
        now = monotonic()
        if self._subscriptions_at and now - self._subscriptions_at < _SUBSCRIPTIONS_TTL:
            data.update(self._subscriptions)
            return
        try:
            fields = self.client.extract_subscriptions(await self.client.subscriptions())
        except Exception as err:  # noqa: BLE001  (keep telemetry alive)
            _LOGGER.debug("subscriptions unavailable: %s", err)
            return
        self._subscriptions = fields
        self._subscriptions_at = now
        data.update(fields)

    async def _async_appointments(self, data: dict) -> None:
        """Merge the latest service/delivery appointment (cached 30 min)."""
        now = monotonic()
        if self._appointments_at and now - self._appointments_at < _APPOINTMENTS_TTL:
            data.update(self._appointments)
            return
        try:
            fields = self.client.extract_appointments(await self.client.appointments())
        except Exception as err:  # noqa: BLE001  (keep telemetry alive)
            _LOGGER.debug("appointments unavailable: %s", err)
            return
        self._appointments = fields
        self._appointments_at = now
        data.update(fields)

    async def _async_warranty_status(self, data: dict) -> None:
        """Merge warranty fields; fetched on first refresh and once a day.

        Warranty dates never move during a HA session, so the insurance
        gateway is not hammered every poll. Failures leave the keys absent.
        """
        now = monotonic()
        if self._warranty_at and now - self._warranty_at < _WARRANTY_TTL:
            data.update(self._warranty)
            return
        try:
            row = await self.client.warranty_info(self.config_entry.data[CONF_VIN])
            fields = self.client.extract_warranties(row)
        except Exception as err:  # noqa: BLE001  (keep telemetry alive)
            _LOGGER.debug("warranty info unavailable: %s", err)
            return
        self._warranty = fields
        self._warranty_at = now
        data.update(fields)

    async def _async_climate_status(self, data: dict) -> None:
        """Merge remote A/C state; failures leave the rest of the data intact."""
        try:
            remote = TrumoreRemoteControl(
                self.client.access_token or "", self.client.device_id()
            )
            status = await self.hass.async_add_executor_job(
                partial(remote.get_status, self.config_entry.data[CONF_VIN])
            )
            data["climate_active"] = status.get("active")
            data["climate_target"] = status.get("target_c")
        except Exception as err:  # noqa: BLE001  (keep telemetry alive)
            _LOGGER.debug("climate status unavailable: %s", err)
            data["climate_active"] = None
            data["climate_target"] = None

    async def async_send_climate(
        self, action: int, target_c: float, *, retry: bool = True
    ) -> bool:
        """Start (1) / stop (0) the remote A/C with a target temperature.

        retry=False sends exactly once and reports whether the vehicle
        acknowledged; the caller's reconcile task owns any resend (the backend
        serializes commands, spamming them makes them all fail).
        """
        await self.client.ensure_auth()
        remote = TrumoreRemoteControl(
            self.client.access_token or "", self.client.device_id()
        )
        vin = self.config_entry.data[CONF_VIN]
        try:
            if retry:
                await self.hass.async_add_executor_job(
                    partial(remote.set_climate, vin, action, target_c)
                )
                return True
            return await self.hass.async_add_executor_job(
                partial(remote.try_climate, vin, action, target_c)
            )
        except TrumoreRemoteControlError as err:
            raise UpdateFailed(f"climate command failed: {err}") from err

    async def async_shutdown(self) -> None:
        await super().async_shutdown()
