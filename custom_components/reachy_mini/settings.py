"""Configuration confirmée par le compagnon, jamais anticipée par HA."""
import json
from homeassistant.const import EntityCategory
from homeassistant.exceptions import HomeAssistantError
from . import ReachyEntity

PROFILS = ("calme", "discret", "curieux")
HEURES = {
    "debut_calme": "Début du mode calme",
    "fin_calme": "Fin du mode calme",
    "debut_calme_weekend": "Début du mode calme le week-end",
    "fin_calme_weekend": "Fin du mode calme le week-end",
}
CHOIX = {
    "voix": ("Profil au réveil vocal", PROFILS),
    "scenario": ("Profil au réveil par scénario", PROFILS),
    "profil_force": ("Profil forcé", ("automatique", *PROFILS)),
    "expression_forcee": ("Expression imposée", (
        "automatique", "neutre", "attentif", "calme", "joie", "surpris", "clin d’œil")),
}
INTERRUPTEURS = {
    "horaires_weekend": "Horaires distincts le week-end",
    "eclairage_auto": "Luminosité automatique des yeux",
    "suivi_visages": "Suivi des visages",
    "suivi_voix": "Suivi de la voix",
    "gestes": "Réaction aux gestes",
    "confidentialite_camera": "Confidentialité caméra",
}
NOMBRES = {
    "eclairage_manuel": ("Luminosité manuelle des yeux", 0, 100, "%"),
    "intensite_mouvements": ("Intensité des mouvements de suivi", 0, 100, "%"),
    "seuil_proche_mm": ("Seuil de proximité", 75, 380, "mm"),
    "volume_voix": ("Volume de la voix", 0, 100, "%"),
    "inactivite_min": ("Dodo après inactivité (0 désactive)", 0, 240, "min"),
}


class Setting(ReachyEntity):
    _attr_entity_category = EntityCategory.CONFIG

    @property
    def available(self):
        return (super().available and self.link.state.context("reglages") is True
                and self.valid(self.link.state.context(self.key)))

    async def write_setting(self, value):
        if not self.available or not self.valid(value):
            raise HomeAssistantError("Réglage indisponible ou invalide")
        await self.link.send("reglages/set", json.dumps({self.key: value}, ensure_ascii=False))
