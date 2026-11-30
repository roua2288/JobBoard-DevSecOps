# Politique de blocage — JobBoard DevSecOps

## 1. Principe

Le pipeline `.github/workflows/security.yml` bloque le build dès qu'un contrôle dépasse les seuils définis ci-dessous.

Les seuils tiennent compte des actifs à protéger : identités, CV, données personnelles des candidats et candidatures.

Un pipeline vert ne garantit ni l'absence de faille métier ni la sécurité complète de l'application.

## 2. Seuils de blocage

| Contrôle | Outil | Condition bloquante |
|---|---|---|
| Analyse statique (SAST) | Semgrep | Toute règle de sévérité ERROR |
| Dépendances (SCA) | Trivy FS | Toute vulnérabilité HIGH ou CRITICAL |
| Image Docker | Trivy Image | Toute vulnérabilité HIGH ou CRITICAL |
| Secrets | Gitleaks | Toute détection réelle dans l'historique complet |
| Infrastructure as Code | Trivy Config | Toute mauvaise configuration HIGH ou CRITICAL |
| Tests de sécurité | Pytest | Tout test en échec |
| Tests dynamiques | OWASP ZAP et contrôles HTTP authentifiés | Échec d'un contrôle bloquant |

Les vulnérabilités MEDIUM et LOW sont conservées dans les rapports pour suivi et correction.

## 3. Gestion des secrets

- Tout secret exposé est considéré comme compromis.
- La révocation ou rotation du secret doit précéder la purge de l'historique Git.
- Gitleaks analyse l'historique complet avec une sortie caviardée.
- Les faux positifs doivent être justifiés et exclus par empreinte uniquement.

## 4. Échéances de correction

| Gravité | Délai maximal |
|---|---|
| Secret exposé | Révocation immédiate, au plus tard sous 24 h |
| CRITICAL | 7 jours |
| HIGH | 30 jours |
| MEDIUM | 90 jours |
| LOW | Correction opportuniste |

Toute exception doit préciser la vulnérabilité, son exploitabilité, le contrôle compensatoire, le responsable, l'approbation et la date d'expiration.

Les exceptions ne doivent jamais devenir permanentes ou être appliquées globalement.

## 5. Déploiement orchestré et durcissement (4.5)

Le workflow `.github/workflows/k8s-hardening.yml` déploie l'image de JobBoard sur un cluster Kubernetes kind éphémère, créé localement sur le runner GitHub Actions.

Le cluster utilise Calico pour appliquer les politiques réseau.

Les contrôles obligatoires sont :

- Exécution des conteneurs sans privilèges root.
- Security Context restrictif et suppression des capabilities.
- Limitation des ressources CPU et mémoire.
- RBAC appliquant le principe du moindre privilège.
- Injection des secrets à l'exécution, sans exposition dans le dépôt.
- Segmentation réseau avec refus par défaut, puis autorisations ciblées.
- Contrôle d'admission rejetant les charges non conformes.

La validation doit démontrer qu'une charge non durcie est rejetée et que l'application reste accessible après segmentation réseau.

## 6. Tests dynamiques (4.6)

Les tests dynamiques sont exécutés après le déploiement d'une instance vivante dans un environnement dédié.

Les scans authentifiés doivent confirmer au moins deux vulnérabilités avant correction, puis vérifier leur disparition après correction.

La cible dynamique est jetable et ne contient que des comptes de test.

## 7. Observabilité et réponse à incident (4.7)

Les journaux doivent être structurés, comporter un identifiant de corrélation et exclure les données sensibles.

Une attaque rejouée doit être identifiable dans la télémétrie et déclencher le plan de réponse à incident : détection, confinement, éradication, rétablissement et retour d'expérience.

## 8. Exceptions et limites

Aucune suppression globale d'outil ou de règle de sécurité n'est autorisée.

Toute exception future doit être documentée, approuvée, attribuée à un responsable et assortie d'une date d'expiration.

Les versions des outils et des actions CI doivent être fixées après validation pour assurer la reproductibilité.

Un pipeline vert ne constitue pas une garantie absolue de sécurité.