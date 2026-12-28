from time import monotonic
from homeassistant.components.binary_sensor import BinarySensorEntity, BinarySensorDeviceClass
from . import ReachyEntity


class Presence(ReachyEntity, BinarySensorEntity):
    _attr_device_class = BinarySensorDeviceClass.OCCUPANCY

    @property
    def available(self):
        return self.link.state.count(monotonic()) is not None

    @property
    def is_on(self):
        count = self.link.state.count(monotonic())
        return None if count is None else count>0


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([Presence(entry.runtime_data,"presence","Présence radar")])
