from __future__ import annotations

from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DEVICE_TYPE_HUMIDIFIER, DOMAIN, MANUFACTURER
from .coordinator import Air352Coordinator


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator: Air352Coordinator = hass.data[DOMAIN][entry.entry_id]
    entities: list[Air352WaterShortageBinarySensor] = []
    for device in coordinator.devices:
        category = (device.get("categoryKey") or "").lower()
        iot_id = device["iotId"]
        props = coordinator.data.get(iot_id, {}) if coordinator.data else {}
        if category == DEVICE_TYPE_HUMIDIFIER and "surplusWater" in props:
            entities.append(Air352WaterShortageBinarySensor(coordinator, device))
    async_add_entities(entities)


class Air352WaterShortageBinarySensor(
    CoordinatorEntity[Air352Coordinator], BinarySensorEntity
):
    _attr_has_entity_name = True
    _attr_device_class = BinarySensorDeviceClass.PROBLEM
    _attr_icon = "mdi:water-alert-outline"
    _attr_translation_key = "water_shortage"

    def __init__(self, coordinator: Air352Coordinator, device: dict) -> None:
        super().__init__(coordinator)
        self._iot_id = device["iotId"]
        self._attr_unique_id = f"{self._iot_id}_water_shortage"
        info = coordinator.device_infos.get(self._iot_id, {})
        self._attr_device_info = {
            "identifiers": {(DOMAIN, self._iot_id)},
            "name": device.get("productName", "352 Device"),
            "manufacturer": MANUFACTURER,
            "model": info.get("firmwareVersion", device.get("productModel", "")),
            "sw_version": info.get("firmwareVersion"),
            "hw_version": info.get("mac"),
        }

    def _prop_val(self, key: str):
        props = self.coordinator.data.get(self._iot_id, {}) if self.coordinator.data else {}
        prop = props.get(key)
        if prop is None:
            return None
        return prop.get("value") if isinstance(prop, dict) else prop

    @property
    def is_on(self) -> bool | None:
        val = self._prop_val("surplusWater")
        if val is None:
            return None
        try:
            return float(val) <= 0
        except (TypeError, ValueError):
            return None

    @property
    def extra_state_attributes(self) -> dict:
        attrs = {}
        surplus = self._prop_val("surplusWater")
        if surplus is not None:
            attrs["surplus_water"] = surplus
        ext = self._prop_val("extendedWater")
        if ext is not None:
            attrs["extended_water"] = ext
        return attrs

    @property
    def available(self) -> bool:
        return self._iot_id in (self.coordinator.data or {})
