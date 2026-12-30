"""Exercise source attributes with Home Assistant's unit converters."""

from homeassistant.helpers import entity_registry as er
import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.felt_temperature.const import DOMAIN, MODE_SEPARATE, MODE_WEATHER


@pytest.mark.parametrize(
    ("source", "mode", "state", "attributes", "temperature_key", "wind", "expected"),
    [
        (
            "weather.test",
            MODE_WEATHER,
            "sunny",
            {
                "temperature": 68,
                "humidity": 50,
                "wind_speed": 18,
                "wind_speed_unit": "km/h",
            },
            "temperature",
            5,
            "16.3",
        ),
        (
            "climate.test",
            MODE_SEPARATE,
            "heat",
            # Setpoints must not replace the measured temperature or humidity.
            {
                "current_temperature": 68,
                "current_humidity": 50,
                "temperature": 80,
                "humidity": 80,
            },
            "current_temperature",
            0,
            "19.8",
        ),
    ],
)
async def test_source_update_and_reload(
    hass, source, mode, state, attributes, temperature_key, wind, expected
):
    """Keep the converted values and entity identity across updates and reload."""
    data = {"name": "Garden", "mode": mode, "temperature_source": source}
    if mode == MODE_SEPARATE:
        data["humidity_source"] = source
    attributes = {**attributes, "temperature_unit": "°F"}
    hass.states.async_set(source, state, attributes)
    entry = MockConfigEntry(domain=DOMAIN, data=data, version=2, title="Garden")
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    entity_id = er.async_get(hass).async_get_entity_id("sensor", DOMAIN, entry.entry_id)
    first = hass.states.get(entity_id)
    assert first.state == expected
    assert first.attributes["temperature_source_value"] == 20
    assert first.attributes["humidity_source_value"] == 50
    assert first.attributes["wind_speed_source_value"] == wind

    hass.states.async_set(source, state, {**attributes, temperature_key: 77})
    await hass.async_block_till_done()
    updated = hass.states.get(entity_id)
    assert updated.attributes["temperature_source_value"] == 25
    assert updated.state != first.state
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(entity_id).state == updated.state
    assert await hass.config_entries.async_unload(entry.entry_id)
