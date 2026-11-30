# Conformité au cahier des charges — 4.2 et 4.3

## 4.2 Failles initiales et modèle de menace

| Exigence | Réponse | Où |
|---|---|---|
| Base volontairement imparfaite, ≥ 4 failles distinctes | **8 failles** de 5 catégories OWASP (A01 ×3, A02, A05 ×2, A06, A07) | [VULNERABILITIES.md](VULNERABILITIES.md), commit initial `4374948` |
| Modèle de menace STRIDE ou équivalent | STRIDE sur schéma de flux et frontières de confiance, 6 catégories + chaîne d'approvisionnement | [THREAT_MODEL.md](THREAT_MODEL.md) |
| Cartographie OWASP Top 10 en vigueur | Édition **2025**, + CWE pour chaque faille | THREAT_MODEL.md §3-4, VULNERABILITIES.md |
| Documenter chaque faille AVANT correction : emplacement, cause, impact | Tableau « Constats initiaux » (route, cause, impact, reproduction) | VULNERABILITIES.md |
| Vérification : décrite | ✅ | idem |
| Vérification : exploitée en démonstration | ✅ `python scripts/before_after.py` rejoue les 8 attaques sur le commit initial (8/8 exploitées) | [evidence/F1-F8-before-after.txt](../evidence/F1-F8-before-after.txt), [evidence/lab07-4.2.txt](../evidence/lab07-4.2.txt) |
| Vérification : corrigée | ✅ même rejeu sur le code corrigé (8/8 neutralisées) + 28 tests Pytest | idem, `tests/`, REMEDIATION_*.md |

## 4.3 Pipeline et étape de sécurité bloquante

| Contrôle exigé | Outil · job (`.github/workflows/security.yml`) | Bloquant | Preuve de blocage |
|---|---|---|---|
| Analyse statique du code | Semgrep · `sast` (règles F1-F8 + génériques) | `--error` : toute règle ERROR | [evidence/gate-sast-proof.txt](../evidence/gate-sast-proof.txt) : 5 findings sur le code initial (exit 1), 0 sur le code corrigé (exit 0) |
| Analyse des dépendances | Trivy fs · `sca` | HIGH, CRITICAL, `exit-code 1` | Job `proof-critical-vuln-blocks` (`gate-proof.yml`) ; branche `proof/critical` |
| Analyse de l'image | Trivy image · `container` | HIGH, CRITICAL, `exit-code 1` | idem (SCA et image partagent la politique) |
| Détection de secrets avec caviardage | Gitleaks 8.21.2 · `secrets` (`--redact=100`, historique complet) | toute détection, `exit-code 1` | [evidence/gate-secrets-proof-local.txt](../evidence/gate-secrets-proof-local.txt) (exit 1, `Secret = REDACTED`) ; job `proof-secret-blocks` ; branche `proof/secret` |
| Analyse des fichiers de déploiement | Trivy config · `iac` (`k8s/` et `Dockerfile`) | HIGH, CRITICAL, `exit-code 1` | politique identique |
| Politique écrite : gravité, exceptions, échéance, **justification de chaque seuil** | [GATE_POLICY.md](GATE_POLICY.md), [EXCEPTIONS.md](EXCEPTIONS.md), `scripts/check_exceptions.py` | échéance contrôlée par le build | — |
| Vérification : secret poussé ou vulnérabilité critique → pipeline en échec, preuve à l'appui | [PROOF_GATES.md](PROOF_GATES.md) | — | voir ci-dessus |

### Ce qui reste à faire par l'équipe (impossible depuis l'environnement de rédaction)
1. Après le push : lancer **Gate Proof** (onglet Actions) et/ou pousser `proof/secret` et `proof/critical` ; ranger les captures dans `evidence/` ([PROOF_GATES.md](PROOF_GATES.md) §B).
2. Vérifier que le run complet de `security.yml` est vert sur `main` après fusion ; si Trivy signale un HIGH/CRITICAL, corriger la dépendance ou enregistrer une exception selon la politique.
3. Faire confirmer par un second membre le classement des faux positifs GL-001/GL-002 ([EXCEPTIONS.md](EXCEPTIONS.md)).
