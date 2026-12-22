"""Sensor platform for Azure Vehicle Counter."""
from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_NAME
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceEntryType, DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import AZURE_API_VERSION, COUNT_TYPES, DOMAIN, SOURCE_CAMERA, SOURCE_FILE
from .coordinator import AzureVehicleCounterCoordinator

ICONS = {
    "total_vehicles": "mdi:car-multiple",
    "cars": "mdi:car",
    "trucks": "mdi:truck",
    "buses": "mdi:bus",
    "motorcycles": "mdi:motorbike",
    "bicycles": "mdi:bicycle",
    "vans": "mdi:van-passenger",
    "persons": "mdi:account-multiple",
}


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Azure Vehicle Counter sensors."""
    coordinator: AzureVehicleCounterCoordinator = hass.data[DOMAIN][entry.entry_id]
    entities: list[SensorEntity] = [AzureVehicleCounterSensor(coordinator, entry)]
    entities.extend(
        AzureVehicleTypeSensor(coordinator, entry, count_type)
        for count_type in COUNT_TYPES
    )
    async_add_entities(entities)


class AzureVehicleBaseSensor(
    CoordinatorEntity[AzureVehicleCounterCoordinator], SensorEntity
):
    """Base sensor for Azure Vehicle Counter."""

    _attr_has_entity_name = True
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(
        self, coordinator: AzureVehicleCounterCoordinator, entry: ConfigEntry, key: str
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator)
        self._key = key
        self._attr_unique_id = f"{DOMAIN}_{entry.entry_id}_{key}"
        self._attr_icon = ICONS.get(key, "mdi:car")
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name=entry.data[CONF_NAME],
            manufacturer="Azure AI Vision",
            model="Vehicle Counter v4.0",
            entry_type=DeviceEntryType.SERVICE,
        )

    @property
    def native_value(self) -> int:
        """Return the count."""
        if self.coordinator.data:
            return self.coordinator.data.get(self._key, 0)
        return 0


class AzureVehicleCounterSensor(AzureVehicleBaseSensor):
    """Sensor for total vehicle count."""

    _attr_translation_key = "total_vehicles"
    _attr_native_unit_of_measurement = "vehicles"

    def __init__(
        self, coordinator: AzureVehicleCounterCoordinator, entry: ConfigEntry
    ) -> None:
        """Initialize the sensor."""
        # Keep the original unique_id suffix so existing entities are preserved
        super().__init__(coordinator, entry, "total_vehicles")
        self._attr_unique_id = f"{DOMAIN}_{entry.entry_id}_total"

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """Return additional state attributes."""
        data = self.coordinator.data
        if not data:
            return {}
        coordinator = self.coordinator
        attrs: dict[str, Any] = {key: data.get(key, 0) for key in COUNT_TYPES}
        attrs.update(
            {
                "last_detection": data.get("last_detection_time"),
                "confidence_threshold": coordinator.confidence_threshold,
                "image_source": coordinator.image_source_type,
                "image_path": coordinator.image_file_path
                if coordinator.image_source_type == SOURCE_FILE
                else None,
                "camera_entity": coordinator.camera_entity
                if coordinator.image_source_type == SOURCE_CAMERA
                else None,
                "detection_count": len(data.get("detections", [])),
                "api_version": AZURE_API_VERSION,
            }
        )
        return attrs


class AzureVehicleTypeSensor(AzureVehicleBaseSensor):
    """Sensor for a specific vehicle type count."""

    def __init__(
        self,
        coordinator: AzureVehicleCounterCoordinator,
        entry: ConfigEntry,
        count_type: str,
    ) -> None:
        """Initialize the sensor."""
        super().__init__(coordinator, entry, count_type)
        self._attr_translation_key = count_type
        self._attr_native_unit_of_measurement = count_type
