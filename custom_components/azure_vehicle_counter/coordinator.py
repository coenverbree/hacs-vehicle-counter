"""Data update coordinator for Azure Vehicle Counter."""
from __future__ import annotations

import asyncio
import logging
import os
from datetime import timedelta
from typing import Any

import aiohttp

from homeassistant.components.camera import async_get_image
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .const import (
    AZURE_API_VERSION,
    CONF_AZURE_ENDPOINT,
    CONF_AZURE_KEY,
    CONF_CAMERA_ENTITY,
    CONF_CONFIDENCE_THRESHOLD,
    CONF_IMAGE_FILE_PATH,
    CONF_IMAGE_SOURCE_TYPE,
    CONF_SCAN_INTERVAL,
    COUNT_TYPES,
    DEFAULT_CONFIDENCE_THRESHOLD,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    SOURCE_FILE,
)

_LOGGER = logging.getLogger(__name__)

# Maps Azure object names to the count key they increment
OBJECT_TYPE_MAP = {
    "car": "cars",
    "vehicle": "cars",
    "truck": "trucks",
    "bus": "buses",
    "motorcycle": "motorcycles",
    "motorbike": "motorcycles",
    "bicycle": "bicycles",
    "bike": "bicycles",
    "van": "vans",
}


class AzureVehicleCounterCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Fetch images and analyse them with Azure AI Vision."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        """Initialize the coordinator."""
        config = {**entry.data, **entry.options}
        self.azure_endpoint: str = config[CONF_AZURE_ENDPOINT].rstrip("/")
        self.azure_key: str = config[CONF_AZURE_KEY]
        self.image_source_type: str = config[CONF_IMAGE_SOURCE_TYPE]
        self.image_file_path: str | None = config.get(CONF_IMAGE_FILE_PATH)
        self.camera_entity: str | None = config.get(CONF_CAMERA_ENTITY)
        self.confidence_threshold: float = config.get(
            CONF_CONFIDENCE_THRESHOLD, DEFAULT_CONFIDENCE_THRESHOLD
        )
        self.session = async_get_clientsession(hass)

        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(
                seconds=config.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL)
            ),
        )

    async def _async_update_data(self) -> dict[str, Any]:
        """Fetch an image and analyse it."""
        if self.image_source_type == SOURCE_FILE:
            image_data = await self._get_file_image()
        else:
            image_data = await self._get_camera_image()

        result = await self._analyze_image(image_data)
        return self._process_results(result)

    async def _get_file_image(self) -> bytes:
        """Read the image from a local file."""
        if not self.image_file_path:
            raise UpdateFailed("No image file path configured")

        def _read() -> bytes:
            with open(self.image_file_path, "rb") as file:
                return file.read()

        if not await self.hass.async_add_executor_job(
            os.path.isfile, self.image_file_path
        ):
            raise UpdateFailed(f"Image file not found: {self.image_file_path}")
        try:
            return await self.hass.async_add_executor_job(_read)
        except OSError as err:
            raise UpdateFailed(
                f"Error reading image file {self.image_file_path}: {err}"
            ) from err

    async def _get_camera_image(self) -> bytes:
        """Get a snapshot from the configured camera entity."""
        if not self.camera_entity:
            raise UpdateFailed("No camera entity configured")
        try:
            image = await async_get_image(self.hass, self.camera_entity, timeout=10)
        except HomeAssistantError as err:
            raise UpdateFailed(
                f"Error getting image from {self.camera_entity}: {err}"
            ) from err
        return image.content

    async def _analyze_image(self, image_data: bytes) -> dict[str, Any]:
        """Call the Azure AI Vision 4.0 image analysis API."""
        url = f"{self.azure_endpoint}/computervision/imageanalysis:analyze"
        headers = {
            "Ocp-Apim-Subscription-Key": self.azure_key,
            "Content-Type": "application/octet-stream",
        }
        params = {"features": "objects,people", "api-version": AZURE_API_VERSION}

        try:
            async with self.session.post(
                url,
                headers=headers,
                params=params,
                data=image_data,
                timeout=aiohttp.ClientTimeout(total=30),
            ) as response:
                if response.status != 200:
                    error_text = await response.text()
                    raise UpdateFailed(
                        f"Azure API error: {response.status} - {error_text}"
                    )
                result = await response.json()
        except asyncio.TimeoutError as err:
            raise UpdateFailed("Timeout while calling Azure API") from err
        except aiohttp.ClientError as err:
            raise UpdateFailed(f"Error communicating with Azure API: {err}") from err

        _LOGGER.debug("Azure API response: %s", result)
        return result

    def _process_results(self, azure_result: dict[str, Any]) -> dict[str, Any]:
        """Convert the Azure response into vehicle counts."""
        data: dict[str, Any] = {key: 0 for key in COUNT_TYPES}
        data["total_vehicles"] = 0
        data["last_detection_time"] = dt_util.utcnow().isoformat()
        data["detections"] = []

        for obj in azure_result.get("objectsResult", {}).get("values", []):
            # Azure 4.0 returns tags per object; fall back to "name" for compatibility
            tags = obj.get("tags") or [
                {"name": obj.get("name", ""), "confidence": obj.get("confidence", 0)}
            ]
            for tag in tags:
                name = tag.get("name", "").lower()
                confidence = tag.get("confidence", 0)
                if confidence < self.confidence_threshold:
                    continue
                count_key = OBJECT_TYPE_MAP.get(name)
                if count_key:
                    data[count_key] += 1
                    data["total_vehicles"] += 1
                data["detections"].append(
                    {
                        "type": name,
                        "confidence": confidence,
                        "boundingBox": obj.get("boundingBox", {}),
                    }
                )
                break

        for person in azure_result.get("peopleResult", {}).get("values", []):
            confidence = person.get("confidence", 0)
            if confidence < self.confidence_threshold:
                continue
            data["persons"] += 1
            data["detections"].append(
                {
                    "type": "person",
                    "confidence": confidence,
                    "boundingBox": person.get("boundingBox", {}),
                }
            )

        _LOGGER.debug("Detected vehicles and people: %s", data)
        return data
