# Niveau 0

1. Le jeton s'obtient avec POST. On envoie des identifiants pour créer un
   nouveau jeton. GET sert seulement à lire une ressource.

2. Le jeton est envoyé dans l'en-tête X-Auth-Token. Quand il expire
   (environ 1 heure), l'API répond 401 et il faut en redemander un.

3. Le campus compte 4 équipements (sw1, sw2, sw3, sw4).
   Aucun n'est injoignable.

4. La requête sans jeton renvoie 401 (Unauthorized) : le serveur refuse
   car il ne sait pas qui nous sommes.

5. 200 : la requête a réussi.
   201 : un objet a été créé.
   204 : réussi, mais la réponse est vide.
   401 : non authentifié (identifiants ou jeton absents ou faux).
   404 : la ressource demandée n'existe pas.

6. La liste est dans la clé "response". Trois champs d'un équipement :
   hostname, managementIpAddress, reachabilityStatus.

## Preuve : une requête réussie
-
# Niveau 1

1. Le paramètre `timeout` limite le temps d'attente d'une réponse. Sans lui,
   si la sandbox ne répond plus, le script reste bloqué indéfiniment et
   l'utilisateur ne sait pas si c'est une panne ou un bug.

2. `raise_for_status()` lève une exception `HTTPError` si le code de réponse
   est >= 400 (4xx ou 5xx). Cela permet de détecter les erreurs (401, 404,
   500...) et de les traiter proprement au lieu de continuer avec des données
   invalides.

3. RANGER les mots de passe dans `.env` sépare les secrets du code. Le code
   peut être partagé ou publié sur Git sans risque de fuite. Les mots de
   passe restent locaux sur la machine de l'étudiant.

4. `verify=False` désactive la vérification du certificat TLS. En production,
   cela expose à une attaque Man-in-the-Middle (MITM) : un attaquant pourrait
   intercepter la connexion et voler le jeton ou le mot de passe.

# Niveau 2

1. Non. Les trois réponses ont une clé "response", mais leur contenu diffère.
   La santé des clients est la plus difficile à lire, car les données sont
   imbriquées (response > scoreDetail > scoreCategory > value).

2. Le rapport fait 5 requêtes : 1 pour le jeton et 4 GET. Pour aller plus vite
   toutes les 5 minutes, on peut réutiliser le jeton (valable environ 1 heure),
   garder la connexion ouverte et lancer les GET en parallèle.

3. Avec SNMP, on interroge chaque équipement et on reçoit des valeurs brutes.
   Catalyst Center centralise tout, calcule des scores de santé, classe les
   incidents par priorité et répond en JSON par une seule API.


   Preuve du seuil à 100 : le score réel de la sandbox est 100, donc l'alerte
de score ne se déclenche pas. La preuve a été faite avec les données du
plan B (score 75).

# Niveau 3 — Configurer un routeur IOS XE par API

1. Lancez creer deux fois. Quels codes HTTP obtenez-vous, et pourquoi sont-ils différents ?
Le premier PUT renvoie 201 Created (création de l'interface). Le second renvoie 204 No Content (ou 200 OK), car PUT est idempotent : l'interface existe déjà avec la même configuration, elle est simplement remplacée/mise à jour sans doublon. En mode plan B (sandbox 8000 injoignable), le script affiche « plan B, aucune écriture envoyée ».

2. PUT, PATCH ou POST pour créer une interface : quelle différence ?
- POST crée une ressource dans une collection (le serveur choisit l'identifiant).
- PUT crée ou remplace une ressource à un identifiant connu (interface=Loopback188) : idempotent.
- PATCH modifie partiellement une ressource existante sans la remplacer.
Pour une interface YANG, on utilise PUT car on connaît son nom et on veut créer ou mettre à jour la ressource complète.

3. Comparez la Loopback lue en RESTCONF (JSON) et en NETCONF (XML) : est-ce le même modèle YANG ?
Oui, c'est le même modèle YANG (ietf-interfaces + ietf-ip). RESTCONF le sérialise en JSON, NETCONF en XML. Les mêmes champs (name, description, type, enabled, ipv4.address) se retrouvent dans les deux formats.

4. Connectez-vous en SSH au routeur et tapez show running-config interface Loopback1xx : que voyez-vous ?
On voit la configuration de Loopback188 :
interface Loopback188
 description Projet Atlas - etudiant E88
 ip address 10.100.88.1 255.255.255.255
 no shutdown
(En plan B : non exécuté, la sandbox n'étant pas joignable sur le port 443.)

# Niveau 4 — Datacenter SDN avec ACI

1. Lancez deployer deux fois : que se passe-t-il ? Pourquoi est-ce une qualité ?
Le second POST sur /api/mo/uni.json renvoie HTTP 200 sans erreur : ACI met à jour/ignore les objets déjà présents. C'est l'idempotence : relancer le déploiement ne crée pas de doublon et ne casse pas l'existant. L'outil peut être relancé sans risque.

2. Quel EPG fournit le contrat, lequel le consomme ? Que se passe-t-il pour un flux HTTP de web vers db ?
db fournit le contrat (fvRsProv), web le consomme (fvRsCons). Le contrat n'autorise que TCP 5432 (PostgreSQL). Un flux HTTP (port 80) de web vers db est bloqué, car seul le port 5432 est autorisé.

3. Ouvrez l'interface web de l'APIC et retrouvez votre tenant : quel lien voyez-vous entre l'objet de l'interface et votre JSON ?
L'interface APIC affiche le tenant Atlas-E88 avec 1 VRF, 1 Bridge Domain, 2 EPG et le contrat web-vers-db. C'est exactement le contenu de modele_tenant() (classe fvTenant + enfants fvCtx, fvBD, fvAp/fvAEPg, vzFilter/vzBrCP). L'interface web n'est qu'une vue graphique des objets créés par le POST /api/mo/uni.json.

4. Comparez avec le niveau 3 : ici, on décrit une intention ou on configure des équipements ?
Niveau 3 : on configure un équipement (le routeur) interface par interface via RESTCONF/NETCONF. Niveau 4 : on décrit une intention (tenant, VRF, BD, EPG, contrat) que le contrôleur ACI traduit et applique au fabric, sans toucher aux équipements un par un.