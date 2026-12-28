"""Protocol and package checks. No broker or hardware required."""
from pathlib import Path
import importlib.util
import json
import unittest
from unittest.mock import patch, AsyncMock
from types import SimpleNamespace
import sys
import time
import importlib

ROOT=Path(__file__).resolve().parents[1]
FOLDER=ROOT/"custom_components"/"reachy_mini"
spec=importlib.util.spec_from_file_location("reachy_protocol",FOLDER/"protocol.py")
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class TestIntegration(unittest.TestCase):
    def setUp(self):
        self.state=module.State()
        self.state.receive("disponible","online",10)

    def test_expiration(self):
        self.assertFalse(self.state.live(11))
        self.state.receive("contexte","{}",11)
        self.assertTrue(self.state.live(12))
        self.assertFalse(self.state.live(27))

    def test_dodo_et_presence(self):
        s=self.state
        s.receive("etat","endormi",11)
        s.receive("contexte",'{"profil":"calme"}',11)
        s.receive("radar/disponible","online",12)
        self.assertIsNone(s.count(12))
        for i in ("1","2","3","0"):
            self.assertTrue(s.receive("cibles",i,12))
            self.assertEqual(s.count(13),int(i))
        self.assertFalse(s.receive("cibles","4",13))
        self.assertEqual(s.data["etat"],"endormi")
        self.assertIsNone(s.count(17))
        s.receive("disponible","offline",17)
        self.assertFalse(s.live(17))

    def test_clock(self):
        self.state.receive("contexte",'{"debut_calme":"20:30","fin_calme":"08:00"}',5)
        self.assertEqual(str(self.state.schedule("debut_calme")),"20:30:00")
        self.assertEqual(str(self.state.schedule("fin_calme")),"08:00:00")
        self.assertFalse(self.state.receive("contexte","[]",6))
        self.state.receive("contexte",'{"debut_calme":"25:00"}',6)
        self.assertIsNone(self.state.schedule("debut_calme"))

    def test_manifest(self):
        meta=json.loads((FOLDER/"manifest.json").read_text("utf8"))
        self.assertEqual(meta["domain"],FOLDER.name)
        self.assertEqual(meta["dependencies"],["mqtt"])
        self.assertEqual(json.loads((ROOT/"hacs.json").read_text("utf8"))["filename"],"reachy_mini.zip")
        for p in FOLDER.rglob("*.json"):
            self.assertTrue(json.loads(p.read_bytes()))
        for p in FOLDER.glob("*.py"):
            compile(p.read_bytes(),str(p),"exec")


class TestControls(unittest.IsolatedAsyncioTestCase):
    async def test_roundtrip(self):
        # Minimal HA host. Exercise the real entities, MQTT Link and protocol together.
        class Entity:
            def __getattr__(self, key):
                return object.__getattribute__(self,"_attr_"+key)
        mqtt=SimpleNamespace(async_publish=AsyncMock())
        host={
            "homeassistant":SimpleNamespace(),
            "homeassistant.components":SimpleNamespace(mqtt=mqtt),
            "homeassistant.core":SimpleNamespace(callback=lambda f:f),
            "homeassistant.exceptions":SimpleNamespace(ConfigEntryNotReady=Exception,HomeAssistantError=ValueError),
            "homeassistant.const":SimpleNamespace(EntityCategory=SimpleNamespace(CONFIG="config",DIAGNOSTIC="diagnostic")),
            "homeassistant.helpers.event":SimpleNamespace(async_track_time_interval=None),
            "homeassistant.helpers.entity":SimpleNamespace(Entity=Entity),
            "homeassistant.helpers.device_registry":SimpleNamespace(DeviceInfo=dict),
        }
        for platform in ["switch","number","select","time","sensor","binary_sensor","button"]:
            name=platform.title().replace("_","")+"Entity"
            host["homeassistant.components."+platform]=SimpleNamespace(**{name:type(name,(Entity,),{})},
                NumberMode=SimpleNamespace(BOX="box",SLIDER="slider"),
                SensorDeviceClass=SimpleNamespace(TEMPERATURE="temp",HUMIDITY="hum",DISTANCE="distance"),
                BinarySensorDeviceClass=SimpleNamespace(OCCUPANCY="occupancy"))
        with patch.dict(sys.modules,host),patch.object(sys,"path",[str(FOLDER.parent),*sys.path]):
            component=importlib.import_module("reachy_mini")
            link=component.Link(None,"reachy")
            entities=[]
            for name in component.PLATFORMS:
                await importlib.import_module("reachy_mini."+name).async_setup_entry(
                    None, SimpleNamespace(runtime_data=link),entities.extend)
            self.assertEqual(len(entities),35)
            self.assertEqual(len({e.key for e in entities}),35)
            self.assertFalse(any(e.available for e in entities))
            values={"reglages":True,"commandes":True}
            settings=component.settings
            values.update(dict.fromkeys(settings.HEURES,"08:00"))
            values.update(dict.fromkeys(settings.INTERRUPTEURS,False))
            values.update({k:v[1][0] for k,v in settings.CHOIX.items()})
            values.update({k:v[1] for k,v in settings.NOMBRES.items()})
            link.state.receive("disponible","online",time.monotonic())
            link.state.receive("contexte",json.dumps(values),time.monotonic())
            for e in entities:
                if e.key not in values:
                    continue
                self.assertTrue(e.available,e.key)
                if e.key in settings.HEURES:
                    val="20:05"
                    await e.async_set_value(module.time(20,5))
                elif e.key in settings.CHOIX:
                    val=e.options[-1]
                    await e.async_select_option(val)
                elif e.key in settings.INTERRUPTEURS:
                    val=True
                    await e.async_turn_on()
                else:
                    val=e.native_max_value
                    await e.async_set_native_value(float(val))
                args, kwargs=mqtt.async_publish.call_args
                self.assertEqual(args[1],"reachy/reglages/set")
                self.assertEqual(json.loads(args[2]),{e.key:val})
                self.assertFalse(kwargs["retain"])
                self.assertEqual(link.state.context(e.key),values[e.key])
            self.assertEqual(mqtt.async_publish.await_count,19)
            link.state.receive("contexte",'{"reglages":true,"debut_calme":"20:30","fin_calme":"08:00"}',time.monotonic())
            self.assertEqual(sum(e.available for e in entities if e.key in values),2)


if __name__=="__main__":
    unittest.main()
