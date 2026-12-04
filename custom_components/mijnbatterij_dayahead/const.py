"""Constants for the MijnBatterij.nl Day-Ahead integration."""

DOMAIN = "mijnbatterij_dayahead"

API_URL = "https://api.mijnbatterij.nl/api/live"
DEFAULT_INTERVAL_MINUTES = 5
DEFAULT_POWER_UNIT = "kw"
POWER_UNITS = ("kw", "w")

CONF_API_TOKEN = "api_token"
CONF_BATTERY_POWER = "battery_power_entity"
CONF_GRID_POWER = "grid_power_entity"
CONF_POWER_UNIT = "power_unit"
CONF_BUY_PRICE = "buy_price_entity"
CONF_SELL_PRICE = "sell_price_entity"
CONF_BATTERY_SOC = "battery_soc_entity"
CONF_CHARGED_TODAY = "charged_today_entity"
CONF_DISCHARGED_TODAY = "discharged_today_entity"
CONF_SOLAR_TODAY = "solar_today_entity"
CONF_GRID_IMPORT_TODAY = "grid_import_today_entity"
CONF_GRID_EXPORT_TODAY = "grid_export_today_entity"
CONF_INTERVAL_MINUTES = "interval_minutes"
