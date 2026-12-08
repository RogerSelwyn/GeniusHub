"""Tests for the Geniushub water heater platform."""

from unittest.mock import ANY, patch

import pytest
from pytest_homeassistant.common import MockConfigEntry, snapshot_platform
from syrupy.assertion import SnapshotAssertion

from custom_components.geniushub_alt.const import DOMAIN, GeniusHubService
from homeassistant.components.water_heater import DOMAIN as WATER_HEATER_DOMAIN, WaterHeaterService
from homeassistant.const import ATTR_ENTITY_ID, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr, entity_registry as er

from . import setup_integration


@pytest.mark.usefixtures("mock_geniushub_cloud")
async def test_cloud_all_water_heaters(
    hass: HomeAssistant,
    mock_cloud_config_entry: MockConfigEntry,
    entity_registry: er.EntityRegistry,
    device_registry: dr.DeviceRegistry,
    snapshot: SnapshotAssertion,
) -> None:
    """Test the creation of the Genius Hub water heater entities."""
    with patch("custom_components.geniushub_alt.PLATFORMS", [Platform.WATER_HEATER]):
        await setup_integration(hass, mock_cloud_config_entry)

    await snapshot_platform(hass, entity_registry, snapshot, mock_cloud_config_entry.entry_id)
    device_registry = dr.async_get(hass)
    devices = dr.async_entries_for_config_entry(device_registry, mock_cloud_config_entry.entry_id)
    assert len(devices) == 13


@pytest.mark.usefixtures("mock_geniushub_cloud")
@pytest.mark.parametrize(
    ("domain", "service", "service_data", "expected_mode"),
    [
        pytest.param(
            WATER_HEATER_DOMAIN,
            WaterHeaterService.SET_OPERATION_MODE,
            {"operation_mode": "auto"},
            "timer",
            id="set_to_auto",
        ),
        pytest.param(
            WATER_HEATER_DOMAIN,
            WaterHeaterService.SET_OPERATION_MODE,
            {"operation_mode": "manual"},
            "override",
            id="set_to_manual",
        ),
        pytest.param(
            DOMAIN, GeniusHubService.SET_ZONE_MODE_WATER_HEATER, {"mode": "timer"}, "timer", id="set_to_timer"
        ),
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
    """Test setting modes on a water heater."""
    with patch("custom_components.geniushub_alt.PLATFORMS", [Platform.WATER_HEATER]):
        await setup_integration(hass, mock_cloud_config_entry)

    with patch("geniushubclient.zone.GeniusZone.set_mode", autospec=True) as mock_set_mode:
        await hass.services.async_call(
            domain,
            service,
            {ATTR_ENTITY_ID: "water_heater.hot_water", **service_data},
            blocking=True,
        )

    mock_set_mode.assert_awaited_once_with(ANY, expected_mode)


@pytest.mark.usefixtures("mock_geniushub_cloud")
@pytest.mark.parametrize(
    ("domain", "service", "service_data", "expected_temperature", "expected_duration"),
    [
        pytest.param(
            WATER_HEATER_DOMAIN, WaterHeaterService.SET_TEMPERATURE, {"temperature": 20}, 20, 3600, id="set_to_temp"
        ),
        pytest.param(
            DOMAIN,
            GeniusHubService.SET_ZONE_OVERRIDE_WATER_HEATER,
            {"temperature": 30, "duration": {"minutes": 35}},
            30,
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
    """Test setting overrides for a duration in seconds on a water heater."""
    with patch("custom_components.geniushub_alt.PLATFORMS", [Platform.WATER_HEATER]):
        await setup_integration(hass, mock_cloud_config_entry)

    with patch("geniushubclient.zone.GeniusZone.set_override", autospec=True) as mock_set_override:
        await hass.services.async_call(
            domain,
            service,
            {ATTR_ENTITY_ID: "water_heater.hot_water", **service_data},
            blocking=True,
        )

    mock_set_override.assert_awaited_once_with(ANY, expected_temperature, expected_duration)
