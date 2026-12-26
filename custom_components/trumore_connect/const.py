"""Constants for the Trumore (Togg) integration."""

DOMAIN = "trumore_connect"

AUTH_BASE = "https://toggid.togg.cloud"
REALM = AUTH_BASE + "/auth/realms/toggid"
CLIENT_ID = "super-app"
REDIRECT_URI = "superapp://prod/callback"
AUTH_EXEC_ID = "e2532009-5929-4219-9c18-350b8f440054"  # e-mail quick-login flow

VEHICLES_URL = "https://navigation-api.togg.cloud/v/api/Vehicles"
VEHICLE_INFO_URL = "https://tva-api.togg.cloud/info/api/v3/VehicleInfo"
DATA_VOLUME_URL = "https://tva-api.togg.cloud/info/api/v1/data-volume"
# `tur` = country code the app uses for the package/appointment endpoints (TR/tr → 400)
SUBSCRIPTIONS_URL = (
    "https://superapp-api.channels.togg.cloud:8443"
    "/integration/api/v2/Package/tur/subscriptions"
)
APPOINTMENTS_URL = (
    "https://superapp-api.channels.togg.cloud:8443"
    "/integration/api/v1/Appointments/tur"
)

# Super-app REST gateway (insurance / warranty / vin-manage family)
WARRANTY_URL = (
    "https://superapp-api.channels.togg.cloud/insurance/api/v1/ExtendedWarranty/SmartDevices"
)

USER_AGENT = "Mozilla/5.0 (Linux; Android 15) Chrome/131"

# Hosts the read-only `api_probe` service may call. The caller supplies path/query only.
PROBE_HOSTS = {
    "tva-api.togg.cloud",
    "navigation-api.togg.cloud",
    "navigation-bff.lbs.togg.cloud",
    "superapp-api.channels.togg.cloud",
}

CONF_VIN = "vin"
CONF_MODEL = "model"

CONF_SCAN_INTERVAL = "scan_interval"  # minutes
DEFAULT_SCAN_INTERVAL = 10
MIN_SCAN_INTERVAL = 10
