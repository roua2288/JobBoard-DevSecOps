# JobBoard - Security Monitoring

## Objectif

Detecter les activites suspectes, centraliser les
journaux de securite et faciliter la reponse a incident.

## Architecture

JobBoard -> Prometheus -> Grafana

JobBoard -> JSONL -> Alloy -> Loki -> Grafana

JobBoard -> JSON logs -> Python detector

## Prerequis

- Docker Desktop avec Docker Compose
- Python
- PowerShell

## Demarrage

Depuis la racine du projet :

    powershell -ExecutionPolicy Bypass -File scripts/start-monitoring.ps1

Le script configure les secrets runtime, initialise
les permissions Alloy et demarre les cinq services.

Les mots de passe ne sont pas stockes dans Git.

Sur une installation existante, les secrets sont
recuperes depuis les conteneurs lorsque disponibles.
Conserver les secrets de maniere securisee avant
toute suppression des conteneurs.

## Interfaces

| Service | URL |
|---|---|
| JobBoard | http://localhost:8000 |
| Prometheus | http://localhost:9090 |
| Grafana | http://localhost:3000/d/jobboard-security |
| Loki | http://localhost:3100 |
| Alloy | http://localhost:12345 |

Les ports sont exposes uniquement sur localhost.

## Regles de detection

- JobBoardBruteForce
- JobBoardAccessDenied
- JobBoardCSRFRejected
- JobBoardInvalidUpload

## Rejeu d'un incident

1. Se connecter avec un compte recruteur de test.
2. Acceder a /metrics, reserve a l'administrateur.
3. Observer le journal access_denied.
4. Consulter les alertes Prometheus.
5. Rechercher le Correlation ID dans Grafana Explore.
6. Appliquer le plan de reponse a incident.

## Investigation Loki

Exemple de requete LogQL :

    {service="jobboard"} | json | event="access_denied"

Recherche par identifiant de correlation :

    {service="jobboard"} | json | correlation_id="IDENTIFIANT"

## Tests

    python -m pytest -q

Resultat local apres integration : 33 tests reussis.

## Securite

- Logs structures sans mot de passe, token ou cookie.
- Endpoint interne de metriques protege.
- Alloy non-root.
- Montage des journaux en lecture seule pour Alloy.
- Aucun montage du socket Docker dans Alloy.
- Journaux runtime exclus de Git.
- Rotation locale configuree.
- Retention Loki configuree a sept jours.

## Limites

Cette infrastructure est destinee au laboratoire local.
Loki ne dispose pas d'une authentification propre.
La reponse a incident est manuelle.
La rotation effective et l'installation vierge restent
a valider.
Le monitoring Kubernetes n'est pas encore valide.

## Documents

Voir le dossier security/ pour le plan et les rapports
de reponse a incident.

Les preuves du dernier exercice sont disponibles dans
evidence/monitoring/final/.
