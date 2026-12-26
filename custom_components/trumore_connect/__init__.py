"""The Trumore (Togg) integration."""
from __future__ import annotations

from datetime import timedelta
from urllib.parse import urlparse

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv

from .const import DOMAIN, PROBE_HOSTS
from .coordinator import TrumoreConfigEntry, TrumoreCoordinator, scan_interval_minutes
from .trumore_api import TrumoreApiError

PLATFORMS: list[Platform] = [
    Platform.SENSOR,
    Platform.DEVICE_TRACKER,
    Platform.SWITCH,
    Platform.NUMBER,
]

type TrumoreEntry = TrumoreConfigEntry

PROBE_SCHEMA = vol.Schema(
    {
        vol.Required("url"): cv.url,
        vol.Optional("params"): dict,
    }
)


def _async_probe_service(hass: HomeAssistant) -> None:
    """Register the read-only api_probe service once per instance."""
    if hass.services.has_service(DOMAIN, "api_probe"):
        return

    async def _api_probe(call: ServiceCall) -> dict:
        url = call.data["url"]
        parsed = urlparse(url)
        if parsed.scheme != "https" or parsed.hostname not in PROBE_HOSTS:
            raise HomeAssistantError(f"api_probe: host not allowed: {parsed.hostname}")
        loaded = [
            entry
            for entry in hass.config_entries.async_entries(DOMAIN)
            if getattr(entry, "runtime_data", None)
        ]
        if not loaded:
            raise HomeAssistantError("api_probe: no loaded Trumore entry")
        try:
            data = await loaded[0].runtime_data.client.probe_get(url, call.data.get("params"))
        except TrumoreApiError as err:
            return {"error": str(err)}
        except Exception as err:  # noqa: BLE001  (report transport failures to the caller)
            return {"error": str(err)}
        return data

    hass.services.async_register(
        DOMAIN,
        "api_probe",
        _api_probe,
        schema=PROBE_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )


async def async_setup_entry(hass: HomeAssistant, entry: TrumoreConfigEntry) -> bool:
    """Set up Trumore from a config entry."""
    coordinator = TrumoreCoordinator(hass, entry)
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator

    # apply interval changes from the options dialog without a reload
    async def _options_updated(_: HomeAssistant, updated: TrumoreConfigEntry) -> None:
        coordinator.update_interval = timedelta(minutes=scan_interval_minutes(updated))

    entry.async_on_unload(entry.add_update_listener(_options_updated))

    _async_probe_service(hass)
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: TrumoreConfigEntry) -> bool:
    """Unload a config entry."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        entry.runtime_data = None
    return unloaded
