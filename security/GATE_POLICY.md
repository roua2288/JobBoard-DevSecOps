# Politique de blocage — JobBoard DevSecOps (4.3)

## 1. Principe

Le pipeline `.github/workflows/security.yml` casse le build dès qu'un contrôle dépasse le seuil ci-dessous. Les seuils découlent des actifs à protéger (identités, **CV et données personnelles des candidats**, candidatures) et du coût de chaque erreur : un faux négatif expose des données personnelles, un faux positif coûte quelques minutes de revue. Le seuil est donc strict là où l'impact est élevé et la détection fiable, et tolérant là où l'outil produit surtout du bruit.

## 2. Seuils de blocage et justification

| Contrôle | Outil (job) | Casse le build si… | Justification du seuil | Ne casse pas (suivi) |
|---|---|---|---|---|
| Analyse statique | Semgrep (`sast`) | toute règle de sévérité **ERROR** (règles `security/semgrep-*.yaml`) | Les règles ERROR ne visent que des motifs dont l'exploitation est démontrée dans ce projet (F1, F2, F3, F5, F8) ou critiques par nature (RCE, injection SQL, debug Flask, secret en dur). Sur ce périmètre, la précision est élevée : bloquer est peu coûteux. | WARNING (ex. MD5/SHA-1) : rapport, revue à la prochaine itération |
| Dépendances | Trivy fs (`sca`) | vulnérabilité **HIGH ou CRITICAL**, même sans correctif | HIGH = CVSS ≥ 7,0 : exécution de code, fuite ou contournement d'authentification possibles à distance sur un portail qui stocke des CV. MEDIUM n'est pas bloquant : bloquer dès MEDIUM ferait échouer presque chaque build (volume élevé de CVE sans exploitation possible dans le contexte) et pousserait l'équipe à contourner le contrôle. Bloquer même sans correctif oblige à décider (remplacer la dépendance ou documenter une exception) au lieu d'ignorer le risque. | MEDIUM, LOW : rapport uploadé |
| Image de conteneur | Trivy image (`container`) | vulnérabilité **HIGH ou CRITICAL** dans l'image `reference` | Même raisonnement que les dépendances ; l'image est ce qui s'exécute réellement. Image Alpine minimale pour réduire la surface. | MEDIUM, LOW |
| Secrets | Gitleaks (`secrets`) | **toute** détection dans l'historique complet (`--log-opts=--all`), hors faux positif enregistré (§4) | Un secret poussé doit être considéré compromis dès le push : aucune gravité intermédiaire n'a de sens. Sortie caviardée (`--redact=100`) pour que le rapport CI ne divulgue pas la valeur. | — |
| Fichiers de déploiement | Trivy config (`iac`) sur `k8s/` et `Dockerfile` | mauvaise configuration **HIGH ou CRITICAL** (conteneur privilégié, root, etc.) | Une mauvaise configuration annule les protections applicatives (ex. conteneur root). Seuil aligné sur SCA/image pour avoir une seule règle à retenir. | MEDIUM, LOW (ex. absence de HEALTHCHECK) |
| Tests de non-régression | Pytest (`security-tests`) | **tout** test en échec | Chaque test rejoue une attaque F1–F8 : un échec signifie qu'une faille corrigée est revenue. | — |
| Registre d'exceptions | `scripts/check_exceptions.py` (`secrets`) | exception **expirée**, sans responsable ou > 90 jours | Empêche qu'une exception temporaire devienne permanente en silence. | — |

Les jobs de test dynamique (`dast-*` : contrôles HTTP authentifiés bloquants + ZAP baseline) ne démarrent que si **les cinq contrôles et les tests** ont réussi (`needs:`). ZAP baseline est lancé avec `-I` : ses avertissements (WARN) ne cassent pas le build, ses échecs (FAIL) si ; les contrôles HTTP authentifiés (`scripts/dast_*.py`) sont, eux, tous bloquants.

## 3. Échéances de correction (SLA)

| Gravité | Délai de correction | Pourquoi ce délai |
|---|---|---|
| Secret exposé | **Révocation immédiate (≤ 24 h)**, puis purge d'historique | La valeur est exploitable tant qu'elle n'est pas révoquée |
| CRITICAL | ≤ **7 jours** | Exploitation distante probable, publication d'exploits rapide |
| HIGH | ≤ **30 jours** | Exploitation plausible mais souvent conditionnelle ; cycle de maintenance mensuel |
| MEDIUM | ≤ 90 jours (suivi, non bloquant) | Risque réel mais faible exploitabilité contextuelle |
| LOW | opportuniste | — |

Ces délais sont les durées maximales d'une exception (§4) : on ne peut pas tolérer une vulnérabilité plus longtemps que le délai pour la corriger.

## 4. Exceptions tolérées

1. **Vulnérabilité CRITICAL** : aucune exception, sauf si *aucun correctif n'existe* **et** qu'une mesure compensatoire est en place. Expiration ≤ **7 jours**, renouvelable une fois avec nouvelle approbation.
2. **Vulnérabilité HIGH** : exception possible si le code vulnérable n'est pas atteignable dans JobBoard (justification d'exploitabilité) ou si aucun correctif n'existe. Expiration ≤ **30 jours**.
3. **Faux positif de secret** (valeur fictive vérifiée, déjà révoquée) : exclusion **par empreinte uniquement** dans `.gitleaksignore`, jamais par chemin ni par règle. Revue obligatoire ≤ **90 jours** ; passé ce délai, `check_exceptions.py` casse le build.
4. **Interdit** : suppression globale (désactiver un outil, une règle, un répertoire), exception sans date, sans responsable ou sans justification.

Contenu obligatoire d'une exception : identifiant et emplacement, justification et exploitabilité, mesure compensatoire, responsable, approbateur, date d'expiration. Le registre est `security/EXCEPTIONS.md` ; **aucune exception de vulnérabilité n'est accordée à ce jour**. Deux faux positifs de secret sont enregistrés (GL-001, GL-002).

## 5. Détection et caviardage des secrets

- Historique Git complet analysé (`fetch-depth: 0`, `--log-opts=--all`).
- `--redact=100` : la valeur du secret n'apparaît ni dans les logs ni dans le rapport JSON publié.
- Code de sortie 1 en cas de détection ; rapport caviardé publié (`gitleaks-report`).
- Procédure de réponse : `security/SECRETS.md` (révoquer d'abord, purger ensuite).

## 6. Preuves de blocage

Voir `security/PROOF_GATES.md` : workflow manuel `gate-proof.yml`, branches jetables `proof/*`, et sorties locales dans `evidence/`.

## 7. Limites assumées

- Les règles SAST sont ciblées : elles détectent les motifs listés, pas toute faille ; les failles de logique (F4, F6, F7) reposent sur les tests Pytest et DAST, pas sur Semgrep.
- Les outils dépendent de leurs bases de vulnérabilités à la date du build ; un build vert aujourd'hui peut devenir rouge demain sans changement de code (comportement voulu).
- Les actions GitHub sont référencées par tag ; les figer par SHA de commit est une amélioration restante. Gitleaks est figé sur la version 8.21.2.
- Le déploiement Kubernetes est une procédure distincte, non automatisée par le pipeline.
- Un pipeline vert ne garantit ni l'absence de faille métier ni une sécurité complète.
