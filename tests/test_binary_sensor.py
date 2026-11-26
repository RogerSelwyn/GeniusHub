"""Tests for the Geniushub binary sensor platform."""

from unittest.mock import patch

import pytest
from pytest_homeassistant.common import MockConfigEntry, snapshot_platform
from syrupy.assertion import SnapshotAssertion

from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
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
    """Test the creation of the Genius Hub binary sensors."""
    with patch("custom_components.geniushub_alt.PLATFORMS", [Platform.BINARY_SENSOR]):
        await setup_integration(hass, mock_cloud_config_entry)

    await snapshot_platform(hass, entity_registry, snapshot, mock_cloud_config_entry.entry_id)
    device_registry = dr.async_get(hass)
    devices = dr.async_entries_for_config_entry(device_registry, mock_cloud_config_entry.entry_id)
    assert len(devices) == 16


@pytest.mark.usefixtures("mock_geniushub_local")
async def test_local_all_sensors(
    hass: HomeAssistant,
    mock_local_config_entry: MockConfigEntry,
    entity_registry: er.EntityRegistry,
    snapshot: SnapshotAssertion,
) -> None:
    """Test the creation of the Genius Hub binary sensors."""
    with patch("custom_components.geniushub_alt.PLATFORMS", [Platform.BINARY_SENSOR]):
        await setup_integration(hass, mock_local_config_entry)

    await snapshot_platform(hass, entity_registry, snapshot, mock_local_config_entry.entry_id)
