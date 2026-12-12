"""Freeze the local physics, webcam tracking service and Vosk worker."""
import importlib.metadata as md
import shutil
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
import PyInstaller.__main__

root = Path.cwd()
sim = root / "simulation"
args = ["--noconfirm", "--clean", "--onedir", "--name", "reachy-engine", "--distpath", "build/engines",
        "--workpath", "build/pyi", "--specpath", "build", "--paths", str(sim)]
for module in ("mujoco","glfw","vosk","sounddevice"):
    args.extend(["--collect-all", module])
if sys.platform == "win32":
    args.extend(["--collect-submodules", "win32ctypes"])
if sys.platform in ("win32", "darwin"):
    args.extend(["--collect-all", "_sounddevice_data"])
elif sys.platform == "linux":
    args.extend(["--add-binary","/usr/lib/x86_64-linux-gnu/libportaudio.so.2:."])
assets = {sim/"atelier"}
pollen = root/"pollen-diy"
assets.add(pollen / "atelier-commun")
scene = pollen/"scene-fixations-options.xml"
robot = pollen/ET.parse(scene).find("include").get("file")
sys.path.insert(0,str(sim))
from pieces_impression import inventaire
from guide_jr import ASSETS as GUIDE_JR, PLATEAU
assets.update((GUIDE_JR, PLATEAU))
assets.update(inventaire(pollen))
assets.update((scene, robot, pollen/"passages-branches.json", sim/"cycle_pollen.npz"))
assets.update((pollen/"scene-compact-k.xml", pollen/"robot-compact-k.xml",
               pollen/"pieces/atelier-k/k9/alimentation.npz",
               pollen/"pieces/atelier-k/mouvements-compact.npz", pollen/"pieces/atelier-k/trajets-connecteurs.json",
               pollen/"pieces/atelier-k/terminaisons-mobiles.json"))
assets.add(root/"impression-mm"/"passage-dht22"/"fil-dht22.json")
assets.add(root/"impression-mm"/"communes"/"oeil-c3")
for fichier in (robot, pollen/"robot-compact-k.xml"):
    for asset in ET.parse(fichier).findall("asset/*[@file]"):
        assets.add((pollen/asset.get("file")).resolve())
for asset in sorted(assets):
    dest = (asset if asset.is_dir() else asset.parent).relative_to(root)
    args.extend(["--add-data", f"{asset}:{dest.as_posix()}"])
PyInstaller.__main__.run([*args,str(sim/"atelier.py")])
shutil.copytree("build/engines/reachy-engine","runtime",dirs_exist_ok=True)
for dist in md.distributions():
    for item in dist.files or []:
        if item.name.upper().startswith(("LICENSE","COPYING","NOTICE")) and dist.locate_file(item).is_file():
            dest=Path("licenses/runtime") / dist.metadata["Name"] / str(item).replace("..","_")
            dest.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(dist.locate_file(item),dest)
