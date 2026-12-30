## Pannes de sandbox

28/12/2026 01:06 GMT - Catalyst 8000 Always-On (RESTCONF, port 443) :
HTTP/1.1 404 Not Found (serveur openresty) sur
/restconf/data/Cisco-IOS-XE-native:native/hostname.
Niveau 3 réalisé avec PLAN_B=1.

30/12/2026 - Catalyst 8000 Always-On (IOS XE) :
ConnectTimeout (une seule réservation active par compte, l'ACI Simulator était active).
Niveau 5 : seul le routeur (Loopback188) utilise le plan B (réponses du dossier planb/) ;
le reste (ACI, tenant Atlas-E88) est en temps réel sur l'APIC.