"""Offline speech commands shared by both desktop builds."""
import os
import re
import unicodedata
from pathlib import Path

COMMANDS = {
    "fr": (("oui", "dis oui"), ("dodo", "fais dodo", "fait dodo"), ("réveille-toi",)),
    "en": (("yes", "say yes"), ("go to sleep", "sleep"), ("wake up",)),
    "de": (("ja", "sag ja"), ("schlaf ein", "geh schlafen"), ("wach auf",)),
    "es": (("sí", "di que sí"), ("a dormir", "duérmete"), ("despierta",)),
    "it": (("sì", "di sì"), ("fai la nanna", "dormi"), ("svegliati",)),
    "pt": (("sim", "diz sim"), ("vai dormir", "dorme"), ("acorda",)),
    "nl": (("ja", "zeg ja"), ("ga slapen", "slaap"), ("word wakker",)),
}


def normalize(text):
    return " ".join(re.findall(r"[^\W_]+", unicodedata.normalize("NFC", text.casefold())))


def interpret(text, language):
    phrase = normalize(text)
    if language == "fr":
        phrase = re.sub(r"^(reachy|richie|ritchi) | (reachy|richie|ritchi)$", "", phrase).strip()
    for command, alternatives in zip(("OUI", "DODO", "REVEIL"), COMMANDS[language]):
        if any(phrase == normalize(choice) for choice in alternatives):
            return command
    if language == "fr" and "oui" in phrase.split():
        return "OUI"


def model_path(language):
    base = os.getenv("REACHY_MODELS")
    if base:
        return Path(base) / language
    if language == "fr" and os.getenv("REACHY_MODELE_VOSK"):
        return Path(os.environ["REACHY_MODELE_VOSK"])
    return Path(__file__).resolve().parents[1] / "models" / language
