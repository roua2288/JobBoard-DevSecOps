# Preuves de blocage du pipeline (4.3)

Exigence : « un secret poussé ou une vulnérabilité critique fait échouer le pipeline, preuve à l'appui ».

## A. Preuves déjà produites (reproductibles localement)

| Contrôle | Scénario | Résultat observé | Fichier |
|---|---|---|---|
| SAST (Semgrep) | code **avant** correction (commit `4374948`) | 5 findings ERROR, exit 1 → build cassé | `evidence/gate-sast-proof.txt` |
| SAST (Semgrep) | code **après** correction | 0 finding, exit 0 → build passe | idem |
| Secrets (Gitleaks 8.21.2) | dépôt jetable contenant un jeton factice (`ghp_…`) | `leaks found: 1`, exit 1, `Secret = REDACTED` → build cassé | `evidence/gate-secrets-proof-local.txt` |
| Secrets (Gitleaks) | historique réel du projet | `no leaks found`, exit 0 | idem |
| Failles F1–F8 | rejeu des 8 attaques avant/après | 8 exploitées avant, 8 neutralisées après | `evidence/F1-F8-before-after.txt` |

Ces sorties ont été exécutées sur une machine de travail ; Trivy (SCA, image, IaC) et Docker n'y étaient pas utilisables : leur preuve doit venir de GitHub Actions (section B).

## B. Preuves à produire sur GitHub Actions (à faire après le push)

### B1. Job de preuve automatique (le plus simple)
1. Onglet **Actions** → workflow **Gate Proof** → **Run workflow**.
2. Deux jobs doivent être **verts** : `proof-secret-blocks` et `proof-critical-vuln-blocks`. Un job vert signifie que le contrôle (Gitleaks / Trivy) a bien **échoué** sur un secret factice / une dépendance critique (PyYAML 5.3.1, CVE-2020-14343), car le job vérifie `outcome == failure`.
3. Capturer le résumé des jobs et télécharger les artefacts `proof-secret-gate` (rapport caviardé) et `proof-critical-vuln-gate` (tableau Trivy).

### B2. Pipeline réellement rouge (preuve la plus parlante)
```bash
bash scripts/make_proof_branch.sh secret      # ou : critical
git push -u origin proof/secret               # lance security.yml sur la branche jetable
```
- `proof/secret` → le job **Secret Scanning** est rouge, les jobs DAST sont ignorés (`needs`).
- `proof/critical` → les jobs **SCA** et/ou **Container** sont rouges.
- Capturer le run rouge (liste des jobs + log du job en échec, secret caviardé), puis supprimer la branche : `git push origin --delete proof/secret`. Le jeton est factice, aléatoire, et n'existe que sur cette branche jetable ; `main` et `integration` ne le contiennent pas.

### B3. À ranger dans `evidence/`
Captures ou exports nommés `gate-proof-secret-<date>.png`, `gate-proof-critical-<date>.png`, `trivy-sca-proof.txt`. Ne joindre que des sorties réelles ; ne pas retoucher les captures.
