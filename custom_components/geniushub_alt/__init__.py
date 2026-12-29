"""Support for a Genius Hub system."""

from geniushubclient import GeniusHub
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    CONF_HOST,
    CONF_PASSWORD,
    CONF_TOKEN,
    CONF_USERNAME,
    Platform,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv, device_registry as dr
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.typing import ConfigType

from .const import (
    ATTR_MANUFACTURER,
    DEVICE_ID,
    DOMAIN,
    IDENTIFIER_ZONE,
    ZONE_ID,
    ZONE_SERIAL_NO,
)
from .coordinator import GeniusCoordinator
from .services import async_setup_services

PLATFORMS = (
    Platform.BINARY_SENSOR,
    Platform.CLIMATE,
    Platform.SENSOR,
    Platform.SWITCH,
    Platform.WATER_HEATER,
)

type GeniusHubConfigEntry = ConfigEntry[GeniusCoordinator]

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:  # pylint: disable=unused-argument
    """Initialise GeniusHub."""
    async_setup_services(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: GeniusHubConfigEntry) -> None:
    """Create a Genius Hub system."""
    session = async_get_clientsession(hass)
    if CONF_HOST in entry.data:
        api = "Local"
        client = GeniusHub(
            entry.data[CONF_HOST],
            username=entry.data[CONF_USERNAME],
            password=entry.data[CONF_PASSWORD],
            session=session,
        )
    else:
        api = "Cloud"
        client = GeniusHub(entry.data[CONF_TOKEN], session=session)

    unique_id = entry.unique_id or entry.entry_id

    coordinator = entry.runtime_data = GeniusCoordinator(hass, client, entry, unique_id)

    await coordinator.async_config_entry_first_refresh()
    coordinator.make_debug_log_entries()

    _create_hub_devices(hass, entry, unique_id, api, coordinator.client.zone_by_id)

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)


async def async_unload_entry(hass: HomeAssistant, entry: GeniusHubConfigEntry) -> None:
    """Unload a config entry."""
    await hass.config_entries.async_unload_platforms_or_raise(entry, PLATFORMS)


async def async_remove_config_entry_device(
    hass: HomeAssistant,
    entry: GeniusHubConfigEntry,
    device_entry: dr.DeviceEntry,
) -> bool:
    """Allow removing a device that no longer reports."""
    known_devices = entry.runtime_data.data

    if device_entry.serial_number and device_entry.serial_number.startswith(ZONE_ID):
        zone_id = device_entry.serial_number.removeprefix(ZONE_ID)
        return int(zone_id) not in known_devices.zone_by_id
    if device_entry.serial_number and device_entry.serial_number.startswith(DEVICE_ID):
        device_id = device_entry.serial_number.removeprefix(DEVICE_ID)
        return device_id not in known_devices.device_by_id

    return False


def _create_hub_devices(
    hass: HomeAssistant,
    entry: GeniusHubConfigEntry,
    hub_uid: str,
    api: str,
    zones: dict,
):
    device_registry = dr.async_get(hass)
    hub_identifiers = (DOMAIN, hub_uid)
    connections = (
        {(dr.CONNECTION_NETWORK_MAC, dr.format_mac(hub_uid))}
        if api == "local"
        else None
    )
    hub = device_registry.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={hub_identifiers},
        connections=connections,
        name=hub_uid,
        manufacturer=ATTR_MANUFACTURER,
        model=f"{api} API",
    )
    for zone in zones.values():
        device_registry.async_get_or_create(
            config_entry_id=entry.entry_id,
            identifiers={(DOMAIN, IDENTIFIER_ZONE.format(zone.id))},
            via_device_id=hub.id,
            name=zone.name,
            manufacturer=ATTR_MANUFACTURER,
            model=zone.name,
            serial_number=ZONE_SERIAL_NO.format(zone.id),
        )
