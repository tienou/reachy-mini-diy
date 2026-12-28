import json
from homeassistant.components.time import TimeEntity
from homeassistant.const import EntityCategory
from . import ReachyEntity
from .settings import HEURES


class QuietTime(ReachyEntity, TimeEntity):
    _attr_entity_category = EntityCategory.CONFIG

    @property
    def available(self):
        return (super().available and self.link.state.context("reglages") is True
                and self.native_value is not None)

    @property
    def native_value(self):
        return self.link.state.schedule(self.key)

    async def async_set_value(self, value):
        # The Pi publishes the new value only after durable storage.
        await self.link.send("reglages/set",json.dumps({self.key:value.strftime("%H:%M")}))


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(QuietTime(entry.runtime_data, k, v) for k, v in HEURES.items())
