# Rapport d'incident — JobBoard

## 1. Identification

- Section : 4.7 — Observabilité et réponse à incident
- Responsable : Roua Ben Amor
- Date : 1 décembre 2026
- Environnement : laboratoire Docker local
- Type : tentative d'accès non autorisé
- Gravité : Medium / Warning
- Ressource ciblée : /metrics
- Statut : tentative bloquée par le contrôle d'accès

## 2. Description de l'incident

Dans le cadre de notre validation de sécurité, nous avons
simulé une tentative d'accès à une ressource administrative
depuis un compte recruteur non autorisé.

JobBoard a enregistré un événement access_denied.
Le compteur de sécurité est passé de 0 à 2 après deux tests.

Aucune exploitation réussie ni fuite de données n'a été observée.

## 3. Chronologie

Les heures suivantes correspondent à l'heure tunisienne (UTC+1).

| Heure | Action |
|---|---|
| 01:03:08 | Tentative d'accès non autorisé |
| 01:03:54 | Génération de l'alerte JSON |
| 01:43:55 | Action de suspension du compte |
| 01:49:58 | Action de réactivation du compte |
| 01:52:47 | Connexion réussie enregistrée |

Le délai observé de génération de l'alerte JSON est de 46,2 secondes.
Ce délai inclut l'exécution manuelle du détecteur.

## 4. Détection

La tentative a été identifiée grâce aux mécanismes suivants :

- Journalisation structurée au format JSON.
- Identifiant unique de corrélation.
- Compteur jobboard_security_events_total.
- Détecteur Python scripts/detect.py.
- Alerte Prometheus JobBoardAccessDenied à l'état FIRING.

Identifiant de corrélation de l'incident :

    acf7893a22ed44ef93b05808304ee6ec

Cet identifiant apparaît dans le journal applicatif
et dans l'alerte générée par le détecteur.

## 5. Confinement

Le compte recruteur utilisé pour le scénario a fait l'objet
d'une action administrative de suspension.

L'événement user_toggled a été enregistré.

Correlation ID :

    a2ce9dae059e4f20862b16f1cc2e2048

La preuve du blocage effectif de l'ancienne session
reste à compléter.

## 6. Éradication

Le contrôle d'accès a détecté et bloqué la tentative.
Aucune nouvelle vulnérabilité exploitée n'a été identifiée.

Nous avons vérifié les protections existantes en exécutant
les tests de non-régression après intégration des travaux
de gestion des secrets et de durcissement Kubernetes.

Résultat : 33 tests réussis en 21,33 secondes.

Aucun correctif supplémentaire du contrôle d'accès
n'a été nécessaire pour cet exercice.

## 7. Rétablissement

Une action de réactivation du compte a été enregistrée.

Correlation ID :

    1c0cb839b93a4bffa9a97840a6cbd976

Une connexion réussie a ensuite été observée.

Correlation ID :

    deebca39c5c946939333754020688bbd

Les vérifications techniques ont confirmé :

- JobBoard : Healthy.
- Prometheus Target : UP.
- Aucune erreur de collecte.
- Quatre règles d'alerte en état de santé OK.
- Retour des alertes à l'état inactive.

Le journal JSON ne contient pas l'identité du compte connecté.
La validation de son tableau de bord doit être confirmée
par une preuve fonctionnelle.

## 8. Preuves collectées

Les preuves sont disponibles dans evidence/monitoring/.

| Fichier | Description |
|---|---|
| targets-before.json | État initial de la collecte |
| metrics-before.json | Compteurs avant incident |
| alerts-before.json | Règles avant incident |
| incident-alerts.jsonl | Alerte JSON générée |
| metrics-after.json | Compteurs après incident |
| alerts-after.json | État des alertes après incident |
| containment.log | Action de confinement |
| eradication-tests.txt | Tests de non-régression |
| recovery.log | Action de rétablissement |
| recovery-health.txt | Vérification de disponibilité |
| recovery-login.log | Connexion réussie |

## 9. Retour d'expérience

La simulation a permis de vérifier la chaîne de détection
depuis l'application jusqu'aux alertes Prometheus.

La journalisation a été améliorée avec un handler explicite
vers stdout afin de faciliter la collecte par Docker.

Les identifiants de corrélation facilitent le rapprochement
entre les événements et les alertes.

## 10. Améliorations proposées

- Mettre en place un dashboard Grafana.
- Centraliser les journaux avec Loki.
- Automatiser la collecte des journaux avec Alloy.
- Configurer un canal de notification des alertes.
- Compléter les preuves fonctionnelles du confinement.
- Adapter le monitoring au déploiement Kubernetes.
- Vérifier la rétention et la confidentialité des journaux.

## 11. Conclusion

Notre exercice a validé la détection d'une tentative
d'accès non autorisé, la génération d'alertes de sécurité
et les actions administratives de réponse à incident.

Les résultats démontrent le bon fonctionnement du dispositif
d'observabilité dans notre laboratoire Docker.

Les preuves fonctionnelles restantes et les améliorations
proposées permettront de renforcer le dispositif.
