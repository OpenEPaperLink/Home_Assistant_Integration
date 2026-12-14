"""Touches on the Access Point's own display."""

from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock

from homeassistant.core import HomeAssistant, State
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import MockConfigEntry

from custom_components.open_epaper_link.const import DOMAIN

from .conftest import AP_DISPLAY_MAC, TAG_MAC, make_tag


def _down(x: int, y: int) -> dict[str, Any]:
    """A touch message with one finger at *x*, *y*."""
    return {"count": 1, "points": [{"id": 0, "x": x, "y": y, "size": 30}]}


UP: dict[str, Any] = {"count": 0, "points": []}


def _entity_id(hass: HomeAssistant, entry: MockConfigEntry, mac: str) -> str | None:
    return er.async_get(hass).async_get_entity_id(
        "event", DOMAIN, f"{entry.entry_id}_{mac}_touch"
    )


async def _setup(
    hass: HomeAssistant, entry: MockConfigEntry, mock_client: AsyncMock
) -> None:
    mock_client.set_tags(make_tag(TAG_MAC), make_tag(AP_DISPLAY_MAC, hw_type=0xE2))
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()


def _send(mock_client: AsyncMock, *messages: dict[str, Any]) -> None:
    """Deliver touch messages the way py-oepl does, from the WebSocket."""
    handler = mock_client.on_touch.call_args.args[0]
    for message in messages:
        handler(message)


async def _enabled(
    hass: HomeAssistant, entry: MockConfigEntry, mock_client: AsyncMock
) -> str:
    """Touch once so the entity enables itself, and reload to add it."""
    _send(mock_client, _down(1, 1), UP)
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    entity_id = _entity_id(hass, entry, AP_DISPLAY_MAC)
    assert entity_id is not None
    return entity_id


def _state(hass: HomeAssistant, entity_id: str) -> State:
    state = hass.states.get(entity_id)
    assert state is not None
    return state


async def test_only_the_display_gets_a_touch_entity_created_disabled(
    hass: HomeAssistant, ap_config_entry: MockConfigEntry, mock_client: AsyncMock
) -> None:
    """Nothing says whether the display has a touch screen."""
    await _setup(hass, ap_config_entry, mock_client)

    entity_id = _entity_id(hass, ap_config_entry, AP_DISPLAY_MAC)
    assert entity_id is not None
    record = er.async_get(hass).async_get(entity_id)
    assert record is not None
    assert record.disabled_by is er.RegistryEntryDisabler.INTEGRATION
    assert _entity_id(hass, ap_config_entry, TAG_MAC) is None


async def test_a_touch_enables_the_entity(
    hass: HomeAssistant, ap_config_entry: MockConfigEntry, mock_client: AsyncMock
) -> None:
    """The first touch proves the touch screen is there."""
    await _setup(hass, ap_config_entry, mock_client)

    _send(mock_client, _down(10, 20))
    await hass.async_block_till_done()

    entity_id = _entity_id(hass, ap_config_entry, AP_DISPLAY_MAC)
    assert entity_id is not None
    record = er.async_get(hass).async_get(entity_id)
    assert record is not None
    assert record.disabled_by is None


async def test_a_touch_fires_once_with_its_position(
    hass: HomeAssistant, ap_config_entry: MockConfigEntry, mock_client: AsyncMock
) -> None:
    """The Access Point keeps sending the position while the finger is down."""
    await _setup(hass, ap_config_entry, mock_client)
    entity_id = await _enabled(hass, ap_config_entry, mock_client)

    _send(mock_client, _down(300, 120))
    await hass.async_block_till_done()
    fired = _state(hass, entity_id)
    assert fired.attributes["event_type"] == "touch"
    assert (fired.attributes["x"], fired.attributes["y"]) == (300, 120)

    # Dragging the finger is the same touch.
    _send(mock_client, _down(310, 130), _down(320, 140))
    await hass.async_block_till_done()
    assert _state(hass, entity_id) == fired

    _send(mock_client, UP, _down(50, 400))
    await hass.async_block_till_done()
    again = _state(hass, entity_id)
    assert again.state != fired.state
    assert (again.attributes["x"], again.attributes["y"]) == (50, 400)


async def test_a_lost_connection_ends_the_touch(
    hass: HomeAssistant, ap_config_entry: MockConfigEntry, mock_client: AsyncMock
) -> None:
    """The release may have been sent while the socket was down."""
    await _setup(hass, ap_config_entry, mock_client)
    entity_id = await _enabled(hass, ap_config_entry, mock_client)
    connection = mock_client.on_connection_change.call_args.args[0]

    _send(mock_client, _down(1, 2))
    await hass.async_block_till_done()
    connection(False)
    connection(True)
    _send(mock_client, _down(3, 4))
    await hass.async_block_till_done()

    assert _state(hass, entity_id).attributes["x"] == 3


async def test_a_touch_without_a_position_is_ignored(
    hass: HomeAssistant, ap_config_entry: MockConfigEntry, mock_client: AsyncMock
) -> None:
    """A malformed message must not break the WebSocket handler."""
    await _setup(hass, ap_config_entry, mock_client)
    entity_id = await _enabled(hass, ap_config_entry, mock_client)
    before = _state(hass, entity_id)

    _send(mock_client, {"count": 1, "points": [{"id": 0}]})
    await hass.async_block_till_done()

    assert _state(hass, entity_id) == before
