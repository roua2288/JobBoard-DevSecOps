# 4.5 · Déploiement orchestré et durci

**Auteur :** Ahmed Lakti
**Branche :** ahmed
**Workflow :** `.github/workflows/k8s-hardening.yml`

## 1. Objectif

Déployer JobBoard sur Kubernetes avec des droits minimaux, un contexte de sécurité restrictif, des secrets hors des manifestes, un réseau fermé par défaut puis ouvert de façon ciblée, et un contrôle d'admission qui rejette les charges non durcies. Chaque point est vérifié automatiquement dans GitHub Actions, sur un cluster kind jetable.

## 2. Exigences du cahier et réponse

| Exigence 4.5 | Réalisation | Preuve (étape du workflow) |
|---|---|---|
| Déploiement sur un orchestrateur | Cluster kind avec Calico, image `jobboard:local` construite depuis le Dockerfile (cible `reference`) | « Create kind cluster », « Deploy namespace, application and service », « Wait for the application » |
| Moindre privilège | `k8s/rbac.yaml` : le compte des pods n'a aucun droit et son jeton n'est pas monté ; le compte de déploiement ne gère que le Deployment du namespace | « RBAC - least privilege » (`scripts/k8s-rbac-test.sh`) |
| Contexte de sécurité restrictif | Non-root UID 10001, système de fichiers racine en lecture seule, capabilities toutes retirées, élévation interdite, seccomp RuntimeDefault, limites cpu et mémoire (`k8s/app.yaml`) | « Runtime hardening and secrets checks » : contrôle effectif dans le pod en marche (`/proc/1/status`) |
| Secrets non exposés en clair | Secret créé à l'exécution depuis un fichier temporaire à droits restreints ; le Deployment utilise `secretKeyRef` | `scripts/k8s-create-secret.sh` puis contrôles : aucune valeur dans le Deployment, le dépôt, les journaux ni `kubectl describe` |
| Refus par défaut PUIS autorisations ciblées | `k8s/network/01-default-deny.yaml` (entrée et sortie) puis `02-allow-ingress-controller.yaml` (contrôleur ingress seul, TCP 8000) | « Network segmentation » (`scripts/k8s-network-test.sh`) |
| Durcissement obligatoire par admission | Pod Security Admission `restricted` (labels du namespace) et `k8s/admission-policy.yaml` (ValidatingAdmissionPolicy) | « Admission control » (`scripts/admission-test.sh`) |
| Une charge non durcie est refusée | 4 charges non conformes rejetées, 1 charge durcie acceptée (témoin positif) | `evidence/k8s/admission-test.txt` |
| L'application reste joignable après segmentation | Le faux contrôleur ingress atteint `/health` après autorisation, y compris 45 s plus tard ; le Deployment reste prêt, sans redémarrage | `evidence/k8s/network-test.txt` |

## 3. Contrôle d'admission : deux couches

**Pod Security Admission, niveau `restricted`** (natif, labels du namespace `jobboard`). Il refuse notamment les pods root, privilégiés ou sur le réseau de l'hôte.

**ValidatingAdmissionPolicy `jobboard-hardening`** (native depuis Kubernetes 1.30, aucun composant à installer). Elle ajoute trois règles que PSA n'impose pas :

- `readOnlyRootFilesystem: true` obligatoire ;
- limites `cpu` et `memory` obligatoires ;
- image avec tag explicite (pas `latest`) ou digest.

Charges de test (`tests/k8s/`, hors du dossier `k8s/` pour ne pas être scannées par le contrôle IaC) :

| Fichier | Défaut | Refus attendu par |
|---|---|---|
| `bad-root.yaml` | aucun contexte de sécurité | Pod Security Admission |
| `bad-privileged.yaml` | privilégié, réseau de l'hôte | Pod Security Admission |
| `bad-no-limits.yaml` | conforme PSA, sans limites ni lecture seule | ValidatingAdmissionPolicy |
| `bad-latest-tag.yaml` | conforme partout sauf `:latest` | ValidatingAdmissionPolicy |
| `good.yaml` | aucun | accepté (témoin positif) |

## 4. Segmentation réseau

Séquence exécutée par `scripts/k8s-network-test.sh` :

1. **Référence** : sans politique, un client externe atteint l'application. Cette étape prouve que la méthode de test détecte bien un accès.
2. **Refus par défaut** : après `01-default-deny.yaml`, le client externe et le contrôleur ingress sont tous deux bloqués.
3. **Autorisation ciblée** : après `02-allow-ingress-controller.yaml`, seul le contrôleur ingress passe. Le client externe et un pod du bon namespace mais sans le label `controller` restent bloqués.
4. **Application intacte** : après 45 s, l'accès fonctionne toujours, le Deployment est prêt (1/1) et aucun redémarrage n'a eu lieu. Les sondes readiness et liveness du kubelet ne sont donc pas cassées par le refus par défaut.
5. **Sortie fermée** : l'application ne peut pas ouvrir de connexion vers kube-dns. Elle n'en a pas besoin (SQLite local).

Un pod dont l'image ne se télécharge pas est classé `ERROR`, jamais `BLOCKED` : un échec d'infrastructure ne peut pas passer pour un blocage réseau.

## 5. Moindre privilège (RBAC)

| Compte | Peut | Ne peut pas |
|---|---|---|
| `jobboard` (pods de l'application) | rien sur l'API | lire des Secrets, lister ou créer des pods, modifier le Deployment |
| `jobboard-deployer` | modifier le Deployment, lire pods, journaux, services, PVC, NetworkPolicy | lire ou créer des Secrets, ouvrir un shell (`pods/exec`), modifier les NetworkPolicy ou le RBAC, agir hors du namespace |

Le compte de déploiement peut créer un Deployment, mais ses pods restent soumis à PSA et à la ValidatingAdmissionPolicy : il ne peut pas contourner le durcissement.

## 6. Résultats de l'exécution

À compléter après le premier run vert du workflow, à partir de l'artefact `k8s-hardening-evidence` (fichiers `runtime-checks.txt`, `admission-test.txt`, `rbac-test.txt`, `network-test.txt`) :

| Indicateur | Résultat |
|---|---|
| Run GitHub Actions | `<lien du run>` |
| Scan IaC Trivy (HIGH et CRITICAL) | `<résultat>` |
| Contrôles d'exécution | `<n> PASS` |
| Admission : charges refusées / acceptée | `<4 refusées, 1 acceptée>` |
| RBAC | `<n> PASS` |
| Segmentation réseau | `<n> PASS` |

## 7. Limites

- **Le « contrôleur ingress » du test est simulé par son identité** (namespace `ingress-nginx` et label `app.kubernetes.io/component=controller`). On prouve la règle réseau, pas l'installation d'un vrai ingress-nginx. `k8s/ingress.yaml` reste prévu pour un cluster qui en dispose.
- **Les Secrets Kubernetes ne sont pas chiffrés au repos** sur kind. Sur un cluster partagé, activer le chiffrement au repos ou utiliser un coffre (voir `SECRETS.md`).
- **La ValidatingAdmissionPolicy contrôle `containers`**, pas `initContainers` ni les conteneurs éphémères. L'application n'en utilise pas.
- **Les images ne sont pas figées par digest** : le tag `local` est utilisé pour l'image de l'application, et les versions d'actions et d'outils sont lisibles mais non épinglées par SHA (voir `GATE_POLICY.md`).
- **Egress totalement fermé** : correct pour SQLite. Un passage à MySQL ou PostgreSQL exigerait une NetworkPolicy de sortie ciblée vers la base.
- **Une seule réplique** (SQLite et PVC en ReadWriteOnce).
- Un cluster kind jetable n'est pas un environnement de production.
