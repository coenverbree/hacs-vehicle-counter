"""Constants for the Azure Vehicle Counter integration."""

DOMAIN = "azure_vehicle_counter"

CONF_AZURE_ENDPOINT = "azure_endpoint"
CONF_AZURE_KEY = "azure_key"
CONF_IMAGE_SOURCE_TYPE = "image_source_type"
CONF_IMAGE_FILE_PATH = "image_file_path"
CONF_CAMERA_ENTITY = "camera_entity"
CONF_SCAN_INTERVAL = "scan_interval"
CONF_CONFIDENCE_THRESHOLD = "confidence_threshold"

SOURCE_FILE = "file"
SOURCE_CAMERA = "camera_entity"

# Count keys exposed as individual sensors
COUNT_TYPES = [
    "cars",
    "trucks",
    "buses",
    "motorcycles",
    "bicycles",
    "vans",
    "persons",
]

DEFAULT_NAME = "Vehicle Counter"
DEFAULT_SCAN_INTERVAL = 30
DEFAULT_CONFIDENCE_THRESHOLD = 0.5

# Azure AI Vision 4.0 API version
AZURE_API_VERSION = "2023-10-01"
