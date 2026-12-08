"""Vérifier aussi les composants conservés face aux six branches équipées."""
import sys
from seuil_compartiment import bas, neuf, nom_etage, fils


def verifier(hauteur):
    dest = nom_etage(hauteur)
    modele = bas.charger(dest)
    groupes = {i: [g for g in modele.geoms if neuf.huit.branche(modele.names[g]) == i]
               for i in range(1, 7)}
    for i, geoms in groupes.items():
        if neuf.huit.RODS[i-1] not in [modele.names[g] for g in geoms]:
            raise ValueError(f"Biellette S{i} absente")
    rapport = {}
    for nom in ("servo2040_cablee", "makermind", "pi-axial", *bas.HENGE):
        mesures = modele.measure(bas.fixe(modele, nom), sum(groupes.values(), []), 6.0)
        rapport[nom] = mesures
        print(nom, {p: min(((v["min_borne_mm"], k) for k,v in m.items()), default=(5.96, "hors seuil"))
                    for p,m in mesures.items()}, flush=True)
    fils.enregistrer(dest / "lot-equipe.json", rapport)


if __name__ == "__main__":
    verifier(float(sys.argv[1]))
