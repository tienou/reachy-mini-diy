"""Reachy Mini DIY. No implicit wake on MQTT connection."""
from datetime import timedelta
from time import monotonic
from homeassistant.components import mqtt
from homeassistant.core import callback
from homeassistant.exceptions import ConfigEntryNotReady, HomeAssistantError
from homeassistant.helpers.event import async_track_time_interval
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.device_registry import DeviceInfo
from .const import DOMAIN, PLATFORMS
from .protocol import State


class Link:
    def __init__(self, hass, prefix):
        self.hass = hass
        self.prefix = prefix
        self.state = State()
        self.listeners = set()

    @callback
    def changed(self, _now=None):
        for listener in tuple(self.listeners):
            listener()

    @callback
    def message(self, msg):
        topic = msg.topic[len(self.prefix)+1:]
        if msg.retain and topic in ("contexte","diagnostic","cibles"):
            return
        if self.state.receive(topic,msg.payload,monotonic()):
            self.changed()

    async def send(self, key, value):
        permission = "reglages" if key=="reglages/set" else "commandes"
        if not self.state.live(monotonic()) or self.state.context(permission) is not True:
            raise HomeAssistantError("Reachy Mini is offline or remote control is disabled")
        await mqtt.async_publish(self.hass, self.prefix+"/"+key, value, qos=0, retain=False)


class ReachyEntity(Entity):
    _attr_has_entity_name = True
    _attr_should_poll = False

    def __init__(self, link, key, label):
        self.link = link
        self.key = key
        self._attr_unique_id = f"{link.prefix}_{key}"
        self._attr_name = label
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN,link.prefix)}, name="Reachy Mini · "+link.prefix,
            manufacturer="Reachy Mini DIY", model="Compagnon Pi 4",
        )

    @property
    def available(self):
        return self.link.state.live(monotonic())

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.link.listeners.add(self.async_write_ha_state)
        self.async_on_remove(lambda: self.link.listeners.discard(self.async_write_ha_state))


async def async_setup_entry(hass, entry):
    if not await mqtt.async_wait_for_mqtt_client(hass):
        raise ConfigEntryNotReady("MQTT is unavailable")
    link = entry.runtime_data = Link(hass, entry.data["prefix"])
    for suffix in ("disponible","etat","contexte","diagnostic","cibles","radar/disponible"):
        cancel = await mqtt.async_subscribe(hass, link.prefix+"/"+suffix, link.message, qos=0)
        entry.async_on_unload(cancel)
    entry.async_on_unload(async_track_time_interval(hass, link.changed, timedelta(seconds=2)))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
