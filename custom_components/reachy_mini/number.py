from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.exceptions import HomeAssistantError
from .settings import NOMBRES, Setting


class Level(Setting, NumberEntity):
    _attr_native_step = 1

    def __init__(self, link, key, label, minimum, maximum, unit):
        super().__init__(link, key, label)
        self._attr_native_min_value = minimum
        self._attr_native_max_value = maximum
        self._attr_native_unit_of_measurement = unit
        self._attr_mode = NumberMode.SLIDER if unit == "%" else NumberMode.BOX

    def valid(self, value):
        return type(value) is int and self.native_min_value <= value <= self.native_max_value

    @property
    def native_value(self):
        value = self.link.state.context(self.key)
        return value if self.valid(value) else None

    async def async_set_native_value(self, value):
        if type(value) not in (int, float) or not float(value).is_integer():
            raise HomeAssistantError("Valeur entière requise")
        await self.write_setting(int(value))


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(Level(entry.runtime_data, k, *v) for k, v in NOMBRES.items())
