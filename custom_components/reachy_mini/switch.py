from homeassistant.components.switch import SwitchEntity
from .settings import INTERRUPTEURS, Setting


class Toggle(Setting, SwitchEntity):
    def valid(self, value):
        return type(value) is bool

    @property
    def is_on(self):
        value = self.link.state.context(self.key)
        return value if self.valid(value) else None

    async def async_turn_on(self, **kwargs):
        await self.write_setting(True)

    async def async_turn_off(self, **kwargs):
        await self.write_setting(False)


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(Toggle(entry.runtime_data, k, v) for k, v in INTERRUPTEURS.items())
