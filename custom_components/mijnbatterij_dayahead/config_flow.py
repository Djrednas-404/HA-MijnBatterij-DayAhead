"""Config flow for the MijnBatterij.nl Day-Ahead integration."""
from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    CONF_API_TOKEN,
    CONF_BATTERY_POWER,
    CONF_BATTERY_SOC,
    CONF_BUY_PRICE,
    CONF_CHARGED_TODAY,
    CONF_DISCHARGED_TODAY,
    CONF_GRID_EXPORT_TODAY,
    CONF_GRID_IMPORT_TODAY,
    CONF_GRID_POWER,
    CONF_INTERVAL_MINUTES,
    CONF_POWER_UNIT,
    CONF_SELL_PRICE,
    CONF_SOLAR_TODAY,
    DEFAULT_INTERVAL_MINUTES,
    DEFAULT_POWER_UNIT,
    DOMAIN,
)


def _build_schema(defaults: dict[str, Any] | None = None) -> vol.Schema:
    """Build the data schema for user setup and options."""
    data = defaults or {}

    return vol.Schema(
        {
            vol.Required(
                CONF_API_TOKEN,
                default=data.get(CONF_API_TOKEN, ""),
            ): selector.TextSelector(
                selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
            ),
            vol.Required(
                CONF_BATTERY_POWER,
                default=data.get(CONF_BATTERY_POWER, ""),
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="sensor", device_class="power")
            ),
            vol.Required(
                CONF_GRID_POWER,
                default=data.get(CONF_GRID_POWER, ""),
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="sensor", device_class="power")
            ),
            vol.Optional(
                CONF_POWER_UNIT,
                default=data.get(CONF_POWER_UNIT, DEFAULT_POWER_UNIT),
            ): selector.SelectSelector(
                selector.SelectSelectorConfig(
                    options=[
                        selector.SelectOptionDict(value="kw", label="kW"),
                        selector.SelectOptionDict(value="w", label="W"),
                    ],
                    mode=selector.SelectSelectorMode.DROPDOWN,
                )
            ),
            vol.Required(
                CONF_BUY_PRICE,
                default=data.get(CONF_BUY_PRICE, ""),
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="sensor")
            ),
            vol.Required(
                CONF_SELL_PRICE,
                default=data.get(CONF_SELL_PRICE, ""),
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="sensor")
            ),
            vol.Required(
                CONF_BATTERY_SOC,
                default=data.get(CONF_BATTERY_SOC, ""),
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="sensor", device_class="battery")
            ),
            vol.Required(
                CONF_CHARGED_TODAY,
                default=data.get(CONF_CHARGED_TODAY, ""),
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="sensor", device_class="energy")
            ),
            vol.Required(
                CONF_DISCHARGED_TODAY,
                default=data.get(CONF_DISCHARGED_TODAY, ""),
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="sensor", device_class="energy")
            ),
            vol.Optional(
                CONF_SOLAR_TODAY,
                default=data.get(CONF_SOLAR_TODAY, ""),
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="sensor", device_class="energy")
            ),
            vol.Optional(
                CONF_GRID_IMPORT_TODAY,
                default=data.get(CONF_GRID_IMPORT_TODAY, ""),
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="sensor", device_class="energy")
            ),
            vol.Optional(
                CONF_GRID_EXPORT_TODAY,
                default=data.get(CONF_GRID_EXPORT_TODAY, ""),
            ): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="sensor", device_class="energy")
            ),
            vol.Optional(
                CONF_INTERVAL_MINUTES,
                default=data.get(CONF_INTERVAL_MINUTES, DEFAULT_INTERVAL_MINUTES),
            ): selector.NumberSelector(
                selector.NumberSelectorConfig(
                    min=1,
                    max=60,
                    step=1,
                    unit_of_measurement="min",
                    mode=selector.NumberSelectorMode.BOX,
                )
            ),
        }
    )


class MijnBatterijDayAheadConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Handle a config flow for MijnBatterij.nl Day-Ahead."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        """Handle the initial step."""
        if user_input is not None:
            await self.async_set_unique_id(DOMAIN)
            self._abort_if_unique_id_configured()

            return self.async_create_entry(
                title="MijnBatterij.nl Day-Ahead",
                data=user_input,
            )

        return self.async_show_form(
            step_id="user",
            data_schema=_build_schema(),
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> MijnBatterijDayAheadOptionsFlow:
        """Create the options flow."""
        return MijnBatterijDayAheadOptionsFlow(config_entry)


class MijnBatterijDayAheadOptionsFlow(config_entries.OptionsFlow):
    """Handle options for MijnBatterij.nl Day-Ahead."""

    def __init__(self, config_entry: config_entries.ConfigEntry) -> None:
        """Initialize options flow."""
        self.config_entry = config_entry

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        """Manage the options."""
        if user_input is not None:
            merged_data = {**self.config_entry.data, **user_input}
            self.hass.config_entries.async_update_entry(
                self.config_entry,
                data=merged_data,
                options=user_input,
            )
            return self.async_create_entry(title="", data=user_input)

        current_values = {**self.config_entry.data, **self.config_entry.options}
        return self.async_show_form(
            step_id="init",
            data_schema=_build_schema(current_values),
        )
