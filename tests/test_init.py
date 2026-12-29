"""Tests for the Genius Hub component."""

from unittest.mock import AsyncMock, MagicMock

from aiohttp import ClientPayloadError, ClientResponseError
import pytest
from pytest_homeassistant.common import MockConfigEntry

from custom_components.geniushub_alt import DOMAIN, async_remove_config_entry_device
from homeassistant.config_entries import ConfigEntryState
from homeassistant.const import CONF_HOST, CONF_MAC, CONF_PASSWORD, CONF_TOKEN, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr

from . import setup_integration


async def test_cloud_setup(
    hass: HomeAssistant,
    device_registry: dr.DeviceRegistry,
    mock_geniushub_cloud: AsyncMock,
) -> None:
    """Test that the local unique ID is migrated to the entry_id."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="GeniusHub",
        data={
            CONF_TOKEN: "abcdef",
            CONF_MAC: "aa:bb:cc:dd:ee:ff",
        },
        entry_id="1234",
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    device = device_registry.async_get_device_by_identifier(("geniushub_alt", "1234"), entry.entry_id)
    assert device.name == "1234"
    assert device.model == "Cloud API"


async def test_local_setup(
    hass: HomeAssistant,
    device_registry: dr.DeviceRegistry,
    mock_geniushub_cloud: AsyncMock,
) -> None:
    """Test that the local unique ID is migrated to the entry_id."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="GeniusHub",
        data={
            CONF_HOST: "10.0.0.130",
            CONF_USERNAME: "test-username",
            CONF_PASSWORD: "test-password",
        },
        entry_id="1234",
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    device = device_registry.async_get_device_by_identifier(("geniushub_alt", "1234"), entry.entry_id)
    assert device.name == "1234"
    assert device.model == "Local API"


async def test_setup_client_response_error(
    hass: HomeAssistant,
    mock_geniushub_cloud: AsyncMock,
    mock_cloud_config_entry: MockConfigEntry,
) -> None:
    """Test setup fails when the hub responds with an error."""
    mock_geniushub_cloud.update.side_effect = ClientResponseError(
        MagicMock(real_url="https://hub"), (), status=401, message="Unauthorized"
    )
    mock_cloud_config_entry.add_to_hass(hass)

    await hass.config_entries.async_setup(mock_cloud_config_entry.entry_id)
    await hass.async_block_till_done()

    assert mock_cloud_config_entry.state is ConfigEntryState.SETUP_RETRY
    assert mock_cloud_config_entry.reason == "Connection to geniushub failed (unable to update)"


async def test_setup_client_payload_error(
    hass: HomeAssistant,
    mock_geniushub_cloud: AsyncMock,
    mock_cloud_config_entry: MockConfigEntry,
) -> None:
    """Test setup fails when the hub responds with an error."""
    mock_geniushub_cloud.update.side_effect = ClientPayloadError()
    mock_cloud_config_entry.add_to_hass(hass)

    await hass.config_entries.async_setup(mock_cloud_config_entry.entry_id)
    await hass.async_block_till_done()

    assert mock_cloud_config_entry.state is ConfigEntryState.SETUP_RETRY
    assert mock_cloud_config_entry.reason == "Connection to geniushub failed (unable to update)"


async def test_setup_client_timeout_error(
    hass: HomeAssistant,
    mock_geniushub_cloud: AsyncMock,
    mock_cloud_config_entry: MockConfigEntry,
) -> None:
    """Test setup fails when the hub responds with an error."""
    mock_geniushub_cloud.update.side_effect = TimeoutError()
    mock_cloud_config_entry.add_to_hass(hass)

    await hass.config_entries.async_setup(mock_cloud_config_entry.entry_id)
    await hass.async_block_till_done()

    assert mock_cloud_config_entry.state is ConfigEntryState.SETUP_RETRY
    assert mock_cloud_config_entry.reason == "Timeout communicating with GH API"


@pytest.mark.usefixtures("mock_geniushub_local")
async def test_remove_config_entry_device_rejects_active_device(
    hass: HomeAssistant,
    mock_local_config_entry: MockConfigEntry,
    device_registry: dr.DeviceRegistry,
) -> None:
    """Devices still on the hub cannot be removed manually."""

    await setup_integration(hass, mock_local_config_entry)

    device = device_registry.async_get_device_by_identifier(
        (DOMAIN, "aa:bb:cc:dd:ee:ff"), mock_local_config_entry.entry_id
    )
    assert device is not None
    assert not await async_remove_config_entry_device(hass, mock_local_config_entry, device)

    device = device_registry.async_get_device_by_identifier((DOMAIN, "zone-0"), mock_local_config_entry.entry_id)
    assert device is not None
    assert not await async_remove_config_entry_device(hass, mock_local_config_entry, device)

    device = device_registry.async_get_device_by_identifier((DOMAIN, "device-90"), mock_local_config_entry.entry_id)
    assert device is not None
    assert not await async_remove_config_entry_device(hass, mock_local_config_entry, device)


@pytest.mark.usefixtures("mock_geniushub_local")
async def test_remove_config_entry_device_allows_stale_device(
    hass: HomeAssistant,
    mock_local_config_entry: MockConfigEntry,
    device_registry: dr.DeviceRegistry,
) -> None:
    """Devices no longer on the hub can be removed manually."""

    await setup_integration(hass, mock_local_config_entry)

    stale_device = device_registry.async_get_or_create(
        config_entry_id=mock_local_config_entry.entry_id,
        identifiers={(DOMAIN, "zone-999")},
        name="Removed zone",
        manufacturer="GeniusHub",
        model="Test",
        serial_number="Zone Id: 999",
    )
    assert await async_remove_config_entry_device(hass, mock_local_config_entry, stale_device)
