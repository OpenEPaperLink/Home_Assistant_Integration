"""Passive Bluetooth coordinator for tags running ATC firmware.

These are battery devices that spend nearly all their time asleep, so state
comes from advertisements, which cost the tag nothing. Connections happen only
when something is being written, and live with the code doing the writing
rather than here.

This follows the shape of Home Assistant's own opendisplay integration, which
solves the same problem for the same class of hardware.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Callable
from dataclasses import dataclass
from datetime import timedelta
from typing import override

import aiohttp
from epaper_dithering import DitherMode
from homeassistant.components.bluetooth import (
    BluetoothChange,
    BluetoothScanningMode,
    BluetoothServiceInfoBleak,
)
from homeassistant.components.bluetooth.passive_update_coordinator import (
    PassiveBluetoothDataUpdateCoordinator,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util.hass_dict import HassKey
from oepl import format_tag_firmware_version
from PIL.Image import Image
from py_atc_ble_oepl import (
    BLANK_IMAGE_CRC,
    FIRMWARE_URL,
    MANUFACTURER_ID,
    AdvertisingData,
    ATCDevice,
    ATCFirmware,
    ATCProtocol,
    DeviceCapabilities,
    DeviceConfig,
    FirmwareError,
    WakeReason,
)

from .const import DOMAIN, SIGNAL_ATC_WAKE

_LOGGER = logging.getLogger(__package__)

type ATCConfigEntry = ConfigEntry[ATCRuntimeData]


@dataclass
class ATCRuntimeData:
    """Runtime data for an ATC tag entry."""

    coordinator: ATCCoordinator
    # One per tag: ATCDevice serialises connections on its own lock, so a
    # second instance would not be serialised against this one.
    device: ATCDevice
    capabilities: DeviceCapabilities
    # A newer upload supersedes an older rather than queueing behind it.
    upload_task: asyncio.Task[None] | None = None
    # The last image the tag accepted and how it was dithered, so it can be
    # drawn again if the tag loses it. Kept in memory only.
    last_drawn: tuple[Image, DitherMode] | None = None


# Which event entity a wake reason belongs to, and the event it fires there.
# The rest -- timed, network scan, a refused firmware update -- are not
# something anyone pressed or anything an automation can act on.
WAKE_EVENTS: dict[int, tuple[str, str]] = {
    WakeReason.GPIO: ("gpio", "gpio"),
    WakeReason.NFC: ("nfc", "nfc"),
    WakeReason.BUTTON1: ("button", "button1"),
    WakeReason.BUTTON2: ("button", "button2"),
    WakeReason.BUTTON3: ("button", "button3"),
    WakeReason.BOOT: ("restart", "boot"),
    WakeReason.FIRST_BOOT: ("restart", "boot"),
    WakeReason.WATCHDOG_RESET: ("restart", "watchdog"),
}


@dataclass
class ATCUpdate:
    """The state carried in one advertisement."""

    address: str
    advertisement: AdvertisingData


class ATCCoordinator(PassiveBluetoothDataUpdateCoordinator):
    """Tracks one ATC tag through its advertisements."""

    def __init__(
        self,
        hass: HomeAssistant,
        address: str,
        entry_id: str,
        device_config: DeviceConfig | None = None,
    ) -> None:
        """Initialise the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            address,
            BluetoothScanningMode.PASSIVE,
            connectable=True,
        )
        self.data: ATCUpdate | None = None
        self.entry_id = entry_id
        # What the tag reported about itself at setup: its screen type and
        # OEPL hardware type, which name the hardware on its device.
        self.device_config = device_config
        # ATC tags cannot be read back the way an Access Point serves
        # /current/<mac>.raw, so the only picture we can show is the one we
        # last drew.
        self.rendered: bytes | None = None
        # The image CRC the tag advertises while it shows what we last sent.
        self.drawn_crc: int | None = None
        # Called when the tag stops showing that image and shows nothing.
        self.on_image_lost: Callable[[], None] | None = None

    @callback
    def async_set_rendered(self, image: bytes) -> None:
        """Remember the image last drawn for this tag."""
        self.rendered = image
        self.async_update_listeners()

    @callback
    @override
    def _async_handle_bluetooth_event(
        self,
        service_info: BluetoothServiceInfoBleak,
        change: BluetoothChange,
    ) -> None:
        """Parse an advertisement, if it is one of ours."""
        if (raw := service_info.manufacturer_data.get(MANUFACTURER_ID)) is not None:
            try:
                advertisement = ATCProtocol.parse_advertising_data(raw)
            except ValueError as err:
                _LOGGER.debug(
                    "%s: could not parse advertisement: %s",
                    service_info.address,
                    err,
                    exc_info=True,
                )
            else:
                previous = self.data.advertisement if self.data else None
                self.data = ATCUpdate(
                    address=service_info.address, advertisement=advertisement
                )
                if previous is None or previous.fw_version != advertisement.fw_version:
                    self._async_sync_firmware_version(advertisement.fw_version)
                if previous is not None:
                    self._async_check_wake(previous, advertisement)
                    self._async_check_image(previous, advertisement)

        super()._async_handle_bluetooth_event(service_info, change)

    @callback
    def _async_check_wake(
        self, previous: AdvertisingData, advertisement: AdvertisingData
    ) -> None:
        """Fire an event when the tag advertises a new wake reason.

        An advertisement cannot be acknowledged, so the tag repeats the reason
        for a while and counts events in the same byte. A change of reason or
        count is a new event; the same one again is the same event. The first
        advertisement after startup has nothing to compare with, so whatever
        it carries happened before we were listening.
        """
        reason = advertisement.wake_reason
        if reason is None or previous.wake_reason is None:
            return
        if (reason, advertisement.wake_counter) == (
            previous.wake_reason,
            previous.wake_counter,
        ):
            return
        if (event := WAKE_EVENTS.get(reason)) is None:
            return
        key, event_type = event
        self._async_enable_speculative_entity(key)
        async_dispatcher_send(
            self.hass, f"{SIGNAL_ATC_WAKE}_{self.entry_id}", event_type
        )

    @callback
    def _async_enable_speculative_entity(self, key: str) -> None:
        """Enable an event entity created disabled, once it fires for real.

        As for tags behind an Access Point: nothing says whether this unit has
        buttons or a GPIO wired, so those start disabled. Only entities this
        integration disabled are touched.
        """
        registry = er.async_get(self.hass)
        entity_id = registry.async_get_entity_id(
            "event", DOMAIN, f"{self.entry_id}_{key}"
        )
        if entity_id is None or (record := registry.async_get(entity_id)) is None:
            return
        if record.disabled_by is er.RegistryEntryDisabler.INTEGRATION:
            _LOGGER.debug("Enabling %s after a real event", entity_id)
            registry.async_update_entity(entity_id, disabled_by=None)

    @callback
    def _async_check_image(
        self, previous: AdvertisingData, advertisement: AdvertisingData
    ) -> None:
        """Notice the tag losing the image we sent it.

        Only a change from our image to nothing counts. Anything else drawing
        on the tag changes the CRC to something other than ours, and then
        what it shows is no longer ours to restore; a redraw that fails leaves
        the tag blank without changing again, so it is not retried forever.
        """
        if (
            self.drawn_crc is not None
            and previous.image_crc == self.drawn_crc
            and advertisement.image_crc == BLANK_IMAGE_CRC
        ):
            _LOGGER.debug("%s no longer shows the image last sent", self.address)
            if self.on_image_lost is not None:
                self.on_image_lost()

    @callback
    def _async_sync_firmware_version(self, version: int) -> None:
        """Show the firmware the tag advertises on its device.

        It is only known from advertisements, and changes when it updates.
        """
        registry = dr.async_get(self.hass)
        device = registry.async_get_device_by_identifier(
            (DOMAIN, f"{self.entry_id}_{self.address}"), self.entry_id
        )
        if device is not None:
            registry.async_update_device(
                device.id, sw_version=format_tag_firmware_version(version)
            )


# atc1441 publishes new builds every few weeks, so once a day is plenty.
ATC_FIRMWARE_CHECK_INTERVAL = timedelta(days=1)
ATC_FIRMWARE: HassKey[ATCFirmwareCoordinator] = HassKey(f"{DOMAIN}_atc_firmware")


class ATCFirmwareCoordinator(DataUpdateCoordinator[ATCFirmware]):
    """Fetches the ATC firmware atc1441 publishes, for every ATC tag.

    One image serves every tag running the firmware, so one check serves
    every entry. Its version is read from the image; py-atc-ble-oepl checks
    the image is one a tag would install.
    """

    def __init__(self, hass: HomeAssistant) -> None:
        """Set up the coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN} ATC firmware",
            config_entry=None,
            update_interval=ATC_FIRMWARE_CHECK_INTERVAL,
        )

    async def _async_update_data(self) -> ATCFirmware:
        """Download the image and check it."""
        session = async_get_clientsession(self.hass)
        try:
            async with session.get(FIRMWARE_URL, raise_for_status=True) as response:
                data = await response.read()
            return ATCFirmware.from_bytes(data)
        except (aiohttp.ClientError, TimeoutError, FirmwareError) as err:
            raise UpdateFailed(
                translation_domain=DOMAIN,
                translation_key="release_check_failed",
                translation_placeholders={"error": str(err)},
            ) from err


async def async_get_atc_firmware(hass: HomeAssistant) -> ATCFirmwareCoordinator:
    """Return the shared ATC firmware check, starting it on first use."""
    if (coordinator := hass.data.get(ATC_FIRMWARE)) is None:
        coordinator = hass.data[ATC_FIRMWARE] = ATCFirmwareCoordinator(hass)
        # Not a first refresh: an unreachable GitHub must not keep a tag from
        # setting up, only leave the latest version unknown.
        await coordinator.async_refresh()
    return coordinator
