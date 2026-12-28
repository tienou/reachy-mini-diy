"""Protocol and package checks. No broker or hardware required."""
from pathlib import Path
import importlib.util
import json
import unittest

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


if __name__=="__main__":
    unittest.main()
