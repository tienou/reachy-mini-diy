from homeassistant.components.select import SelectEntity
from .settings import CHOIX, Setting


class Choice(Setting, SelectEntity):
    def __init__(self, link, key, label, options):
        super().__init__(link, key, label)
        self._attr_options = list(options)

    def valid(self, value):
        return value in self.options

    @property
    def current_option(self):
        value = self.link.state.context(self.key)
        return value if self.valid(value) else None

    async def async_select_option(self, option):
        await self.write_setting(option)


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(Choice(entry.runtime_data, k, *v) for k, v in CHOIX.items())
