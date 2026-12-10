"""Selects must describe exactly the values the Access Point accepts."""

from __future__ import annotations

import pytest
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant.common import MockConfigEntry

from custom_components.open_epaper_link.const import DOMAIN
from custom_components.open_epaper_link.select import (
    _KEYS,
    AP_SELECTS,
    LIBRARY_VALUES,
)

from .conftest import make_ap_config


@pytest.mark.parametrize("setting", sorted(_KEYS))
def test_keys_cover_the_library(setting: str) -> None:
    """Every value py-oepl knows about must have an option name here.

    py-oepl owns which values exist, taken from the firmware; this module
    owns what each is called, because the option is the entity state and
    deriving it from a display label would rewrite recorder history whenever
    the label was reworded. A value added upstream fails here until named.
    """
    assert set(_KEYS[setting]) == set(LIBRARY_VALUES[setting])


@pytest.mark.parametrize("setting", sorted(_KEYS))
def test_option_names_are_unique(setting: str) -> None:
    """Two values sharing a name would make the state ambiguous."""
    names = list(_KEYS[setting].values())
    assert len(names) == len(set(names))


def test_led_and_tft_brightness_differ() -> None:
    """They look alike but use different steps; conflating them was a bug.

    A TFT set to 20 resolved to nothing when both used the LED steps.
    """
    led = dict(LIBRARY_VALUES["led"])
    tft = dict(LIBRARY_VALUES["tft"])
    assert led != tft
    assert 15 in led and 15 not in tft
    assert 20 in tft and 20 not in led


def test_lock_has_three_modes() -> None:
    """Learning is a distinct mode, not a shade of locked."""
    assert len(LIBRARY_VALUES["lock"]) == 3
    assert set(_KEYS["lock"].values()) == {"open", "locked", "learning"}


def test_every_select_has_choices() -> None:
    """A select with no options cannot be set at all."""
    for description in AP_SELECTS:
        assert description.choices, f"{description.key} has no choices"


def test_battery_sentinel_is_not_a_flat_battery() -> None:
    """A tag with no usable reading must not report 0%.

    The firmware and the Access Point's web interface both exclude 1337 mV
    wherever they touch battery values.
    """
    from custom_components.open_epaper_link.sensor import _battery_percentage

    from .conftest import make_tag

    assert _battery_percentage(make_tag("AA", batteryMv=1337)) is None
    assert _battery_percentage(make_tag("AA", batteryMv=0)) is None


def test_battery_curve_is_full_at_the_measurement_ceiling() -> None:
    """Full is 2.6 V, where the M2 family stops measuring.

    The pre-4.0 docstring claimed 3.0 V, but its arithmetic put 100% at 2.6 V,
    and eight of the nineteen tags on the test Access Point sit at exactly
    2600 mV. Taking the docstring at its word rated them at 50%.
    """
    from custom_components.open_epaper_link.sensor import _battery_percentage

    from .conftest import make_tag

    assert _battery_percentage(make_tag("AA", batteryMv=2200)) == 0.0
    assert _battery_percentage(make_tag("AA", batteryMv=2400)) == 50.0
    assert _battery_percentage(make_tag("AA", batteryMv=2600)) == 100.0
    # Hardware that measures higher is clamped rather than exceeding 100%.
    assert _battery_percentage(make_tag("AA", batteryMv=3106)) == 100.0


async def test_unsupported_select_left_by_an_older_version_is_removed(
    hass: HomeAssistant, ap_config_entry: MockConfigEntry, mock_client
) -> None:
    """Pre-4.0 created the sub-GHz select on every Access Point.

    4.0 only creates it with a sub-GHz radio, and the registry keeps the old
    row whether or not anything provides it, so it would linger unavailable.
    """
    ap_config_entry.add_to_hass(hass)
    registry = er.async_get(hass)
    stale = registry.async_get_or_create(
        "select",
        DOMAIN,
        f"{ap_config_entry.entry_id}_subghzchannel",
        config_entry=ap_config_entry,
    )

    await hass.config_entries.async_setup(ap_config_entry.entry_id)
    await hass.async_block_till_done()

    assert registry.async_get(stale.entity_id) is None


async def test_supported_select_is_kept(
    hass: HomeAssistant, ap_config_entry: MockConfigEntry, mock_client
) -> None:
    """With a sub-GHz radio the select stays."""
    mock_client.get_ap_config.return_value = make_ap_config(hasSubGhz=1)
    ap_config_entry.add_to_hass(hass)

    await hass.config_entries.async_setup(ap_config_entry.entry_id)
    await hass.async_block_till_done()

    registry = er.async_get(hass)
    assert registry.async_get_entity_id(
        "select", DOMAIN, f"{ap_config_entry.entry_id}_subghzchannel"
    )
