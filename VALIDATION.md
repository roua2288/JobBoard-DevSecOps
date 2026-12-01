# Validation (état courant : 4.2 corrigée, 4.3 en place)

Exécuté localement :
- `python scripts/before_after.py` → 8 failles exploitées avant correction, 8 neutralisées après (`evidence/F1-F8-before-after.txt`).
- `python -m pytest -q` → 28 tests réussis.
- Semgrep (règles `security/semgrep-*.yaml`) : 5 findings bloquants sur le commit initial, 0 sur le code corrigé (`evidence/gate-sast-proof.txt`).
- Gitleaks 8.21.2 : jeton factice dans un dépôt jetable → exit 1, valeur caviardée ; historique réel → aucune fuite (`evidence/gate-secrets-proof-local.txt`).
- `python scripts/check_exceptions.py` → registre d'exceptions valide.

À valider sur GitHub Actions (non exécutable hors CI : Trivy, Docker, ZAP) : run vert de `security.yml` sur `main`, job **Gate Proof**, captures des runs rouges `proof/secret` et `proof/critical` (voir `security/PROOF_GATES.md`).
Kubernetes : procédure distincte, non automatisée par le pipeline.

## 4.6 - Validation DAST

- Tests DAST F1 a F8 : 8/8 valides localement.
- OWASP ZAP 2.17.1 : 11 URLs analysees.
- Resultats : 61 PASS, 7 WARN, 0 FAIL.
- Rapports HTML et JSON generes.
- Trois jobs DAST configures dans security.yml.
- Execution GitHub Actions restant a confirmer.

Preuves et analyse : evidence/DAST-4.6-validation.md

## 4.7 - Observabilite et reponse a incident

Responsable : Roua Ben Amor

### Implementation

- Journaux structures JSON avec identifiant de correlation.
- Exclusion des donnees sensibles des journaux structures.
- Endpoint de metriques protege par un token.
- Collecte Prometheus avec quatre regles de detection.
- Dashboard Grafana avec 12 panels.
- Centralisation des journaux avec Loki et Alloy.
- Collecteur Alloy non-root, sans montage du socket Docker.
- Rotation locale des journaux : 5 Mio et trois sauvegardes.
- Retention Loki configuree a sept jours.
- Demarrage automatise avec scripts/start-monitoring.ps1.

### Validation de l'incident

Incident rejoue le 01/12/2026 :
tentative d'acces non autorise a /metrics.

- Journal access_denied : confirme.
- Correlation ID : 34a6139234134299a26792aa9e41019f.
- Compteur access_denied : 2 vers 3.
- Alerte JobBoardAccessDenied : firing.
- Correlation Loki : confirmee.
- Detecteur Python : unauthorized_access.
- Actions de confinement et de reactivation : enregistrees.
- Connexion apres reactivation : enregistree.
- Tests de non-regression : 33/33.
- Etat final : application healthy, alertes inactive.

### Plan de reponse a incident

Detection, confinement, eradication, retablissement
et retour d'experience.

La detection Prometheus est automatique.
Le traitement de l'incident reste manuel.

### Documentation et preuves

- security/INCIDENT_RESPONSE.md
- security/INCIDENT_REPORT.md
- security/INCIDENT_FINAL_VALIDATION.md
- monitoring/README.md
- evidence/monitoring/final/

### Limites

- Le blocage effectif de la session doit etre confirme
  par une preuve fonctionnelle distincte.
- La rotation est configuree mais son declenchement
  effectif reste a tester.
- Le demarrage est valide sur l'environnement existant.
- Le monitoring Kubernetes reste une extension possible.
- La validation CI/CD finale reste a effectuer.
