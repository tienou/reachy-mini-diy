"""Download verified, versioned speech models. Run from repository root."""
import hashlib
import json
import shutil
import tempfile
import urllib.request
import zipfile
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

def prepare(item):
    language, spec = item
    root = Path("models")
    root.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root) as work:
        archive = Path(work) / "model.zip"
        name = spec["name"]
        url = f"https://alphacephei.com/vosk/models/{name}.zip"
        with urllib.request.urlopen(url, timeout=180) as source, archive.open("wb") as target:
            shutil.copyfileobj(source, target)
        with archive.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != spec["sha256"]:
                raise RuntimeError(f"Invalid model digest: {language}")
        with zipfile.ZipFile(archive) as z:
            z.extractall(work)
        acoustic_models = list(Path(work).rglob("final.mdl"))
        if len(acoustic_models) != 1:
            raise RuntimeError(f"Expected one acoustic model for {language}, found {acoustic_models}")
        directory = acoustic_models[0].parent
        if directory.name == "am":
            directory = directory.parent
        if directory == Path(work):
            archive.unlink()
        shutil.copytree(directory, root / language, dirs_exist_ok=True)
        print(language, name, flush=True)

if __name__ == "__main__":
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(prepare, json.loads(Path("packaging/models.json").read_text()).items()))
