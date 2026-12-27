from datetime import datetime

from commun import DOSSIER, executer
from inventaire import equipements, jeton, lire

SEUIL_SANTE = 100


def main():
    token = jeton()
    reseau = lire("/dna/intent/api/v1/network-health", token,
                  "dnac_network_health.json")
    clients = lire("/dna/intent/api/v1/client-health", token,
                   "dnac_client_health.json")
    incidents = lire("/dna/intent/api/v1/issues", token, "dnac_issues.json")
    liste = equipements(token)

    sante = reseau[0] if reseau else {}
    score = sante.get("healthScore")
    injoignables = [e.get("hostname") or "-" for e in liste
                    if e.get("reachabilityStatus") != "Reachable"]
    ouverts = sorted(
        [i for i in incidents
         if str(i.get("status", "active")).lower() != "resolved"],
        key=lambda i: i.get("priority", "P4"))
    graves = [i for i in ouverts if i.get("priority") in ("P1", "P2")]

    alertes = []
    if score is not None and score < SEUIL_SANTE:
        alertes.append(f"Santé du réseau à {score}, sous le seuil de {SEUIL_SANTE}")
    if injoignables:
        alertes.append("Équipements injoignables : " + ", ".join(injoignables))
    if graves:
        alertes.append(f"{len(graves)} incident(s) actif(s) de priorité P1 ou P2")

    lignes = [f"# État du campus Atlas · {datetime.now():%d/%m/%Y %H:%M}",
              "", "## Alertes"]
    lignes += [f"- {a}" for a in alertes] or ["- Aucune alerte"]

    lignes += ["", "## Équipements",
               f"- Score global : {score if score is not None else 'inconnu'}",
               f"- En bonne santé : {sante.get('goodCount', '-')}",
               f"- Moyens : {sante.get('fairCount', '-')}",
               f"- En mauvaise santé : {sante.get('badCount', '-')}",
               f"- Injoignables : {len(injoignables)} sur {len(liste)}"]

    lignes += ["", "## Clients"]
    for site in clients:
        for detail in site.get("scoreDetail", []):
            genre = detail.get("scoreCategory", {}).get("value", "-")
            note = detail.get("scoreValue", -1)
            if note == -1:
                lignes.append(f"- {genre} : aucun client")
            else:
                lignes.append(f"- {genre} : {detail.get('clientCount', 0)} clients, score {note}")

    lignes += ["", "## Incidents ouverts"]
    lignes += [f"- {i.get('priority', '-')} : {i.get('name', '-')}"
               for i in ouverts] or ["- Aucun incident"]

    rapport = "\n".join(lignes) + "\n"
    (DOSSIER / "rapport_sante.md").write_text(rapport, encoding="utf-8")
    print(rapport)


if __name__ == "__main__":
    executer(main)