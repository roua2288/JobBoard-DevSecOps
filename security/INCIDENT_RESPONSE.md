# Réponse à incident — JobBoard (4.7)

## 1. Détecter

Surveiller les événements de sécurité :
- access_denied : accès non autorisé.
- login_blocked : tentatives de connexion répétées.
- csrf_rejected : requête CSRF invalide.
- upload_rejected : fichier non conforme.

Consulter Prometheus sur http://localhost:9090/alerts.

Analyser les journaux avec :

    docker logs -f jobboard-monitoring-jobboard-1 | python -u scripts/detect.py

Conserver les timestamps, les identifiants de corrélation
et les alertes sans exposer les données sensibles.

## 2. Contenir

Identifier le compte concerné depuis le journal administrateur.
Suspendre temporairement le compte suspect.
Vérifier que sa session ne permet plus d'accéder au tableau de bord.
Conserver les preuves de suspension.

## 3. Éradiquer

Analyser la cause de l'incident.
Vérifier les contrôles d'accès et les protections existantes.
Corriger toute vulnérabilité effectivement identifiée.
Exécuter les tests de non-régression :

    python -m pytest tests/ -q

En cas de compromission d'un secret, appliquer la procédure
de rotation décrite dans security/SECRETS.md.

## 4. Rétablir

Réactiver le compte après investigation.
Vérifier la connexion et les fonctionnalités autorisées.
Contrôler la disponibilité de JobBoard avec /health.
Vérifier la collecte Prometheus et l'état des alertes.

## 5. Apprendre

Documenter la chronologie, les causes, les actions réalisées,
les résultats et les améliorations proposées.

Conserver les preuves dans evidence/monitoring/.

## Scénario de validation

1. Utiliser un compte recruteur fictif.
2. Demander l'accès à la ressource administrative /metrics.
3. Vérifier le refus HTTP 403.
4. Observer access_denied dans les journaux JSON.
5. Vérifier l'alerte JobBoardAccessDenied dans Prometheus.
6. Suspendre le compte depuis le tableau de bord administrateur.
7. Vérifier le blocage de la session.
8. Exécuter les tests de sécurité.
9. Réactiver le compte et vérifier la connexion.
10. Documenter les résultats.

## Limites

Le détecteur Python produit des alertes JSON sur stdout.
Le confinement et le rétablissement sont effectués manuellement.
Aucune notification externe n'est actuellement configurée.
