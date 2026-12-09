"""Event entities for wake-ups a tag running ATC firmware advertises.

Firmware that sets ``CAPABILITY_ADV_EXTENDED`` puts why it last woke into its
advertisements: a button, an NFC tap, a GPIO, or a restart. Older firmware
says nothing of the kind, so these entities are only created once an
advertisement shows the tag can report them.

As for tags behind an Access Point, buttons and GPIO are created disabled and
enable themselves on their first real event: nothing the tag reports says
whether this unit has them wired. NFC is known from the tag's own config.
"""

from __future__ import annotations

from homeassistant.components.event import EventEntity, EventEntityDescription
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .atc_coordinator import ATCConfigEntry, ATCCoordinator
from .const import SIGNAL_ATC_WAKE
from .entity import ATCEntity

ATC_EVENT_TYPES: tuple[EventEntityDescription, ...] = (
    EventEntityDescription(
        key="button",
        translation_key="button",
        event_types=["button1", "button2", "button3"],
        entity_registry_enabled_default=False,
    ),
    EventEntityDescription(key="nfc", translation_key="nfc", event_types=["nfc"]),
    EventEntityDescription(
        key="gpio",
        translation_key="gpio",
        event_types=["gpio"],
        entity_registry_enabled_default=False,
    ),
    EventEntityDescription(
        key="restart", translation_key="restart", event_types=["boot", "watchdog"]
    ),
)


def _supported(coordinator: ATCCoordinator, key: str) -> bool:
    """Whether the tag should have an event entity of kind *key*."""
    if key != "nfc":
        return True
    config = coordinator.device_config
    # Without its config there is nothing to go on, and a tag that reports a
    # tap has proved it anyway.
    return config is None or config.nfc_enabled


async def async_setup_entry(
    hass: HomeAssistant,  # noqa: ARG001
    entry: ATCConfigEntry,
    async_add_entities: AddConfigEntryEntitiesCallback,
) -> None:
    """Set up event entities once the tag shows it reports wake-ups."""
    coordinator = entry.runtime_data.coordinator
    added = False

    @callback
    def _async_add_when_supported() -> None:
        nonlocal added
        data = coordinator.data
        if added or data is None or data.advertisement.wake_reason is None:
            return
        added = True
        async_add_entities(
            ATCEvent(coordinator, entry.entry_id, description)
            for description in ATC_EVENT_TYPES
            if _supported(coordinator, description.key)
        )

    entry.async_on_unload(coordinator.async_add_listener(_async_add_when_supported))


class ATCEvent(ATCEntity, EventEntity):
    """A kind of wake-up reported by a tag running ATC firmware."""

    entity_description: EventEntityDescription

    def __init__(
        self,
        coordinator: ATCCoordinator,
        entry_id: str,
        description: EventEntityDescription,
    ) -> None:
        """Set up the entity."""
        super().__init__(coordinator, entry_id, description)
        self._entry_id = entry_id

    async def async_added_to_hass(self) -> None:
        """Subscribe to wake-ups of this tag."""
        await super().async_added_to_hass()
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass, f"{SIGNAL_ATC_WAKE}_{self._entry_id}", self._handle_wake
            )
        )

    @callback
    def _handle_wake(self, event_type: str) -> None:
        """Record a wake-up of our kind."""
        if event_type not in (self.entity_description.event_types or ()):
            return
        self._trigger_event(event_type)
        self.async_write_ha_state()
