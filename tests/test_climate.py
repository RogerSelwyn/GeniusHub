"""Tests for the Geniushub climate platform."""

from unittest.mock import ANY, patch

import pytest
from pytest_homeassistant.common import MockConfigEntry, snapshot_platform
from syrupy.assertion import SnapshotAssertion

from custom_components.geniushub_alt.const import DOMAIN, GeniusHubService
from homeassistant.components.climate import DOMAIN as CLIMATE_DOMAIN, ClimateService
from homeassistant.const import ATTR_ENTITY_ID, Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import device_registry as dr, entity_registry as er

from . import setup_integration


@pytest.mark.usefixtures("mock_geniushub_cloud")
async def test_cloud_all_sensors(
    hass: HomeAssistant,
    mock_cloud_config_entry: MockConfigEntry,
    entity_registry: er.EntityRegistry,
    device_registry: dr.DeviceRegistry,
    snapshot: SnapshotAssertion,
) -> None:
    """Test the creation of the Genius Hub climate entities."""
    with patch("custom_components.geniushub_alt.PLATFORMS", [Platform.CLIMATE]):
        await setup_integration(hass, mock_cloud_config_entry)

    await snapshot_platform(hass, entity_registry, snapshot, mock_cloud_config_entry.entry_id)
    device_registry = dr.async_get(hass)
    devices = dr.async_entries_for_config_entry(device_registry, mock_cloud_config_entry.entry_id)
    assert len(devices) == 13


@pytest.mark.usefixtures("mock_geniushub_local")
async def test_local_all_sensors(
    hass: HomeAssistant,
    mock_local_config_entry: MockConfigEntry,
    entity_registry: er.EntityRegistry,
    snapshot: SnapshotAssertion,
) -> None:
    """Test the creation of the Genius Hub climate entities."""
    with patch("custom_components.geniushub_alt.PLATFORMS", [Platform.CLIMATE]):
        await setup_integration(hass, mock_local_config_entry)

    await snapshot_platform(hass, entity_registry, snapshot, mock_local_config_entry.entry_id)


@pytest.mark.usefixtures("mock_geniushub_cloud")
@pytest.mark.parametrize(
    ("domain", "service", "service_data", "expected_mode"),
    [
        pytest.param(CLIMATE_DOMAIN, ClimateService.SET_HVAC_MODE, {"hvac_mode": "auto"}, "timer", id="set_to_auto"),
        pytest.param(CLIMATE_DOMAIN, ClimateService.SET_HVAC_MODE, {"hvac_mode": "heat"}, "override", id="set_to_heat"),
        pytest.param(
            CLIMATE_DOMAIN, ClimateService.SET_PRESET_MODE, {"preset_mode": "boost"}, "override", id="set_to_boost"
        ),
        pytest.param(DOMAIN, GeniusHubService.SET_ZONE_MODE, {"mode": "timer"}, "timer", id="set_to_timer"),
    ],
)
async def test_set_mode(
    hass: HomeAssistant,
    mock_cloud_config_entry: MockConfigEntry,
    domain: str,
    service: str,
    service_data: dict[str, int],
    expected_mode: str,
) -> None:
    """Test turning on a switch zone overrides it for a duration in seconds."""
    with patch("custom_components.geniushub_alt.PLATFORMS", [Platform.CLIMATE]):
        await setup_integration(hass, mock_cloud_config_entry)

    with patch("geniushubclient.zone.GeniusZone.set_mode", autospec=True) as mock_set_mode:
        await hass.services.async_call(
            domain,
            service,
            {ATTR_ENTITY_ID: "climate.bedroom", **service_data},
            blocking=True,
        )

    mock_set_mode.assert_awaited_once_with(ANY, expected_mode)


@pytest.mark.usefixtures("mock_geniushub_cloud")
@pytest.mark.parametrize(
    ("domain", "service", "service_data", "expected_temperature", "expected_duration"),
    [
        pytest.param(CLIMATE_DOMAIN, ClimateService.SET_TEMPERATURE, {"temperature": 20}, 20, 3600, id="set_to_temp"),
        pytest.param(
            DOMAIN,
            GeniusHubService.SET_ZONE_OVERRIDE,
            {"temperature": 15, "duration": {"minutes": 35}},
            15,
            2100,
            id="set_to_override",
        ),
    ],
)
async def test_set_override(
    hass: HomeAssistant,
    mock_cloud_config_entry: MockConfigEntry,
    domain: str,
    service: str,
    service_data: dict[str, int],
    expected_temperature: str,
    expected_duration: int,
) -> None:
    """Test turning on a switch zone overrides it for a duration in seconds."""
    with patch("custom_components.geniushub_alt.PLATFORMS", [Platform.CLIMATE]):
        await setup_integration(hass, mock_cloud_config_entry)

    with patch("geniushubclient.zone.GeniusZone.set_override", autospec=True) as mock_set_override:
        await hass.services.async_call(
            domain,
            service,
            {ATTR_ENTITY_ID: "climate.bedroom", **service_data},
            blocking=True,
        )

    mock_set_override.assert_awaited_once_with(ANY, expected_temperature, expected_duration)


@pytest.mark.usefixtures("mock_geniushub_cloud")
@pytest.mark.parametrize(
    ("domain", "service", "service_data", "expected_mode"),
    [
        pytest.param(DOMAIN, GeniusHubService.SET_ZONE_MODE, {"mode": "footprint"}, "footprint", id="set_to_footprint"),
    ],
)
async def test_set_footprint_error(
    hass: HomeAssistant,
    mock_cloud_config_entry: MockConfigEntry,
    domain: str,
    service: str,
    service_data: dict[str, int],
    expected_mode: str,
) -> None:
    """Test turning on a switch zone overrides it for a duration in seconds."""
    with patch("custom_components.geniushub_alt.PLATFORMS", [Platform.CLIMATE]):
        await setup_integration(hass, mock_cloud_config_entry)

    with pytest.raises(ServiceValidationError) as exc_info:
        await hass.services.async_call(
            domain,
            service,
            {ATTR_ENTITY_ID: "climate.bedroom", **service_data},
            blocking=True,
        )

    assert str(exc_info.value) == "'climate.bedroom' cannot support footprint mode (it has no PIR)"
