"""Les clés de conversation restent dans le coffre natif du compte utilisateur."""
import re
import sys

from conversation import ErreurVoix

SERVICE = "Atelier Reachy / voix"


def coffre(action, fournisseur, cle=None):
    if fournisseur not in ("openai", "gemini") or action not in ("statut", "enregistrer", "oublier", "utiliser"):
        raise ValueError("Action de coffre invalide.")
    if action == "enregistrer" and (not isinstance(cle, str) or not re.fullmatch(r"[A-Za-z0-9._-]{12,512}", cle)):
        raise ErreurVoix("Vérifie la clé avant de l’enregistrer.")
    try:
        if sys.platform == "win32":
            from keyring.backends.Windows import WinVaultKeyring
            trousseau = WinVaultKeyring()
        elif sys.platform == "darwin":
            from keyring.backends.macOS import Keyring
            trousseau = Keyring()
        else:
            from keyring.backends.SecretService import Keyring
            trousseau = Keyring()
        # Des cibles séparées évitent l'ambiguïté d'identifiant du coffre Windows.
        service = SERVICE + "/" + fournisseur
        if action == "enregistrer":
            trousseau.set_password(service, fournisseur, cle)
        valeur = trousseau.get_password(service, fournisseur)
        if action == "oublier" and valeur is not None:
            trousseau.delete_password(service, fournisseur)
            valeur = None
        return valeur if action == "utiliser" else {"enregistree": bool(valeur)}
    except Exception:
        raise ErreurVoix("Le coffre d’identifiants du système est indisponible.") from None
