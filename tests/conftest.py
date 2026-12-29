"""GeniusHub tests configuration."""

from collections.abc import Generator
from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from pytest_homeassistant.common import MockConfigEntry, load_json_array_fixture

from custom_components.geniushub_alt.const import DOMAIN
from geniushubclient import GeniusDevice, GeniusZone
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_TOKEN, CONF_USERNAME


@pytest.fixture
def mock_setup_entry() -> Generator[AsyncMock]:
    """Override async_setup_entry."""
    with patch(
        "custom_components.geniushub_alt.async_setup_entry",
        return_value=None,
    ) as mock_setup_entry:  # pylint: disable=redefined-outer-name
        yield mock_setup_entry


@pytest.fixture
def mock_geniushub_client() -> Generator[AsyncMock]:
    """Mock a GeniusHub client."""
    with patch(
        "custom_components.geniushub_alt.config_flow.GeniusService",
        autospec=True,
    ) as mock_client:
        client = mock_client.return_value
        client.request.return_value = {
            "data": {
                "UID": "aa:bb:cc:dd:ee:ff",
            }
        }
        yield client


@pytest.fixture(scope="package")
def zones_cloud() -> list[dict[str, Any]]:
    """Return a list of zones."""
    return load_json_array_fixture("zones_cloud_test_data.json", DOMAIN)


@pytest.fixture(scope="package")
def zones_local() -> list[dict[str, Any]]:
    """Return a list of zones."""
    return load_json_array_fixture("zones_local_test_data.json", DOMAIN)


@pytest.fixture(scope="package")
def devices_cloud() -> list[dict[str, Any]]:
    """Return a list of devices."""
    return load_json_array_fixture("devices_cloud_test_data.json", DOMAIN)


@pytest.fixture(scope="package")
def devices_local() -> list[dict[str, Any]]:
    """Return a list of devices."""
    return load_json_array_fixture("devices_local_test_data.json", DOMAIN)


@pytest.fixture(scope="package")
def issues() -> list[dict[str, Any]]:
    """Return a list of devices."""
    return load_json_array_fixture("issues_cloud_test_data.json", DOMAIN)


@pytest.fixture
def mock_geniushub_cloud(
    zones_cloud: list[dict[str, Any]],  # pylint: disable=redefined-outer-name
    devices_cloud: list[dict[str, Any]],  # pylint: disable=redefined-outer-name
    issues: list[dict[str, Any]],  # pylint: disable=redefined-outer-name
) -> Generator[MagicMock]:
    """Mock a GeniusHub."""
    with patch(
        "custom_components.geniushub_alt.GeniusHub",
        autospec=True,
    ) as mock_client:
        client = mock_client.return_value
        genius_zones = [GeniusZone(z["id"], z, client) for z in zones_cloud]
        client.zone_by_id = {z["id"]: GeniusZone(z["id"], z, client) for z in zones_cloud}
        client.zone_by_name = {z["name"]: GeniusZone(z["id"], z, client) for z in zones_cloud}
        client.zone_objs = genius_zones
        client._zones = genius_zones  # noqa: SLF001
        genius_devices = [GeniusDevice(d["id"], d, client) for d in devices_cloud]
        client.device_by_id = {d["id"]: GeniusDevice(d["id"], d, client) for d in devices_cloud}
        client.device_objs = genius_devices
        client._devices = genius_devices  # noqa: SLF001
        client.issues = issues
        client.api_version = 1
        client.uid = "mock_uid"
        yield client


@pytest.fixture
def mock_geniushub_local(
    zones_local: list[dict[str, Any]],  # pylint: disable=redefined-outer-name
    devices_local: list[dict[str, Any]],  # pylint: disable=redefined-outer-name
    issues: list[dict[str, Any]],  # pylint: disable=redefined-outer-name
) -> Generator[MagicMock]:
    """Mock a GeniusHub."""
    with patch(
        "custom_components.geniushub_alt.GeniusHub",
        autospec=True,
    ) as mock_client:
        client = mock_client.return_value
        genius_zones = [GeniusZone(z["id"], z, client) for z in zones_local]
        client.zone_by_id = {z["id"]: GeniusZone(z["id"], z, client) for z in zones_local}
        client.zone_by_name = {z["name"]: GeniusZone(z["id"], z, client) for z in zones_local}
        client.zone_objs = genius_zones
        client._zones = genius_zones  # noqa: SLF001
        genius_devices = [GeniusDevice(d["id"], d, client) for d in devices_local]
        client.device_by_id = {d["id"]: GeniusDevice(d["id"], d, client) for d in devices_local}
        client.device_objs = genius_devices
        client._devices = genius_devices  # noqa: SLF001
        client.issues = issues
        client.api_version = 1
        client.uid = "mock_uid"
        yield client


@pytest.fixture
def mock_local_config_entry() -> MockConfigEntry:
    """Mock a local config entry."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="aa:bb:cc:dd:ee:ff",
        data={
            CONF_HOST: "10.0.0.131",
            CONF_USERNAME: "test-username",
            CONF_PASSWORD: "test-password",
        },
        unique_id="aa:bb:cc:dd:ee:ff",
    )


@pytest.fixture
def mock_cloud_config_entry() -> MockConfigEntry:
    """Mock a cloud config entry."""
    return MockConfigEntry(
        domain=DOMAIN,
        title="GeniusHub",
        data={
            CONF_TOKEN: "abcdef",
        },
        entry_id="01J71MQF0EC62D620DGYNG2R8H",
    )
