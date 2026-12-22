# Azure AI Vision Vehicle Counter

[![hacs_badge](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://github.com/hacs/integration)
[![Validate](https://github.com/coenverbree/hacs-vehicle-counter/actions/workflows/validate.yml/badge.svg)](https://github.com/coenverbree/hacs-vehicle-counter/actions/workflows/validate.yml)

A Home Assistant custom integration that counts vehicles and people in an image using the
[Azure AI Vision Image Analysis 4.0 API](https://learn.microsoft.com/azure/ai-services/computer-vision/overview-image-analysis).
Images can come from a local file or from any Home Assistant camera entity.

## Features

- Total vehicle count sensor with detailed attributes
- Individual sensors for cars, trucks, buses, motorcycles, bicycles, vans and persons
- Image source: local file or camera entity
- Configurable scan interval and confidence threshold
- Image source, file path and camera can be changed after setup via **Configure**
- UI-based setup (config flow)

## Requirements

- Home Assistant 2024.11 or newer
- An Azure AI Vision (Computer Vision) resource in a
  [region that supports Image Analysis 4.0](https://learn.microsoft.com/azure/ai-services/computer-vision/overview-image-analysis#region-availability)
  — you need its **endpoint** and a **key**

## Installation

### HACS (recommended)

1. In Home Assistant open **HACS** → menu (⋮) → **Custom repositories**.
2. Add `https://github.com/coenverbree/hacs-vehicle-counter` with category **Integration**.
3. Search for **Azure AI Vision Vehicle Counter** and download it.
4. Restart Home Assistant.

[![Open your Home Assistant instance and open a repository inside the Home Assistant Community Store.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=coenverbree&repository=hacs-vehicle-counter&category=integration)

### Manual

Copy `custom_components/azure_vehicle_counter` into your Home Assistant
`config/custom_components/` folder and restart Home Assistant.

## Configuration

Go to **Settings → Devices & services → Add integration** and search for
**Azure AI Vision Vehicle Counter**.

| Field | Description |
| --- | --- |
| Name | Name of the device/sensors (default `Vehicle Counter`) |
| Azure endpoint | e.g. `https://<resource>.cognitiveservices.azure.com` |
| Azure key | Key of your Azure AI Vision resource |
| Image source | `File` or `Camera entity` |
| Image file path | Path to the image when using `File`, e.g. `/config/www/snapshot.jpg` |
| Camera entity | Camera to snapshot when using `Camera entity` |
| Scan interval | Seconds between analyses (default 30) |
| Confidence threshold | Minimum confidence (0.1–1.0, default 0.5) |

> Every update performs one Azure API call. Choose a scan interval that fits your Azure pricing tier.

### Changing settings later

Open **Settings → Devices & services → Azure AI Vision Vehicle Counter → Configure** to change the
image source, image file path, camera entity, scan interval or confidence threshold. The integration
reloads automatically after saving.

## Sensors

| Sensor | Description |
| --- | --- |
| Total vehicles | Sum of all detected vehicles (persons excluded); attributes contain per-type counts, last detection time, image source and detection count |
| Cars / Trucks / Buses / Motorcycles / Bicycles / Vans | Count per vehicle type |
| Persons | Number of detected people |

## Troubleshooting

Enable debug logging to see the raw Azure response:

```yaml
logger:
  logs:
    custom_components.azure_vehicle_counter: debug
```

## License

MIT
