"""What a tag running ATC firmware reports in its extended advertisements.

Firmware that sets CAPABILITY_ADV_EXTENDED appends the CRC of the image it
shows and why it last woke to its version 2 advertisement.
"""

from __future__ import annotations

from unittest.mock import MagicMock

from homeassistant.components.bluetooth import BluetoothChange
from homeassistant.core import HomeAssistant
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
from py_atc_ble_oepl import BLANK_IMAGE_CRC, CAPABILITY_ADV_EXTENDED
from pytest_homeassistant.common import MockConfigEntry

from custom_components.open_epaper_link.const import DOMAIN, OPT_REDRAW_AFTER_RESTART

from .conftest import atc_service_info
from .test_atc import _draw_on, _setup

DRAWN_CRC = 0xBEEF


def _extended(wake: int = 0x00, image_crc: int = BLANK_IMAGE_CRC) -> bytes:
    """A version 2 advertisement with the image CRC and wake byte appended."""
    return (
        bytes([2, 0x11, 0x00, 0x34, 0x12])
        + CAPABILITY_ADV_EXTENDED.to_bytes(2, "little")
        + bytes([0x0C, 0x0B, 0xF8, 0])
        + image_crc.to_bytes(2, "little")
        + bytes([wake])
    )


async def _advertise(hass: HomeAssistant, entry: MockConfigEntry, payload: bytes):
    entry.runtime_data.coordinator._async_handle_bluetooth_event(
        atc_service_info(payload=payload), BluetoothChange.ADVERTISEMENT
    )
    await hass.async_block_till_done()


def _entity_id(hass: HomeAssistant, entry: MockConfigEntry, key: str) -> str | None:
    return er.async_get(hass).async_get_entity_id(
        "event", DOMAIN, f"{entry.entry_id}_{key}"
    )


# ---------------------------------------------------------------------------
# Wake-ups
# ---------------------------------------------------------------------------


async def test_no_event_entities_for_firmware_that_cannot_report_wakeups(
    hass: HomeAssistant, atc_config_entry: MockConfigEntry, mock_atc_tag: MagicMock
) -> None:
    """Older firmware would leave them never firing."""
    await _setup(hass, atc_config_entry)
    await _advertise(
        hass, atc_config_entry, atc_service_info().manufacturer_data[0x1337]
    )

    assert _entity_id(hass, atc_config_entry, "restart") is None


async def test_event_entities_appear_with_the_first_extended_advertisement(
    hass: HomeAssistant, atc_config_entry: MockConfigEntry, mock_atc_tag: MagicMock
) -> None:
    await _setup(hass, atc_config_entry)
    await _advertise(hass, atc_config_entry, _extended())

    registry = er.async_get(hass)
    for key in ("restart", "nfc", "button", "gpio"):
        assert _entity_id(hass, atc_config_entry, key) is not None, key
    # Whether this unit has them wired is unknown until one fires.
    assert registry.async_get(_entity_id(hass, atc_config_entry, "button")).disabled
    assert registry.async_get(_entity_id(hass, atc_config_entry, "gpio")).disabled
    assert not registry.async_get(_entity_id(hass, atc_config_entry, "nfc")).disabled


async def test_no_nfc_entity_when_the_tag_has_no_nfc(
    hass: HomeAssistant, atc_config_entry: MockConfigEntry, mock_atc_tag: MagicMock
) -> None:
    mock_atc_tag.device_config.nfc_enabled = False
    await _setup(hass, atc_config_entry)
    await _advertise(hass, atc_config_entry, _extended())

    assert _entity_id(hass, atc_config_entry, "nfc") is None


async def test_a_tap_fires_once_however_often_it_is_advertised(
    hass: HomeAssistant, atc_config_entry: MockConfigEntry, mock_atc_tag: MagicMock
) -> None:
    """The tag repeats the reason because nobody can acknowledge it."""
    await _setup(hass, atc_config_entry)
    await _advertise(hass, atc_config_entry, _extended())
    entity_id = _entity_id(hass, atc_config_entry, "nfc")
    before = hass.states.get(entity_id).state

    await _advertise(hass, atc_config_entry, _extended(wake=0x13))
    fired = hass.states.get(entity_id)
    assert fired.state != before
    assert fired.attributes["event_type"] == "nfc"

    await _advertise(hass, atc_config_entry, _extended(wake=0x13))
    assert hass.states.get(entity_id).state == fired.state


async def test_a_second_tap_is_told_apart_by_the_counter(
    hass: HomeAssistant, atc_config_entry: MockConfigEntry, mock_atc_tag: MagicMock
) -> None:
    await _setup(hass, atc_config_entry)
    await _advertise(hass, atc_config_entry, _extended())
    entity_id = _entity_id(hass, atc_config_entry, "nfc")

    await _advertise(hass, atc_config_entry, _extended(wake=0x13))
    first = hass.states.get(entity_id).state
    await _advertise(hass, atc_config_entry, _extended(wake=0x23))

    assert hass.states.get(entity_id).state != first


async def test_what_was_pending_before_we_listened_does_not_fire(
    hass: HomeAssistant, atc_config_entry: MockConfigEntry, mock_atc_tag: MagicMock
) -> None:
    """The first advertisement has nothing to compare with."""
    await _setup(hass, atc_config_entry)
    await _advertise(hass, atc_config_entry, _extended(wake=0x18))

    state = hass.states.get(_entity_id(hass, atc_config_entry, "restart"))
    assert state.attributes.get("event_type") is None


async def test_a_restart_fires(
    hass: HomeAssistant, atc_config_entry: MockConfigEntry, mock_atc_tag: MagicMock
) -> None:
    await _setup(hass, atc_config_entry)
    await _advertise(hass, atc_config_entry, _extended())

    await _advertise(hass, atc_config_entry, _extended(wake=0x1A))

    state = hass.states.get(_entity_id(hass, atc_config_entry, "restart"))
    assert state.attributes["event_type"] == "watchdog"


async def test_a_button_press_enables_its_entity(
    hass: HomeAssistant, atc_config_entry: MockConfigEntry, mock_atc_tag: MagicMock
) -> None:
    await _setup(hass, atc_config_entry)
    await _advertise(hass, atc_config_entry, _extended())
    entity_id = _entity_id(hass, atc_config_entry, "button")

    await _advertise(hass, atc_config_entry, _extended(wake=0x16))

    assert not er.async_get(hass).async_get(entity_id).disabled


async def test_a_button_the_user_disabled_stays_disabled(
    hass: HomeAssistant, atc_config_entry: MockConfigEntry, mock_atc_tag: MagicMock
) -> None:
    await _setup(hass, atc_config_entry)
    await _advertise(hass, atc_config_entry, _extended())
    registry = er.async_get(hass)
    entity_id = _entity_id(hass, atc_config_entry, "button")
    registry.async_update_entity(entity_id, disabled_by=er.RegistryEntryDisabler.USER)

    await _advertise(hass, atc_config_entry, _extended(wake=0x14))

    assert registry.async_get(entity_id).disabled_by is er.RegistryEntryDisabler.USER


# ---------------------------------------------------------------------------
# Drawing again after the tag lost its image
# ---------------------------------------------------------------------------


async def _drawn(
    hass: HomeAssistant, entry: MockConfigEntry, tag: MagicMock, *, redraw: bool
) -> None:
    """Set up, draw once, and let the tag advertise that it shows it."""
    entry.add_to_hass(hass)
    hass.config_entries.async_update_entry(
        entry, options={OPT_REDRAW_AFTER_RESTART: redraw}
    )
    await _setup(hass, entry)
    tag.image_crc = DRAWN_CRC
    await _draw_on(hass, entry)
    await hass.async_block_till_done()
    await _advertise(hass, entry, _extended(image_crc=DRAWN_CRC))
    tag.upload_image.reset_mock()


async def test_an_upload_records_what_the_tag_will_advertise(
    hass: HomeAssistant, atc_config_entry: MockConfigEntry, mock_atc_tag: MagicMock
) -> None:
    await _drawn(hass, atc_config_entry, mock_atc_tag, redraw=False)

    assert atc_config_entry.runtime_data.coordinator.drawn_crc == DRAWN_CRC


async def test_a_lost_image_is_drawn_again_when_asked_to(
    hass: HomeAssistant, atc_config_entry: MockConfigEntry, mock_atc_tag: MagicMock
) -> None:
    await _drawn(hass, atc_config_entry, mock_atc_tag, redraw=True)

    await _advertise(hass, atc_config_entry, _extended(wake=0x18))
    await hass.async_block_till_done()

    mock_atc_tag.upload_image.assert_awaited_once()
    assert mock_atc_tag.upload_image.await_args.args[0].size == (152, 200)


async def test_a_lost_image_is_left_alone_by_default(
    hass: HomeAssistant, atc_config_entry: MockConfigEntry, mock_atc_tag: MagicMock
) -> None:
    await _drawn(hass, atc_config_entry, mock_atc_tag, redraw=False)

    await _advertise(hass, atc_config_entry, _extended(wake=0x18))
    await hass.async_block_till_done()

    mock_atc_tag.upload_image.assert_not_awaited()


async def test_an_image_someone_else_drew_is_not_restored(
    hass: HomeAssistant, atc_config_entry: MockConfigEntry, mock_atc_tag: MagicMock
) -> None:
    """Once another source draws, what the tag shows is no longer ours."""
    await _drawn(hass, atc_config_entry, mock_atc_tag, redraw=True)

    await _advertise(hass, atc_config_entry, _extended(image_crc=0x1234))
    await _advertise(hass, atc_config_entry, _extended(wake=0x18))
    await hass.async_block_till_done()

    mock_atc_tag.upload_image.assert_not_awaited()


async def test_a_tag_that_stays_blank_is_not_redrawn_again_and_again(
    hass: HomeAssistant, atc_config_entry: MockConfigEntry, mock_atc_tag: MagicMock
) -> None:
    await _drawn(hass, atc_config_entry, mock_atc_tag, redraw=True)

    for _ in range(3):
        await _advertise(hass, atc_config_entry, _extended(wake=0x18))
    await hass.async_block_till_done()

    mock_atc_tag.upload_image.assert_awaited_once()


# ---------------------------------------------------------------------------
# Options
# ---------------------------------------------------------------------------


async def test_options_of_an_atc_tag(
    hass: HomeAssistant, atc_config_entry: MockConfigEntry, mock_atc_tag: MagicMock
) -> None:
    """An ATC tag has options of its own, not the Access Point's."""
    await _setup(hass, atc_config_entry)

    result = await hass.config_entries.options.async_init(atc_config_entry.entry_id)
    assert result["type"] is FlowResultType.FORM
    assert result["step_id"] == "atc"

    result = await hass.config_entries.options.async_configure(
        result["flow_id"], {OPT_REDRAW_AFTER_RESTART: True}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert atc_config_entry.options == {OPT_REDRAW_AFTER_RESTART: True}
    # Read when needed, so saving them does not cost the tag a reconnect.
    mock_atc_tag.interrogate.assert_awaited_once()
