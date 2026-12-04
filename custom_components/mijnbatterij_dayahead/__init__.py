"""The MijnBatterij.nl Day-Ahead integration."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.event import async_track_time_interval

from .const import (
    API_URL,
    CONF_API_TOKEN,
    CONF_BATTERY_SOC,
    CONF_CHARGED_TODAY,
    CONF_DISCHARGED_TODAY,
    CONF_GRID_EXPORT_TODAY,
    CONF_GRID_IMPORT_TODAY,
    CONF_INTERVAL_MINUTES,
    CONF_SOLAR_TODAY,
    DEFAULT_INTERVAL_MINUTES,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)

PLATFORMS: list[Platform] = [Platform.SENSOR]


def _state_or_zero(hass: HomeAssistant, entity_id: str | None) -> float:
    """Read numeric state as float, defaulting to 0.0."""
    if not entity_id:
        return 0.0
    state = hass.states.get(entity_id)
    if state is None or state.state in ("unknown", "unavailable", "none", ""):
        return 0.0
    try:
        return float(state.state)
    except (ValueError, TypeError):
        return 0.0


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up MijnBatterij.nl Day-Ahead from a config entry."""
    hass.data.setdefault(DOMAIN, {})
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    config = {**entry.data, **entry.options}
    interval_minutes = int(config.get(CONF_INTERVAL_MINUTES, DEFAULT_INTERVAL_MINUTES))

    async def _publish_live_data(_now) -> None:
        current_config = {**entry.data, **entry.options}
        token = current_config.get(CONF_API_TOKEN, "").strip()
        if not token:
            _LOGGER.warning("MijnBatterij API token is not set; skipping publish")
            return

        auth_header = token if token.lower().startswith("bearer ") else f"Bearer {token}"

        domain_data = hass.data.get(DOMAIN, {}).get(entry.entry_id, {})
        result_today_ent = domain_data.get("result_today_entity")
        result_total_ent = domain_data.get("result_total_entity")
        savings_today_ent = domain_data.get("savings_today_entity")

        battery_result = round(
            float(getattr(result_today_ent, "native_value", 0.0) or 0.0), 2
        )
        battery_result_total = round(
            float(getattr(result_total_ent, "native_value", 0.0) or 0.0), 2
        )
        battery_savings = round(
            float(getattr(savings_today_ent, "native_value", 0.0) or 0.0), 2
        )

        payload = {
            "timestamp": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "test": False,
            "batteryResult": f"{battery_result:.2f}",
            "batteryResultTotal": f"{battery_result_total:.2f}",
            "batterySavings": f"{battery_savings:.2f}",
            "batteryCharge": str(
                int(round(_state_or_zero(hass, current_config.get(CONF_BATTERY_SOC))))
            ),
            "chargedToday": str(
                _state_or_zero(hass, current_config.get(CONF_CHARGED_TODAY))
            ),
            "dischargedToday": str(
                _state_or_zero(hass, current_config.get(CONF_DISCHARGED_TODAY))
            ),
            "solarKwhGenerated": str(
                _state_or_zero(hass, current_config.get(CONF_SOLAR_TODAY))
            ),
            "gridImportToday": str(
                _state_or_zero(hass, current_config.get(CONF_GRID_IMPORT_TODAY))
            ),
            "gridExportToday": str(
                _state_or_zero(hass, current_config.get(CONF_GRID_EXPORT_TODAY))
            ),
            "mode": "day_ahead",
        }

        headers = {
            "Authorization": auth_header,
            "Accept": "*/*",
            "Content-Type": "application/json",
        }

        session = async_get_clientsession(hass)
        try:
            async with session.post(
                API_URL, json=payload, headers=headers, timeout=15
            ) as resp:
                if resp.status >= 400:
                    body = await resp.text()
                    _LOGGER.error(
                        "Failed to publish to MijnBatterij.nl (%s): %s",
                        resp.status,
                        body,
                    )
        except Exception as err:  # noqa: BLE001
            _LOGGER.error("Error publishing to MijnBatterij.nl: %s", err)

    entry.async_on_unload(
        async_track_time_interval(
            hass,
            _publish_live_data,
            timedelta(minutes=interval_minutes),
        )
    )

    entry.async_on_unload(entry.add_update_listener(_async_update_listener))
    return True


async def _async_update_listener(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Reload entry when options change."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unloaded = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unloaded:
        hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
    return unloaded
