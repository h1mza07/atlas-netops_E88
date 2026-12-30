import argparse
import sys
from commun import ETUDIANT, executer
import inventaire
import sante
import routeur
import datacenter

def cmd_inventaire():
    inventaire.main()

def cmd_sante():
    sante.main()

def cmd_deployer():
    print(f"Déploiement de l'application de l'étudiant {ETUDIANT}")
    
    # 1. Routeur
    statut_routeur = routeur.creer()
    print(f"1/3 Routeur : {routeur.nom_loopback()} {statut_routeur}")
    
    # 2. Datacenter
    s = datacenter.connexion()
    statut_dc = datacenter.deployer(s)
    print(f"2/3 Datacenter: {datacenter.TENANT} {statut_dc}")
    
    # 3. Vérification
    statut_verif = datacenter.verifier(s)
    print(f"3/3 Vérification: {statut_verif}")

def cmd_etat():
    print(f"État de l'application de l'étudiant {ETUDIANT}")
    
    # Routeur
    statut_routeur = routeur.verifier()
    print(f"- Routeur : {routeur.nom_loopback()} {statut_routeur}")
    
    # Datacenter
    s = datacenter.connexion()
    statut_dc = datacenter.verifier(s)
    print(f"- Datacenter: {datacenter.TENANT} {statut_dc}")

def cmd_nettoyer():
    print(f"Nettoyage de l'application de l'étudiant {ETUDIANT}")
    
    # 1. Routeur
    statut_routeur = routeur.supprimer()
    print(f"1/2 Routeur : {routeur.nom_loopback()} {statut_routeur}")
    
    # 2. Datacenter
    s = datacenter.connexion()
    statut_dc = datacenter.supprimer(s)
    print(f"2/2 Datacenter: {datacenter.TENANT} {statut_dc}")

def main():
    parser = argparse.ArgumentParser(
        description="Outil d'orchestration NetOps pour Atlas Distribution (Projet ENSA Tanger)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemples d'utilisation :
  python atlas.py inventaire   # Génère l'inventaire du campus (Niveau 1)
  python atlas.py sante        # Génère le rapport de santé (Niveau 2)
  python atlas.py deployer     # Crée la Loopback et le tenant ACI (Niveaux 3 & 4)
  python atlas.py etat         # Vérifie la présence des objets
  python atlas.py nettoyer     # Supprime la Loopback et le tenant ACI
        """
    )
    
    parser.add_argument(
        "commande",
        choices=["inventaire", "sante", "deployer", "etat", "nettoyer"],
        help="La commande à exécuter"
    )
    
    args = parser.parse_args()
    
    if args.commande == "inventaire":
        cmd_inventaire()
    elif args.commande == "sante":
        cmd_sante()
    elif args.commande == "deployer":
        cmd_deployer()
    elif args.commande == "etat":
        cmd_etat()
    elif args.commande == "nettoyer":
        cmd_nettoyer()

if __name__ == "__main__":
    executer(main)