"""Tests for the registry migration.

This is the riskiest code in the rewrite: a mistake here silently orphans a
user's entire setup. Every old identifier shape gets an explicit case.
"""

from __future__ import annotations

from unittest.mock import AsyncMock

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from oepl import OEPLConnectionError
from pytest_homeassistant.common import MockConfigEntry

from custom_components.open_epaper_link.const import (
    CONF_HOST,
    DOMAIN,
    REMOVED_SENSOR_KEYS,
)
from custom_components.open_epaper_link.migration import (
    async_migrate_entry_data,
    async_migrate_entry_title,
    async_migrate_registries,
    migrate_unique_id,
)

from .conftest import AP_HOST, AP_MAC, TAG_MAC

ENTRY_ID = "01JABCDEF0123456789"
TAG = "00000335042F3E10"
ATC_MAC = "AA:BB:CC:DD:EE:01"


# ---------------------------------------------------------------------------
# Pure unique_id mapping
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("old", "expected"),
    [
        # Tag entities: bare MAC prefix, no domain or entry scoping.
        (f"{TAG}_temperature", f"{ENTRY_ID}_{TAG}_temperature"),
        (f"{TAG}_battery_voltage", f"{ENTRY_ID}_{TAG}_battery_voltage"),
        (f"{TAG}_clear_pending", f"{ENTRY_ID}_{TAG}_clear_pending"),
        # Renamed in 4.0, so the key changes as well as the scoping.
        (f"{TAG}_alias", f"{ENTRY_ID}_{TAG}_tag_alias"),
        (f"{TAG}_display_content", f"{ENTRY_ID}_{TAG}_content"),
        # AP entities were already entry-scoped and must not change.
        (f"{ENTRY_ID}_ap_state", f"{ENTRY_ID}_ap_state"),
        (f"{ENTRY_ID}_reboot_ap", f"{ENTRY_ID}_reboot_ap"),
        (f"{ENTRY_ID}_channel", f"{ENTRY_ID}_channel"),
        # BLE entities carried an oepl_ble_ prefix.
        (f"oepl_ble_{ATC_MAC}_light", f"{ENTRY_ID}_light"),
        # The image was renamed for ATC tags too.
        (f"oepl_ble_{ATC_MAC}_display_content", f"{ENTRY_ID}_content"),
        (f"oepl_ble_{ATC_MAC}_battery", f"{ENTRY_ID}_battery"),
    ],
)
def test_migrate_unique_id(old: str, expected: str) -> None:
    """Every old shape maps to exactly one new shape."""
    assert migrate_unique_id(old, ENTRY_ID) == expected


def test_migrate_unique_id_is_idempotent() -> None:
    """Running the migration twice must not double-prefix."""
    once = migrate_unique_id(f"{TAG}_temperature", ENTRY_ID)
    assert migrate_unique_id(once, ENTRY_ID) == once


def test_migrate_unique_id_never_collides() -> None:
    """Distinct old ids must never map onto the same new id."""
    olds = [
        f"{TAG}_temperature",
        f"{TAG}_alias",
        f"{ENTRY_ID}_ap_state",
        f"oepl_ble_{ATC_MAC}_light",
    ]
    news = [migrate_unique_id(o, ENTRY_ID) for o in olds]
    assert len(set(news)) == len(news)


# ---------------------------------------------------------------------------
# Config entry re-keying
# ---------------------------------------------------------------------------


async def test_entry_rekeyed_from_host_to_mac(hass: HomeAssistant) -> None:
    """unique_id moves from the host string to the AP MAC.

    Keying on the host meant the same AP at a new address re-added as a
    duplicate entry.
    """
    entry = MockConfigEntry(
        domain=DOMAIN,
        entry_id=ENTRY_ID,
        unique_id=AP_HOST,
        data={"host": AP_HOST},
        version=4,
    )
    entry.add_to_hass(hass)

    async_migrate_entry_data(hass, entry, ap_mac=AP_MAC)

    assert entry.unique_id == dr.format_mac(AP_MAC)
    assert entry.data["host"] == AP_HOST
    assert entry.data["ap_mac"] == dr.format_mac(AP_MAC)


async def test_obsolete_discriminators_are_dropped(hass: HomeAssistant) -> None:
    """device_type and protocol_type are redundant and get stripped.

    An AP entry has a host and an ATC entry does not, which already tells them
    apart; protocol_type existed only to choose between two Bluetooth
    protocols, and the other was removed in 3.0.0.
    """
    entry = MockConfigEntry(
        domain=DOMAIN,
        entry_id=ENTRY_ID,
        unique_id=ATC_MAC,
        data={"mac_address": ATC_MAC, "device_type": "ble", "protocol_type": "atc"},
        version=4,
    )
    entry.add_to_hass(hass)

    async_migrate_entry_data(hass, entry, ap_mac=None)

    assert "device_type" not in entry.data
    assert "protocol_type" not in entry.data
    assert entry.data["mac_address"] == ATC_MAC


async def test_atc_entry_keeps_its_own_identity(hass: HomeAssistant) -> None:
    """An ATC entry has no host, so it must not be re-keyed onto an AP MAC."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        entry_id=ENTRY_ID,
        unique_id=ATC_MAC,
        data={"mac_address": ATC_MAC, "device_type": "ble"},
        version=4,
    )
    entry.add_to_hass(hass)

    async_migrate_entry_data(hass, entry, ap_mac=AP_MAC)

    assert entry.unique_id == ATC_MAC
    assert "ap_mac" not in entry.data


@pytest.mark.parametrize(("version", "minor"), [(4, 1), (5, 0), (5, 1)])
@pytest.mark.parametrize(
    "unique_id", [f"oepl_ble_{ATC_MAC}", ATC_MAC, dr.format_mac(ATC_MAC)]
)
async def test_atc_entry_identity_is_repaired_without_registry_changes(
    hass: HomeAssistant, version: int, minor: int, unique_id: str
) -> None:
    """Repair an already-upgraded tag while preserving its device and entities."""
    from custom_components.open_epaper_link import async_migrate_entry

    entry = MockConfigEntry(
        domain=DOMAIN,
        entry_id=ENTRY_ID,
        title="Kitchen label",
        unique_id=unique_id,
        data={"mac_address": ATC_MAC},
        options={"redraw_after_restart": True},
        version=version,
        minor_version=minor,
    )
    entry.add_to_hass(hass)
    dev_reg = dr.async_get(hass)
    ent_reg = er.async_get(hass)
    device = dev_reg.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, f"{ENTRY_ID}_{ATC_MAC}")},
        name="Kitchen label",
    )
    device = dev_reg.async_update_device(device.id, name_by_user="My kitchen display")
    entity = ent_reg.async_get_or_create(
        "sensor",
        DOMAIN,
        f"{ENTRY_ID}_temperature",
        config_entry=entry,
        device_id=device.id,
        suggested_object_id="kitchen_label_temperature",
    )

    await async_migrate_entry(hass, entry)

    assert entry.unique_id == dr.format_mac(ATC_MAC)
    assert (entry.version, entry.minor_version) == (5, 2)
    assert entry.title == "Kitchen label"
    assert entry.data == {"mac_address": ATC_MAC}
    assert entry.options == {"redraw_after_restart": True}
    assert dev_reg.async_get(device.id) == device
    assert ent_reg.async_get(entity.entity_id) == entity

    await async_migrate_entry(hass, entry)
    assert dev_reg.async_get(device.id) == device
    assert ent_reg.async_get(entity.entity_id) == entity


@pytest.mark.parametrize("other_unique_id", [dr.format_mac(ATC_MAC), ATC_MAC])
async def test_atc_identity_collision_preserves_both_entries(
    hass: HomeAssistant, other_unique_id: str, caplog: pytest.LogCaptureFixture
) -> None:
    """An existing canonical or legacy entry must never be merged or replaced."""
    from custom_components.open_epaper_link.migration import (
        async_migrate_atc_entry_unique_id,
    )

    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=f"oepl_ble_{ATC_MAC}",
        data={"mac_address": ATC_MAC},
        version=5,
    )
    other = MockConfigEntry(
        domain=DOMAIN,
        unique_id=other_unique_id,
        data={"mac_address": ATC_MAC},
        version=5,
    )
    entry.add_to_hass(hass)
    other.add_to_hass(hass)

    async_migrate_atc_entry_unique_id(hass, entry)

    assert entry.unique_id == f"oepl_ble_{ATC_MAC}"
    assert other.unique_id == other_unique_id
    assert hass.config_entries.async_entries(DOMAIN) == [entry, other]
    assert "conflict" in caplog.text.lower()


@pytest.mark.parametrize(
    ("unique_id", "data"),
    [
        (f"oepl_ble_{ATC_MAC}", {}),
        (f"oepl_ble_{ATC_MAC}", {"mac_address": "not-a-mac"}),
        (f"oepl_ble_{ATC_MAC}", {"mac_address": 123}),
        ("custom-identity", {"mac_address": ATC_MAC}),
        ("oepl_ble_AA:BB:CC:DD:EE:02", {"mac_address": ATC_MAC}),
        (None, {"mac_address": ATC_MAC}),
        (AP_HOST, {"host": AP_HOST, "mac_address": ATC_MAC}),
    ],
)
async def test_atc_identity_repair_leaves_unrecognised_data_alone(
    hass: HomeAssistant, unique_id: str | None, data: dict
) -> None:
    """Do not guess an identity from malformed, contradictory or AP data."""
    from custom_components.open_epaper_link.migration import (
        async_migrate_atc_entry_unique_id,
    )

    entry = MockConfigEntry(domain=DOMAIN, unique_id=unique_id, data=data, version=5)
    entry.add_to_hass(hass)

    async_migrate_atc_entry_unique_id(hass, entry)

    assert entry.unique_id == unique_id
    assert entry.data == data


@pytest.mark.parametrize(("version", "minor"), [(5, 2), (5, 3), (6, 0)])
async def test_identity_migration_does_not_downgrade_newer_entries(
    hass: HomeAssistant, version: int, minor: int
) -> None:
    """A current or newer entry is not remigrated by an older integration."""
    from custom_components.open_epaper_link import async_migrate_entry

    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=f"oepl_ble_{ATC_MAC}",
        data={"mac_address": ATC_MAC},
        version=version,
        minor_version=minor,
    )
    entry.add_to_hass(hass)

    await async_migrate_entry(hass, entry)

    assert (entry.version, entry.minor_version) == (version, minor)
    assert entry.unique_id == f"oepl_ble_{ATC_MAC}"


async def test_entry_rekey_is_idempotent(hass: HomeAssistant) -> None:
    """A second run must not corrupt an already-migrated entry."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        entry_id=ENTRY_ID,
        unique_id=dr.format_mac(AP_MAC),
        data={"host": AP_HOST, "ap_mac": dr.format_mac(AP_MAC)},
        version=5,
    )
    entry.add_to_hass(hass)

    async_migrate_entry_data(hass, entry, ap_mac=AP_MAC)

    assert entry.unique_id == dr.format_mac(AP_MAC)
    assert entry.data["host"] == AP_HOST


# ---------------------------------------------------------------------------
# Entity and device registries
# ---------------------------------------------------------------------------


async def test_entities_are_rekeyed_not_orphaned(hass: HomeAssistant) -> None:
    """Every pre-existing entity survives with a new unique_id."""
    entry = MockConfigEntry(domain=DOMAIN, entry_id=ENTRY_ID, version=4)
    entry.add_to_hass(hass)
    registry = er.async_get(hass)

    temperature = registry.async_get_or_create(
        "sensor", DOMAIN, f"{TAG}_temperature", config_entry=entry
    )
    ap_state = registry.async_get_or_create(
        "sensor", DOMAIN, f"{ENTRY_ID}_ap_state", config_entry=entry
    )

    async_migrate_registries(hass, entry)

    assert registry.async_get(temperature.entity_id).unique_id == (
        f"{ENTRY_ID}_{TAG}_temperature"
    )
    assert registry.async_get(ap_state.entity_id).unique_id == f"{ENTRY_ID}_ap_state"


async def test_removed_sensors_are_deleted(hass: HomeAssistant) -> None:
    """The four derived counters are gone; their entities must not linger."""
    entry = MockConfigEntry(domain=DOMAIN, entry_id=ENTRY_ID, version=4)
    entry.add_to_hass(hass)
    registry = er.async_get(hass)

    stale = [
        registry.async_get_or_create(
            "sensor", DOMAIN, f"{TAG}_{key}", config_entry=entry
        )
        for key in ("runtime", "boot_count", "checkin_count", "block_requests")
    ]
    kept = registry.async_get_or_create(
        "sensor", DOMAIN, f"{TAG}_update_count", config_entry=entry
    )

    async_migrate_registries(hass, entry)

    for entity in stale:
        assert registry.async_get(entity.entity_id) is None
    assert registry.async_get(kept.entity_id) is not None


async def test_atc_light_is_deleted(hass: HomeAssistant) -> None:
    """The light platform is gone in 4.0; the ATC LED entity must not linger."""
    entry = MockConfigEntry(domain=DOMAIN, entry_id=ENTRY_ID, version=4)
    entry.add_to_hass(hass)
    registry = er.async_get(hass)

    light = registry.async_get_or_create(
        "light", DOMAIN, f"oepl_ble_{ATC_MAC}_light", config_entry=entry
    )
    sensor = registry.async_get_or_create(
        "sensor", DOMAIN, f"oepl_ble_{ATC_MAC}_temperature", config_entry=entry
    )

    async_migrate_registries(hass, entry)

    assert registry.async_get(light.entity_id) is None
    assert registry.async_get(sensor.entity_id) is not None


# What a pre-4.0 ATC entry registered (oepl_ble_<MAC>_<key>), from a real
# 3.0.0 registry.
PRODUCTION_ATC_KEYS = frozenset(
    {
        "battery_percentage",
        "battery_voltage",
        "display_content",
        "last_seen",
        "light",
        "rssi",
        "temperature",
    }
)


def test_every_production_atc_key_migrates_onto_a_4_0_key() -> None:
    """Every kept ATC key lands on a key 4.0 creates; light is dropped."""
    created = {
        "battery_percentage",
        "battery_voltage",
        "content",
        "last_seen",
        "rssi",
        "temperature",
    }
    migrated = {
        migrate_unique_id(f"oepl_ble_{ATC_MAC}_{key}", ENTRY_ID).removeprefix(
            f"{ENTRY_ID}_"
        )
        for key in PRODUCTION_ATC_KEYS - {"light"}
    }
    assert migrated == created


async def test_entity_ids_are_left_alone(hass: HomeAssistant) -> None:
    """Existing entity ids must survive so automations keep working.

    The old code pinned tag sensors to ``open_epaper_link.<mac>_<key>``, but
    entity_platform discards that domain and keeps only the object id, so the
    registry always held a correctly-domained ``sensor.<mac>_<key>``. There is
    nothing to repair, and re-slugging would break users' automations for no
    gain.
    """
    entry = MockConfigEntry(domain=DOMAIN, entry_id=ENTRY_ID, version=4)
    entry.add_to_hass(hass)
    registry = er.async_get(hass)

    entity = registry.async_get_or_create(
        "sensor",
        DOMAIN,
        f"{TAG}_temperature",
        config_entry=entry,
        suggested_object_id=f"{TAG.lower()}_temperature",
    )
    original_entity_id = entity.entity_id
    assert original_entity_id == f"sensor.{TAG.lower()}_temperature"

    async_migrate_registries(hass, entry)

    migrated = registry.async_get(original_entity_id)
    assert migrated is not None
    assert migrated.entity_id == original_entity_id
    assert migrated.unique_id == f"{ENTRY_ID}_{TAG}_temperature"


async def test_device_identifiers_are_entry_scoped(hass: HomeAssistant) -> None:
    """Device identifiers gain the entry id, unblocking multi-AP setups.

    The AP device used a hardcoded (DOMAIN, "ap"), so two APs collided.
    """
    entry = MockConfigEntry(domain=DOMAIN, entry_id=ENTRY_ID, version=4)
    entry.add_to_hass(hass)
    registry = dr.async_get(hass)

    ap = registry.async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={(DOMAIN, "ap")}, name="AP"
    )
    tag = registry.async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={(DOMAIN, TAG)}, name="Tag"
    )

    async_migrate_registries(hass, entry)

    assert registry.async_get(ap.id).identifiers == {(DOMAIN, f"{ENTRY_ID}_ap")}
    assert registry.async_get(tag.id).identifiers == {(DOMAIN, f"{ENTRY_ID}_{TAG}")}


async def test_via_device_link_survives(hass: HomeAssistant) -> None:
    """Tags hang off the AP; re-identifying must not sever that."""
    entry = MockConfigEntry(domain=DOMAIN, entry_id=ENTRY_ID, version=4)
    entry.add_to_hass(hass)
    registry = dr.async_get(hass)

    ap = registry.async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={(DOMAIN, "ap")}, name="AP"
    )
    tag = registry.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, TAG)},
        via_device_id=ap.id,
        name="Tag",
    )
    assert registry.async_get(tag.id).via_device_id == ap.id

    async_migrate_registries(hass, entry)

    assert registry.async_get(tag.id).via_device_id == registry.async_get(ap.id).id


async def test_migration_is_idempotent(hass: HomeAssistant) -> None:
    """Running twice must leave the registries unchanged the second time."""
    entry = MockConfigEntry(domain=DOMAIN, entry_id=ENTRY_ID, version=4)
    entry.add_to_hass(hass)
    ent_reg = er.async_get(hass)
    dev_reg = dr.async_get(hass)

    ent_reg.async_get_or_create(
        "sensor", DOMAIN, f"{TAG}_temperature", config_entry=entry
    )
    dev_reg.async_get_or_create(
        config_entry_id=entry.entry_id, identifiers={(DOMAIN, TAG)}, name="Tag"
    )

    async_migrate_registries(hass, entry)
    first_entities = {e.entity_id: e.unique_id for e in ent_reg.entities.values()}
    first_devices = {d.id: d.identifiers for d in dev_reg.devices}

    async_migrate_registries(hass, entry)

    assert {
        e.entity_id: e.unique_id for e in ent_reg.entities.values()
    } == first_entities
    assert {d.id: d.identifiers for d in dev_reg.devices} == first_devices


async def test_other_integrations_untouched(hass: HomeAssistant) -> None:
    """Migration must only ever touch this config entry's own registry rows."""
    entry = MockConfigEntry(domain=DOMAIN, entry_id=ENTRY_ID, version=4)
    entry.add_to_hass(hass)
    other = MockConfigEntry(domain="other", entry_id="OTHERENTRY")
    other.add_to_hass(hass)
    registry = er.async_get(hass)

    foreign = registry.async_get_or_create(
        "sensor", "other", f"{TAG}_temperature", config_entry=other
    )

    async_migrate_registries(hass, entry)

    assert registry.async_get(foreign.entity_id).unique_id == f"{TAG}_temperature"


# ---------------------------------------------------------------------------
# Against a real pre-4.0 registry
#
# The inventory below was taken from a production instance running the pre-4.0
# integration: 20 tags and one Access Point, 551 entities. Only the key names
# are reproduced -- no addresses, identifiers or entity ids.
#
# This exists because the synthetic cases above were written from the same
# assumptions as the code they check, so both agreed the alias and
# display_content keys were unchanged. They were not, and 40 entities would
# have been orphaned on upgrade.
# ---------------------------------------------------------------------------

PRODUCTION_TAG_KEYS = frozenset(
    {
        "alias",
        "battery_percentage",
        "battery_voltage",
        "block_requests",
        "boot_count",
        "capabilities",
        "checkin_count",
        "clear_pending",
        "content_mode",
        "deep_sleep",
        "display_content",
        "force_refresh",
        "height",
        "last_seen",
        "lqi",
        "next_checkin",
        "next_update",
        "pending_updates",
        "reboot_tag",
        "rssi",
        "runtime",
        "scan_channels",
        "temperature",
        "update_count",
        "wakeup_reason",
        "width",
    }
)

# Created only when the hardware reports the capability, so a tag fixture
# without it legitimately has no such entity.
CONDITIONAL_TAG_KEYS = frozenset({"nfc"})


async def test_every_production_tag_key_survives_migration(
    hass: HomeAssistant, ap_config_entry: MockConfigEntry, mock_client
) -> None:
    """No tag entity in a real pre-4.0 registry is left orphaned.

    A key that migrates to something the integration never creates leaves a
    dead registry row and a second entity beside it, breaking any automation
    that referenced the original.
    """
    ap_config_entry.add_to_hass(hass)
    await hass.config_entries.async_setup(ap_config_entry.entry_id)
    await hass.async_block_till_done()

    entry_id = ap_config_entry.entry_id
    prefix = f"{entry_id}_{TAG_MAC}_"
    created = {
        record.unique_id[len(prefix) :]
        for record in er.async_entries_for_config_entry(er.async_get(hass), entry_id)
        if record.unique_id.startswith(prefix)
    } | CONDITIONAL_TAG_KEYS

    orphaned = set()
    for key in PRODUCTION_TAG_KEYS:
        if key in REMOVED_SENSOR_KEYS:
            continue  # deliberately dropped; the migration deletes these
        migrated = migrate_unique_id(f"{TAG_MAC}_{key}", entry_id)
        if migrated[len(prefix) :] not in created:
            orphaned.add(key)

    assert not orphaned, f"pre-4.0 tag keys with nothing to migrate onto: {orphaned}"


@pytest.mark.parametrize(
    ("old_key", "new_key"),
    [("alias", "tag_alias"), ("display_content", "content")],
)
def test_renamed_tag_keys(old_key: str, new_key: str) -> None:
    """Keys that changed name in 4.0 are re-keyed, not abandoned."""
    assert (
        migrate_unique_id(f"{TAG}_{old_key}", ENTRY_ID) == f"{ENTRY_ID}_{TAG}_{new_key}"
    )


# ---------------------------------------------------------------------------
# Entry title
# ---------------------------------------------------------------------------


async def test_legacy_title_is_replaced(hass: HomeAssistant) -> None:
    """A pre-4.0 entry stops being named after the address it was added at."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title=f"OpenEPaperLink AP ({AP_HOST})",
        data={CONF_HOST: AP_HOST},
    )
    entry.add_to_hass(hass)

    async_migrate_entry_title(hass, entry, "OpenEpaperLink-EEFF")

    assert entry.title == "OpenEpaperLink-EEFF"


async def test_legacy_title_matches_even_after_the_ap_moved(
    hass: HomeAssistant,
) -> None:
    """The title holds the address at creation, which DHCP may have changed."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title="OpenEPaperLink AP (192.0.2.99)",
        data={CONF_HOST: AP_HOST},
    )
    entry.add_to_hass(hass)

    async_migrate_entry_title(hass, entry, "OpenEpaperLink-EEFF")

    assert entry.title == "OpenEpaperLink-EEFF"


async def test_a_name_the_user_chose_is_left_alone(hass: HomeAssistant) -> None:
    """Renaming the entry is how someone overrides this."""
    entry = MockConfigEntry(
        domain=DOMAIN, title="Kitchen display hub", data={CONF_HOST: AP_HOST}
    )
    entry.add_to_hass(hass)

    async_migrate_entry_title(hass, entry, "OpenEpaperLink-EEFF")

    assert entry.title == "Kitchen display hub"


async def test_retitling_cannot_fire_twice(hass: HomeAssistant) -> None:
    """It runs on every setup, so the rewritten title must not match again."""
    entry = MockConfigEntry(
        domain=DOMAIN,
        title=f"OpenEPaperLink AP ({AP_HOST})",
        data={CONF_HOST: AP_HOST},
    )
    entry.add_to_hass(hass)

    async_migrate_entry_title(hass, entry, "OpenEpaperLink-EEFF")
    async_migrate_entry_title(hass, entry, "something-else")

    assert entry.title == "OpenEpaperLink-EEFF"


# ---------------------------------------------------------------------------
# Upgrading a pre-4.0 entry end to end
# ---------------------------------------------------------------------------


def _pre_4_0_entry() -> MockConfigEntry:
    """An Access Point entry exactly as 3.x stored it: keyed on the host."""
    return MockConfigEntry(
        domain=DOMAIN,
        title=f"OpenEPaperLink AP ({AP_HOST})",
        unique_id=AP_HOST,
        data={"host": AP_HOST},
        version=4,
        minor_version=1,
    )


async def test_pre_4_0_entry_sets_up_after_migrating(
    hass: HomeAssistant, mock_client: AsyncMock
) -> None:
    """A 3.x entry loads, and is re-keyed onto the MAC the AP reports.

    The migration cannot ask the AP for its MAC, so a 3.x entry reaches setup
    without one. Setup used to read it from the entry regardless, failed with
    KeyError, and left the entry permanently broken because the version had
    already been bumped.
    """
    entry = _pre_4_0_entry()
    entry.add_to_hass(hass)

    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.LOADED
    assert entry.version == 5
    assert entry.unique_id == dr.format_mac(AP_MAC)
    assert entry.data["ap_mac"] == dr.format_mac(AP_MAC)


async def test_pre_4_0_entry_retries_until_the_ap_reports_its_mac(
    hass: HomeAssistant, mock_client: AsyncMock
) -> None:
    """Without the MAC the entry has no identity yet, so it waits for one."""
    mock_client.get_ap_mac.side_effect = OEPLConnectionError("down")
    entry = _pre_4_0_entry()
    entry.add_to_hass(hass)

    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()

    assert entry.state is ConfigEntryState.SETUP_RETRY
