import sys
import requests
from commun import (DELAI, ETUDIANT, PLAN_B, VERIFIER_TLS, executer,
                    numero_etudiant, param, planb)

TENANT = f"Atlas-{ETUDIANT}"

def url(chemin):
    return f"{param('APIC_URL')}{chemin}"

def connexion():
    s = requests.Session()
    s.verify = VERIFIER_TLS
    if not PLAN_B:
        corps = {"aaaUser": {"attributes": {"name": param("APIC_USER"), "pwd": param("APIC_PASSWORD")}}}
        s.post(url("/api/aaaLogin.json"), json=corps, timeout=DELAI).raise_for_status()
    return s

def lire(s, chemin, fichier_planb):
    if PLAN_B:
        return planb(fichier_planb)["imdata"]
    r = s.get(url(chemin), timeout=DELAI)
    r.raise_for_status()
    return r.json()["imdata"]

def lister_tenants(s):
    donnees = lire(s, "/api/class/fvTenant.json", "aci_tenants.json")
    return [o["fvTenant"]["attributes"]["name"] for o in donnees]

def objet(classe, enfants=None, **attributs):
    contenu = {"attributes": attributs}
    if enfants:
        contenu["children"] = enfants
    return {classe: contenu}

def modele_tenant():
    sous_reseau = f"10.{100 + numero_etudiant()}.1.1/24"
    vrf = objet("fvCtx", name="vrf-prod")
    bd = objet("fvBD", name="bd-boutique", enfants=[
        objet("fvRsCtx", tnFvCtxName="vrf-prod"),
        objet("fvSubnet", ip=sous_reseau)])
    web = objet("fvAEPg", name="web", enfants=[
        objet("fvRsBd", tnFvBDName="bd-boutique"),
        objet("fvRsCons", tnVzBrCPName="web-vers-db")])
    db = objet("fvAEPg", name="db", enfants=[
        objet("fvRsBd", tnFvBDName="bd-boutique"),
        objet("fvRsProv", tnVzBrCPName="web-vers-db")])
    application = objet("fvAp", name="boutique", enfants=[web, db])
    filtre = objet("vzFilter", name="postgresql", enfants=[
        objet("vzEntry", name="tcp-5432", etherT="ip", prot="tcp", dFromPort="5432", dToPort="5432")])
    contrat = objet("vzBrCP", name="web-vers-db", enfants=[
        objet("vzSubj", name="sql", enfants=[objet("vzRsSubjFiltAtt", tnVzFilterName="postgresql")])])
    return objet("fvTenant", name=TENANT, enfants=[vrf, bd, filtre, contrat, application])

def lister(s):
    noms = lister_tenants(s)
    print(f"{len(noms)} tenants sur l'APIC : {', '.join(noms)}")
    return noms

def deployer(s):
    if TENANT in lister_tenants(s):
        return "déjà là"
    if PLAN_B:
        return "créé (Plan B)"
    r = s.post(url("/api/mo/uni.json"), json=modele_tenant(), timeout=DELAI)
    r.raise_for_status()
    return "créé"

def verifier(s):
    donnees = lire(s, f"/api/mo/uni/tn-{TENANT}.json?query-target=subtree&target-subtree-class=fvCtx,fvBD,fvAEPg,vzBrCP", "aci_tenant_contenu.json")
    if not donnees:
        return "absent"
    objets_trouves = set()
    for o in donnees:
        for classe in o.keys():
            objets_trouves.add(classe)
    return f"conforme ({len(objets_trouves)} objets ACI relus)"

def supprimer(s):
    if TENANT not in lister_tenants(s):
        return "déjà absent"
    if PLAN_B:
        return "supprimé (Plan B)"
    r = s.delete(url(f"/api/mo/uni/tn-{TENANT}.json"), timeout=DELAI)
    if r.status_code in (200, 204, 404):
        return "supprimé"
    r.raise_for_status()
    return "supprimé"

ACTIONS = {"lister": lister, "deployer": deployer, "verifier": verifier, "supprimer": supprimer}

def main():
    choix = sys.argv[1:] or ["lister", "deployer", "verifier"]
    if any(a not in ACTIONS for a in choix):
        raise SystemExit("Actions : " + ", ".join(ACTIONS))
    s = connexion()
    for action in choix:
        resultat = ACTIONS[action](s)
        if resultat and action in ("deployer", "supprimer", "verifier"):
            print(f"{TENANT} : {resultat}")

if __name__ == "__main__":
    executer(main)