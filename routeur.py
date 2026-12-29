import sys
from xml.dom import minidom

import requests

from commun import (DELAI, ETUDIANT, PLAN_B, VERIFIER_TLS, executer,
                    numero_etudiant, param, planb)

ENTETES = {"Accept": "application/yang-data+json",
           "Content-Type": "application/yang-data+json"}


def nom_loopback():
    return f"Loopback1{numero_etudiant():02d}"


def adresse_loopback():
    return f"10.100.{numero_etudiant()}.1"


def appel(methode, chemin, **options):
    """Envoie une requête RESTCONF au routeur."""
    url = (f"https://{param('XE_HOST')}:{param('XE_RESTCONF_PORT', '443')}"
           f"/restconf/data/{chemin}")
    return requests.request(methode, url, headers=ENTETES,
                            auth=(param("XE_USER"), param("XE_PASSWORD")),
                            verify=VERIFIER_TLS, timeout=DELAI, **options)


def get(chemin, fichier_planb):
    if PLAN_B:
        donnees = planb(fichier_planb)
    else:
        r = appel("GET", chemin)
        r.raise_for_status()
        donnees = r.json()
    return next(iter(donnees.values()))


def interfaces():
    return get("ietf-interfaces:interfaces",
               "restconf_interfaces.json").get("interface", [])


def adresse(interface):
    liste = interface.get("ietf-ip:ipv4", {}).get("address", [])
    return f"{liste[0]['ip']}/{liste[0].get('netmask', '')}" if liste else "-"


def lire():
    nom = get("Cisco-IOS-XE-native:native/hostname", "restconf_hostname.json")
    print(f"Routeur : {nom}")
    modele = "{:<20}{:<34}{:<8}{}"
    print(modele.format("Interface", "Adresse", "Active", "Description"))
    for i in interfaces():
        print(modele.format(i["name"], adresse(i), str(i.get("enabled", "-")),
                            i.get("description", "")))


def creer():
    nom = nom_loopback()
    if PLAN_B:
        print(f"{nom} : plan B, aucune écriture envoyée")
        return
    corps = {"ietf-interfaces:interface": {
        "name": nom,
        "description": f"Projet Atlas - etudiant {ETUDIANT}",
        "type": "iana-if-type:softwareLoopback",
        "enabled": True,
        "ietf-ip:ipv4": {"address": [
            {"ip": adresse_loopback(), "netmask": "255.255.255.255"}]}}}
    r = appel("PUT", f"ietf-interfaces:interfaces/interface={nom}", json=corps)
    r.raise_for_status()
    etat = "créée" if r.status_code == 201 else "déjà là"
    print(f"{nom} : {etat} (HTTP {r.status_code})")


def verifier():
    nom = nom_loopback()
    for i in interfaces():
        if i["name"] == nom and adresse(i).startswith(adresse_loopback() + "/"):
            print(f"Vérification : {nom} {adresse(i)} « {i.get('description', '')} »")
            return True
    print(f"Vérification : {nom} absente")
    return False


def netconf():
    nom = nom_loopback()
    if PLAN_B:
        print(planb("netconf_loopback.xml"))
        return
    from ncclient import manager
    filtre = ('<interfaces xmlns="urn:ietf:params:xml:ns:yang:ietf-interfaces">'
              f'<interface><name>{nom}</name></interface></interfaces>')
    try:
        with manager.connect(host=param("XE_HOST"),
                             port=int(param("XE_NETCONF_PORT", "830")),
                             username=param("XE_USER"),
                             password=param("XE_PASSWORD"),
                             hostkey_verify=False, look_for_keys=False,
                             allow_agent=False, timeout=DELAI,
                             device_params={"name": "iosxe"}) as m:
            reponse = m.get_config(source="running", filter=("subtree", filtre))
    except Exception as e:
        raise SystemExit(f"NETCONF impossible ({type(e).__name__}) : {e}")
    print(minidom.parseString(reponse.xml).toprettyxml(indent="  "))


def supprimer():
    nom = nom_loopback()
    if PLAN_B:
        print(f"{nom} : plan B, aucune suppression envoyée")
        return
    r = appel("DELETE", f"ietf-interfaces:interfaces/interface={nom}")
    if r.status_code == 404:
        print(f"{nom} : déjà absente (HTTP 404)")
    else:
        r.raise_for_status()
        print(f"{nom} : supprimée (HTTP {r.status_code})")
    verifier()


ACTIONS = {"lire": lire, "creer": creer, "verifier": verifier,
           "netconf": netconf, "supprimer": supprimer}


def main():
    choix = sys.argv[1:] or ["lire", "creer", "verifier", "netconf"]
    for action in choix:
        if action not in ACTIONS:
            raise SystemExit("Actions : " + ", ".join(ACTIONS))
        ACTIONS[action]()


if __name__ == "__main__":
    executer(main)