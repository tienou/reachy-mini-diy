from time import monotonic
import math
from homeassistant.components.sensor import SensorEntity, SensorDeviceClass
from homeassistant.const import EntityCategory
from . import ReachyEntity


TYPES = (
    ("etat","État",None,None),
    ("profil","Profil actif",None,None),
    ("origine","Origine du réveil",None,None),
    ("attention","Attention",None,None),
    ("expression","Expression",None,None),
    ("cibles","Cibles radar",None,None),
    ("temperature","Température du corps","°C",SensorDeviceClass.TEMPERATURE),
    ("humidite","Humidité relative","%",SensorDeviceClass.HUMIDITY),
    ("lumiere_brute","Lumière visible et IR","comptes",None),
    ("ir_brut","Infrarouge","comptes",None),
    ("luminosite","Éclairage des yeux","%",None),
    ("proximite_mm","Objet proche","mm",SensorDeviceClass.DISTANCE),
    ("diagnostic","Diagnostic",None,None),
)


class Measure(ReachyEntity, SensorEntity):
    def __init__(self,link,key,label,unit,kind):
        super().__init__(link,key,label)
        self._attr_native_unit_of_measurement=unit
        self._attr_device_class=kind
        if key=="diagnostic":
            self._attr_entity_category=EntityCategory.DIAGNOSTIC

    @property
    def native_value(self):
        state=self.link.state
        if self.key=="cibles":
            return state.count(monotonic())
        if self.key=="etat":
            return state.data.get("etat")
        if self.key=="diagnostic":
            return state.data.get("diagnostic",{}).get("bilan")
        value=state.context(self.key)
        if self._attr_native_unit_of_measurement:
            return value if type(value) in (float,int) and math.isfinite(value) else None
        return value if isinstance(value,str) and len(value)<=64 else None

    @property
    def extra_state_attributes(self):
        if self.key=="diagnostic":
            return self.link.state.data.get("diagnostic",{})
        return None

    @property
    def available(self):
        if self.key=="diagnostic" and monotonic()-self.link.state.dates.get("diagnostic",-1000)>15:
            return False
        return super().available and self.native_value is not None


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities(Measure(entry.runtime_data,*spec) for spec in TYPES)
