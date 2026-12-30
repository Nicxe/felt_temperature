"""Use platform enums when available, with stable state keys for older Core."""

from enum import StrEnum

# State and capability enums were introduced in different Core releases.
try:
    from homeassistant.components.climate import ClimateEntityStateAttribute
except ImportError:

    class ClimateEntityStateAttribute(StrEnum):
        CURRENT_HUMIDITY = "current_humidity"
        CURRENT_TEMPERATURE = "current_temperature"


try:
    from homeassistant.components.climate import ClimateEntityCapabilityAttribute

    CLIMATE_TEMPERATURE_UNIT = ClimateEntityCapabilityAttribute.TEMPERATURE_UNIT
except (ImportError, AttributeError):
    # Core 2026.9–11 already has the enum, but it lacks this member.
    CLIMATE_TEMPERATURE_UNIT = "temperature_unit"


try:
    from homeassistant.components.weather import WeatherEntityStateAttribute
except ImportError:

    class WeatherEntityStateAttribute(StrEnum):
        HUMIDITY = "humidity"
        TEMPERATURE = "temperature"
        WIND_SPEED = "wind_speed"


try:
    from homeassistant.components.weather import WeatherEntityCapabilityAttribute
except ImportError:

    class WeatherEntityCapabilityAttribute(StrEnum):
        TEMPERATURE_UNIT = "temperature_unit"
        WIND_SPEED_UNIT = "wind_speed_unit"
