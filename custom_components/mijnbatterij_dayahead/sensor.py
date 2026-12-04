"""Sensor platform for the MijnBatterij.nl Day-Ahead integration."""
from __future__ import annotations

from datetime import datetime, timezone
import logging

from homeassistant.components.sensor import (
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.event import async_track_state_change_event, async_track_time_change

from .const import (
    CONF_BATTERY_POWER,
    CONF_BUY_PRICE,
    CONF_GRID_POWER,
    CONF_POWER_UNIT,
    CONF_SELL_PRICE,
    DEFAULT_POWER_UNIT,
    DOMAIN,
)

_LOGGER = logging.getLogger(__name__)


def _float_state(hass: HomeAssistant, entity_id: str | None) -> float:
    """Safely read a float state from Home Assistant."""
    if not entity_id:
        return 0.0
    state = hass.states.get(entity_id)
    if state is None or state.state in ("unknown", "unavailable", "none", ""):
        return 0.0
    try:
        return float(state.state)
    except (ValueError, TypeError):
        return 0.0


def _calculate_powers(
    bat_power: float, grid_power: float, buy_price: float, sell_price: float
) -> tuple[float, float]:
    """Return (financial_power_eur_h, savings_power_eur_h)."""
    if bat_power > 0:
        financial_power = -bat_power * buy_price
        savings_power = 0.0
    elif bat_power < 0:
        discharge_kw = -bat_power
        export_kw = -grid_power if grid_power < 0 else 0.0
        bat_to_grid = min(discharge_kw, export_kw)
        bat_to_home = discharge_kw - bat_to_grid
        savings_power = bat_to_home * buy_price
        financial_power = (bat_to_grid * sell_price) + savings_power
    else:
        financial_power = 0.0
        savings_power = 0.0

    return round(financial_power, 4), round(savings_power, 4)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up sensors for MijnBatterij.nl Day-Ahead."""
    config = {**entry.data, **entry.options}

    financial_power_sensor = BatteryPowerEuroSensor(
        hass=hass,
        entry=entry,
        unique_id=f"{entry.entry_id}_financial_power",
        name="Batterij Financieel Vermogen",
        mode="financial",
        config=config,
    )
    savings_power_sensor = BatteryPowerEuroSensor(
        hass=hass,
        entry=entry,
        unique_id=f"{entry.entry_id}_savings_power",
        name="Batterij Besparing Vermogen",
        mode="savings",
        config=config,
    )

    result_total_sensor = BatteryIntegratedEuroSensor(
        hass=hass,
        entry=entry,
        unique_id=f"{entry.entry_id}_result_total",
        name="Batterij Resultaat Totaal",
        source_sensor=financial_power_sensor,
        daily_name="Batterij Resultaat Vandaag",
        daily_unique_id=f"{entry.entry_id}_result_today",
        async_add_entities=async_add_entities,
    )
    savings_total_sensor = BatteryIntegratedEuroSensor(
        hass=hass,
        entry=entry,
        unique_id=f"{entry.entry_id}_savings_total",
        name="Batterij Besparing Totaal",
        source_sensor=savings_power_sensor,
        daily_name="Batterij Besparing Vandaag",
        daily_unique_id=f"{entry.entry_id}_savings_today",
        async_add_entities=async_add_entities,
    )

    async_add_entities(
        [
            financial_power_sensor,
            savings_power_sensor,
            result_total_sensor,
            savings_total_sensor,
        ]
    )

    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = {
        "result_today_entity": result_total_sensor.daily_sensor,
        "result_total_entity": result_total_sensor,
        "savings_today_entity": savings_total_sensor.daily_sensor,
    }


class BatteryPowerEuroSensor(SensorEntity):
    """Live financial or savings power in €/h."""

    _attr_has_entity_name = True
    _attr_native_unit_of_measurement = "€/h"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        unique_id: str,
        name: str,
        mode: str,
        config: dict,
    ) -> None:
        self.hass = hass
        self._entry = entry
        self._attr_unique_id = unique_id
        self._attr_name = name
        self._mode = mode
        self._config = config
        self._attr_native_value: float = 0.0

    async def async_added_to_hass(self) -> None:
        """Subscribe to input entities."""
        tracked = [
            entity_id
            for entity_id in (
                self._config.get(CONF_BATTERY_POWER),
                self._config.get(CONF_GRID_POWER),
                self._config.get(CONF_BUY_PRICE),
                self._config.get(CONF_SELL_PRICE),
            )
            if entity_id
        ]

        @callback
        def _handle_change(_event) -> 2None:
            self._recalculate()
            self.async_write_ha_state()

        self._recalculate()
        if tracked:
            self.async_on_remove(
                async_track_state_change_event(self.hass, tracked, _handle_change)
            )

@callback
    def _recalculate(self) -> None:
        scale = 0.001 if self._config.get(CONF_POWER_UNIT, DEFAULT_POWER_UNIT) == "w" else 1.0

        bat_power = _float_state(self.hass, self._config.get(CONF_BATTERY_POWER)) * scale
        grid_power = _float_state(self.hass, self._config.get(CONF_GRID_POWER)) * scale
        buy_price = _float_state(self.hass, self._config.get(CONF_BUY_PRICE))
        sell_price = _float_state(self.hass, self._config.get(CONF_SELL_PRICE))

        fin_power, sav_power = _calculate_powers(
            bat_power, grid_power, buy_price, sell_price
        )
        self._attr_native_value = fin_power if self._mode == "financial" else sav_power

class BatteryDailyEuroSensor(SensorEntity):
    """Daily cumulative euro sensor reset at midnight."""

    _attr_has_entity_name = True
    _attr_native_unit_of_measurement = "EUR"
    _attr_state_class = SensorStateClass.TOTAL

    def __init__(self, unique_id: str, name: str) -> None:
        self._attr_unique_id = unique_id
        self._attr_name = name
        self._attr_native_value: float = 0.0

    @callback
    def add_delta(self, delta: float) -> None:
        """Add integrated euro delta."""
        self._attr_native_value = round((self._attr_native_value or 0.0) + delta, 4)
        if self.hass is not None:
            self.async_write_ha_state()

    @callback
    def reset_daily(self) -> None:
        """Reset daily value at midnight."""
        self._attr_native_value = 0.0
        if self.hass is not None:
            self.async_write_ha_state()


class BatteryIntegratedEuroSensor(SensorEntity):
    """Left-Riemann integrated total euro sensor that also feeds a daily sensor."""

    _attr_has_entity_name = True
    _attr_native_unit_of_measurement = "EUR"
    _attr_state_class = SensorStateClass.TOTAL

    def __init__(
        self,
        hass: HomeAssistant,
        entry: ConfigEntry,
        unique_id: str,
        name: str,
        source_sensor: BatteryPowerEuroSensor,
        daily_name: str,
        daily_unique_id: str,
        async_add_entities: AddEntitiesCallback,
    ) -> None:
        self.hass = hass
        self._entry = entry
        self._attr_unique_id = unique_id
        self._attr_name = name
        self._source_sensor = source_sensor
        self._attr_native_value: float = 0.0
        self._last_power: float = 0.0
        self._last_updated: datetime | None = None
        self.daily_sensor = BatteryDailyEuroSensor(
            unique_id=daily_unique_id,
            name=daily_name,
        )
        async_add_entities([self.daily_sensor])

    async def async_added_to_hass(self) -> None:
        """Start tracking left-Riemann integration and midnight resets."""
        self._last_updated = datetime.now(timezone.utc)
        self._last_power = float(self._source_sensor.native_value or 0.0)

        @callback
        def _handle_source_update(_event) -> None:
            now = datetime.now(timezone.utc)
            if self._last_updated is not None:
                elapsed_hours = (now - self._last_updated).total_seconds() / 3600.0
                if elapsed_hours > 0:
                    # Left-Riemann sum: use previous power over elapsed interval
                    delta = self._last_power * elapsed_hours
                    self._attr_native_value = round(
                        (self._attr_native_value or 0.0) + delta, 4
                    )
                    self.daily_sensor.add_delta(delta)
                    self.async_write_ha_state()
            self._last_power = float(self._source_sensor.native_value or 0.0)
            self._last_updated = now

        @callback
        def _handle_midnight(_now) -> None:
            self.daily_sensor.reset_daily()

        if self._source_sensor.entity_id:
            self.async_on_remove(
                async_track_state_change_event(
                    self.hass, [self._source_sensor.entity_id], _handle_source_update
                )
            )

        self.async_on_remove(
            async_track_time_change(self.hass, _handle_midnight, hour=0, minute=0, second=0)
        )
