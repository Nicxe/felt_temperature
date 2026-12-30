"""Check source attribute contracts without importing Home Assistant Core."""

from enum import StrEnum
from importlib import import_module
from pathlib import Path
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import Mock, patch

COMPONENT = (
    Path(__file__).resolve().parents[1] / "custom_components" / "felt_temperature"
)


class Platform(ModuleType):
    """Fail if the sensor tries to read any deprecated platform constants."""

    def __getattr__(self, name):
        if name.startswith("ATTR_"):
            raise AssertionError(f"Deprecated platform constant: {name}")
        raise AttributeError(name)


def load_sensor(*, states: bool, capabilities: bool):
    """Load a fresh sensor module using only the platform exports under test."""
    climate = Platform("homeassistant.components.climate")
    climate.DOMAIN = "climate"
    weather = Platform("homeassistant.components.weather")
    weather.DOMAIN = "weather"
    if states:
        climate.ClimateEntityStateAttribute = StrEnum(
            "ClimateEntityStateAttribute",
            {
                "CURRENT_TEMPERATURE": "current_temperature",
                "CURRENT_HUMIDITY": "current_humidity",
            },
        )
        weather.WeatherEntityStateAttribute = StrEnum(
            "WeatherEntityStateAttribute",
            {
                "TEMPERATURE": "temperature",
                "HUMIDITY": "humidity",
                "WIND_SPEED": "wind_speed",
            },
        )
        # Core 2026.9–11 exported this enum before it gained TEMPERATURE_UNIT.
        climate.ClimateEntityCapabilityAttribute = StrEnum(
            "ClimateEntityCapabilityAttribute", {"MIN_TEMP": "min_temp"}
        )
    if capabilities:
        climate.ClimateEntityCapabilityAttribute = StrEnum(
            "ClimateEntityCapabilityAttribute", {"TEMPERATURE_UNIT": "temperature_unit"}
        )
        weather.WeatherEntityCapabilityAttribute = StrEnum(
            "WeatherEntityCapabilityAttribute",
            {
                "TEMPERATURE_UNIT": "temperature_unit",
                "WIND_SPEED_UNIT": "wind_speed_unit",
            },
        )

    package = ModuleType("isolated_felt_temperature")
    package.__path__ = [str(COMPONENT)]
    modules = {
        package.__name__: package,
        climate.__name__: climate,
        weather.__name__: weather,
        "homeassistant.components.sensor": Mock(SensorEntity=object),
        "homeassistant.config_entries": Mock(),
        "homeassistant.const": Mock(
            STATE_UNKNOWN="unknown", STATE_UNAVAILABLE="unavailable"
        ),
        "homeassistant.core": Mock(split_entity_id=lambda value: value.split(".")),
        "homeassistant.helpers.entity": Mock(),
        "homeassistant.helpers.entity_platform": Mock(),
        "homeassistant.helpers.event": Mock(),
        "homeassistant.util.unit_conversion": Mock(),
    }
    with patch.dict("sys.modules", modules):
        module = import_module(f"{package.__name__}.sensor")
        for platform in (climate, weather):
            for name in vars(platform):
                if name == "ClimateEntityCapabilityAttribute":
                    if capabilities:
                        assert (
                            module.CLIMATE_TEMPERATURE_UNIT
                            is climate.ClimateEntityCapabilityAttribute.TEMPERATURE_UNIT
                        )
                elif name.endswith("Attribute"):
                    assert getattr(module, name) is getattr(platform, name)
        return module


class AttributeTests(unittest.TestCase):
    def test_weather_and_climate(self):
        """Both old and new exports must resolve real state keys and units."""
        for states, capabilities in [(True, True), (True, False), (False, False)]:
            with self.subTest(states=states, capabilities=capabilities):
                module = load_sensor(states=states, capabilities=capabilities)
                sensor = module.FeltTemperatureSensor("Feels like", [], "test")
                sensor.hass = SimpleNamespace(
                    states={
                        "weather.home": SimpleNamespace(
                            entity_id="weather.home",
                            attributes={
                                "temperature": 68,
                                "temperature_unit": "°F",
                                "humidity": 55,
                                "wind_speed": 18,
                                "wind_speed_unit": "km/h",
                            },
                        ),
                        "climate.home": SimpleNamespace(
                            entity_id="climate.home",
                            attributes={
                                "current_temperature": 21,
                                "temperature_unit": "°C",
                                "current_humidity": 49,
                                "temperature": 25,
                                "humidity": 60,
                            },
                        ),
                    }
                )
                module.TemperatureConverter.convert.side_effect = lambda value, *_: (
                    value
                )
                module.SpeedConverter.convert.return_value = 5
                self.assertEqual(sensor._get_temperature("weather.home"), 68)
                module.TemperatureConverter.convert.assert_called_with(
                    68, "°F", module.UnitOfTemperature.CELSIUS
                )
                self.assertEqual(sensor._get_humidity("weather.home"), 55)
                self.assertEqual(sensor._get_wind_speed("weather.home"), 5)
                module.SpeedConverter.convert.assert_called_with(
                    18, "km/h", module.UnitOfSpeed.METERS_PER_SECOND
                )
                self.assertEqual(sensor._get_temperature("climate.home"), 21)
                module.TemperatureConverter.convert.assert_called_with(
                    21, "°C", module.UnitOfTemperature.CELSIUS
                )
                self.assertEqual(sensor._get_humidity("climate.home"), 49)
                sensor.hass.states["weather.home"].attributes.clear()
                self.assertIsNone(sensor._get_temperature("weather.home"))
                self.assertIsNone(sensor._get_humidity("weather.home"))
                self.assertIsNone(sensor._get_wind_speed("weather.home"))


if __name__ == "__main__":
    unittest.main()
