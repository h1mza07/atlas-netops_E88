import csv

import requests

from commun import DELAI, DOSSIER, PLAN_B, VERIFIER_TLS, executer, param, planb

COLONNES = ["Nom", "Adresse IP", "Modèle", "Version", "État"]


def jeton():
    """Demande un jeton d'authentification à Catalyst Center."""
    if PLAN_B:
        return "jeton-plan-b"
    r = requests.post(f"{param('DNAC_URL')}/dna/system/api/v1/auth/token",
                      auth=(param("DNAC_USER"), param("DNAC_PASSWORD")),
                      verify=VERIFIER_TLS, timeout=DELAI)
    r.raise_for_status()
    return r.json()["Token"]


def lire(chemin, token, fichier_planb):
    """Envoie un GET et renvoie le contenu de la clé 'response'."""
    if PLAN_B:
        return planb(fichier_planb)["response"]
    r = requests.get(f"{param('DNAC_URL')}{chemin}",
                     headers={"X-Auth-Token": token},
                     verify=VERIFIER_TLS, timeout=DELAI)
    r.raise_for_status()
    return r.json()["response"]


def equipements(token):
    return lire("/dna/intent/api/v1/network-device", token,
                "dnac_network_device.json")


def main():
    token = jeton()
    lignes = [[e.get("hostname") or "-",
               e.get("managementIpAddress") or "-",
               e.get("platformId") or "-",
               e.get("softwareVersion") or "-",
               e.get("reachabilityStatus") or "-"]
              for e in equipements(token)]

    modele = "{:<20}{:<16}{:<18}{:<14}{}"
    print(modele.format(*COLONNES))
    for ligne in lignes:
        print(modele.format(*ligne))

    with open(DOSSIER / "inventaire.csv", "w", newline="", encoding="utf-8-sig") as f:
        ecrivain = csv.writer(f, delimiter=";")
        ecrivain.writerow(COLONNES)
        ecrivain.writerows(lignes)

    print(f"\n{len(lignes)} équipements · fichier : inventaire.csv")


if __name__ == "__main__":
    executer(main)