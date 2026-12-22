"""Config flow for Azure Vehicle Counter integration."""
from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.const import CONF_NAME
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import (
    CONF_AZURE_ENDPOINT,
    CONF_AZURE_KEY,
    CONF_CAMERA_ENTITY,
    CONF_CONFIDENCE_THRESHOLD,
    CONF_IMAGE_FILE_PATH,
    CONF_IMAGE_SOURCE_TYPE,
    CONF_SCAN_INTERVAL,
    DEFAULT_CONFIDENCE_THRESHOLD,
    DEFAULT_NAME,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    SOURCE_CAMERA,
    SOURCE_FILE,
)

SCAN_INTERVAL_SELECTOR = selector.NumberSelector(
    selector.NumberSelectorConfig(
        min=5, max=86400, step=1, unit_of_measurement="s",
        mode=selector.NumberSelectorMode.BOX,
    )
)
CONFIDENCE_SELECTOR = selector.NumberSelector(
    selector.NumberSelectorConfig(
        min=0.1, max=1.0, step=0.05, mode=selector.NumberSelectorMode.SLIDER
    )
)

DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_NAME, default=DEFAULT_NAME): str,
        vol.Required(CONF_AZURE_ENDPOINT): selector.TextSelector(
            selector.TextSelectorConfig(type=selector.TextSelectorType.URL)
        ),
        vol.Required(CONF_AZURE_KEY): selector.TextSelector(
            selector.TextSelectorConfig(type=selector.TextSelectorType.PASSWORD)
        ),
        vol.Required(CONF_IMAGE_SOURCE_TYPE, default=SOURCE_FILE): selector.SelectSelector(
            selector.SelectSelectorConfig(
                options=[SOURCE_FILE, SOURCE_CAMERA],
                translation_key=CONF_IMAGE_SOURCE_TYPE,
            )
        ),
        vol.Optional(CONF_IMAGE_FILE_PATH): str,
        vol.Optional(CONF_CAMERA_ENTITY): selector.EntitySelector(
            selector.EntitySelectorConfig(domain="camera")
        ),
        vol.Optional(CONF_SCAN_INTERVAL, default=DEFAULT_SCAN_INTERVAL): SCAN_INTERVAL_SELECTOR,
        vol.Optional(
            CONF_CONFIDENCE_THRESHOLD, default=DEFAULT_CONFIDENCE_THRESHOLD
        ): CONFIDENCE_SELECTOR,
    }
)


class AzureVehicleCounterConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Azure Vehicle Counter."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow handler."""
        return AzureVehicleCounterOptionsFlow()

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        errors: dict[str, str] = {}

        if user_input is not None:
            source_type = user_input[CONF_IMAGE_SOURCE_TYPE]
            if not user_input[CONF_AZURE_ENDPOINT].startswith(("http://", "https://")):
                errors[CONF_AZURE_ENDPOINT] = "invalid_url"
            elif not user_input[CONF_AZURE_KEY].strip():
                errors[CONF_AZURE_KEY] = "invalid_key"
            elif source_type == SOURCE_FILE and not user_input.get(CONF_IMAGE_FILE_PATH):
                errors[CONF_IMAGE_FILE_PATH] = "file_path_required"
            elif source_type == SOURCE_CAMERA and not user_input.get(CONF_CAMERA_ENTITY):
                errors[CONF_CAMERA_ENTITY] = "camera_entity_required"
            else:
                user_input[CONF_SCAN_INTERVAL] = int(user_input[CONF_SCAN_INTERVAL])
                source_id = (
                    user_input[CONF_IMAGE_FILE_PATH]
                    if source_type == SOURCE_FILE
                    else user_input[CONF_CAMERA_ENTITY]
                )
                await self.async_set_unique_id(source_id)
                self._abort_if_unique_id_configured()

                return self.async_create_entry(
                    title=user_input[CONF_NAME], data=user_input
                )

        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(DATA_SCHEMA, user_input),
            errors=errors,
        )


class AzureVehicleCounterOptionsFlow(OptionsFlow):
    """Handle options for Azure Vehicle Counter."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Manage the options."""
        errors: dict[str, str] = {}
        current = {**self.config_entry.data, **self.config_entry.options}

        if user_input is not None:
            source_type = user_input[CONF_IMAGE_SOURCE_TYPE]
            if source_type == SOURCE_FILE and not user_input.get(CONF_IMAGE_FILE_PATH):
                errors[CONF_IMAGE_FILE_PATH] = "file_path_required"
            elif source_type == SOURCE_CAMERA and not user_input.get(CONF_CAMERA_ENTITY):
                errors[CONF_CAMERA_ENTITY] = "camera_entity_required"
            else:
                user_input[CONF_SCAN_INTERVAL] = int(user_input[CONF_SCAN_INTERVAL])
                # Explicitly store cleared optional fields so they override entry.data
                user_input.setdefault(CONF_IMAGE_FILE_PATH, None)
                user_input.setdefault(CONF_CAMERA_ENTITY, None)
                return self.async_create_entry(data=user_input)
            current = {**current, **user_input}

        schema = vol.Schema(
            {
                vol.Required(
                    CONF_IMAGE_SOURCE_TYPE,
                    default=current.get(CONF_IMAGE_SOURCE_TYPE, SOURCE_FILE),
                ): selector.SelectSelector(
                    selector.SelectSelectorConfig(
                        options=[SOURCE_FILE, SOURCE_CAMERA],
                        translation_key=CONF_IMAGE_SOURCE_TYPE,
                    )
                ),
                vol.Optional(
                    CONF_IMAGE_FILE_PATH,
                    description={"suggested_value": current.get(CONF_IMAGE_FILE_PATH)},
                ): str,
                vol.Optional(
                    CONF_CAMERA_ENTITY,
                    description={"suggested_value": current.get(CONF_CAMERA_ENTITY)},
                ): selector.EntitySelector(
                    selector.EntitySelectorConfig(domain="camera")
                ),
                vol.Required(
                    CONF_SCAN_INTERVAL,
                    default=current.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL),
                ): SCAN_INTERVAL_SELECTOR,
                vol.Required(
                    CONF_CONFIDENCE_THRESHOLD,
                    default=current.get(
                        CONF_CONFIDENCE_THRESHOLD, DEFAULT_CONFIDENCE_THRESHOLD
                    ),
                ): CONFIDENCE_SELECTOR,
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema, errors=errors)
