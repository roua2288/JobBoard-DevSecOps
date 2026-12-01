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
