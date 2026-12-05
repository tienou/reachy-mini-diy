"""Tester sous Windows la reconnaissance française et la réaction physique hors micro."""
import os
import subprocess
import tempfile
from pathlib import Path

import mujoco as mj
import numpy as np

from gestes import HERE
from voix import MouvementVocal


SYNTHESE = """
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Speech
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
try {
    $s.SelectVoiceByHints([System.Speech.Synthesis.VoiceGender]::NotSet,
        [System.Speech.Synthesis.VoiceAge]::NotSet, 0,
        [System.Globalization.CultureInfo]::GetCultureInfo('fr-FR'))
    $s.SetOutputToWaveFile($env:REACHY_FICHIER_TEST)
    $s.Speak($env:REACHY_PHRASE_TEST)
} finally { $s.Dispose() }
"""


def verifier():
    m = mj.MjModel.from_xml_path(str(HERE / "reachy_105.xml"))
    d = mj.MjData(m)
    mj.mj_forward(m, d)
    geste = MouvementVocal(m, d)
    with tempfile.TemporaryDirectory() as dossier:
        wav = str(Path(dossier) / "parole.wav")
        for phrase, attendu in [("non", None), ("oui", "OUI"), ("bonjour Reachy", None),
                                 ("mais oui bien sûr", "OUI"), ("Louis", None), ("dis oui", "OUI"),
                                 ("pas de dodo", None), ("fais dodo", "DODO"),
                                 ("oui", "OUI"), ("dodo", "DODO"), ("réveille-toi", "REVEIL"),
                                 ("oui", "OUI")]:
            subprocess.run(["powershell.exe", "-NoProfile", "-Command", SYNTHESE],
                           env=dict(os.environ, REACHY_FICHIER_TEST=wav, REACHY_PHRASE_TEST=phrase),
                           check=True, timeout=15)
            sortie = subprocess.run(["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass",
                                     "-File", str(HERE / "ecouter-oui.ps1"), "-Wav", wav],
                                    check=True, stdout=subprocess.PIPE, encoding="utf-8", timeout=20)
            commandes = [mot for mot in sortie.stdout.splitlines() if mot != "PRET"]
            assert commandes == ([attendu] if attendu else []), (phrase, sortie.stdout)
            dormait = geste.etat == "endormi"
            courbe = []
            for frame in range(150):
                geste.avancer(m, d, commandes[0] if frame == 0 and commandes else None)
                courbe.append(geste.robot.pose(d)[1])
            print(f"{phrase!r} : {geste.etat}, pic {max(courbe):.2f}°, fin {courbe[-1]:.2f}°",
                  flush=True)
            dort = attendu == "DODO" or (dormait and attendu != "REVEIL")
            assert geste.etat == ("endormi" if dort else "éveillé")
            assert abs(courbe[-1] - (8 if dort else 0)) < 1.5
            antennes = [np.degrees(d.joint(c + "_antenna").qpos[0]) for c in ("right", "left")]
            if dort:
                # Antennes passives après la coupure du groupe des neuf servos.
                assert np.allclose(antennes, [-76., 73.], atol=2), antennes
                assert geste.contacts_porteurs(d) == 4 and np.all(d.actuator_force == 0)
            else:
                assert np.allclose(antennes, 0, atol=2)
            if dormait and dort:
                assert np.max(np.abs(np.array(courbe) - 8)) < 1.5
            elif attendu == "OUI":
                assert max(courbe) > 15 and min(courbe) < -3
            elif not attendu:
                assert max(abs(p) for p in courbe) < 1.5
            assert not np.any(d.warning.number)


if __name__ == "__main__":
    verifier()
