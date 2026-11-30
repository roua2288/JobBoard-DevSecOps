# Gestion des secrets et rotation

`SECRET_KEY` est obligatoire et fourni à l’exécution. `init-db` crée `admin@gmail.com` quand `ADMIN_PASSWORD` est fourni, puis enregistre le hachage. La commande `seed` initialise les comptes de démonstration avec `DEMO_PASSWORD`. Elle utilise `ADMIN_PASSWORD` pour le compte administrateur si la variable est présente.

Le lanceur de développement génère une clé locale aléatoire dans instance/session.key (ignoré par Git). Ne pas partager ce répertoire.

## Exercice de fuite
Utiliser un dépôt jetable et une clé de test reconnue par l’outil choisi. Conserver uniquement une capture caviardée.
1. Introduire volontairement le secret de test et démontrer le blocage du job Gitleaks.
2. Révoquer/remplacer d’abord le secret dans son système d’utilisation. Pour SECRET_KEY, remplacement puis redémarrage invalident les anciennes sessions.
3. Purger ensuite l’historique du dépôt jetable avec git-filter-repo et coordonner les clones.
4. Relancer Gitleaks avec historique complet et caviardage.
Ne pas inventer des résultats : joindre les sorties réelles à la soutenance.

## Kubernetes
Créer le Secret avec kubectl à partir d’un fichier temporaire à droits restreints, jamais un manifeste contenant la valeur.
Les Secrets Kubernetes sont encodés, pas chiffrés par le seul format Secret. Pour un cluster partagé, activer le chiffrement au repos, restreindre le RBAC d’administration et utiliser un coffre si disponible.
## Validation pratique de la section 4.4 — Gestion des secrets

Date de validation : 30/11/2026  
Branche : `linda/secrets-management`

### 1. Protection des secrets

Les fichiers `.gitignore` et `.dockerignore` excluent les fichiers sensibles, notamment `.env`, les clés privées et les bases de données locales.

La commande `git check-ignore` confirme que les fichiers sensibles testés sont ignorés par Git.

### 2. Analyse initiale de l'historique Git

L'analyse du dépôt JobBoard avec Gitleaks v8.21.2 donne les résultats suivants :

- 27 commits analysés.
- Aucune fuite détectée selon les règles et exceptions appliquées.
- Code de retour : 0.

### 3. Injection des secrets à l'exécution

Une clé secrète de 256 bits est générée aléatoirement et enregistrée dans un fichier `.env` local.

Docker Compose transmet cette clé à l'application au démarrage.

Les tests confirment :

- Présence de `SECRET_KEY` dans le conteneur : True.
- Longueur de la clé : 64 caractères hexadécimaux.
- Présence de `SECRET_KEY` dans l'environnement de l'image seule : False.

La valeur du secret n'est jamais affichée.

### 4. Simulation d'une fuite

Une copie isolée du projet JobBoard est créée, sans connexion au dépôt GitHub distant. Elle est déployée sur le port 8003.

La clé de session Flask de test est volontairement enregistrée dans le fichier `config-leak.txt`, puis ajoutée à l'historique Git.

Résultats Gitleaks :

- 28 commits analysés.
- Une fuite détectée.
- Code de retour : 1.

### 5. Révocation et rotation

La clé exposée est remplacée par une nouvelle clé aléatoire avant toute opération de purge.

La comparaison des empreintes confirme que les clés sont différentes.

Après la recréation du conteneur, l'ancienne session utilisateur devient invalide et l'utilisateur est redirigé vers la page de connexion.

### 6. Purge de l'historique Git

Git-filter-repo v2.47.0 est utilisé pour supprimer le fichier `config-leak.txt` de l'historique de la copie isolée.

La commande `git log --all -- config-leak.txt` ne retourne aucun résultat.

Le dépôt collectif n'est pas réécrit.

### 7. Traitement du faux positif GL-001

La réécriture de l'historique entraîne une modification de l'identifiant d'un commit associé à un faux positif historique.

La correspondance entre les anciens et nouveaux commits est vérifiée dans le fichier `commit-map`. Les empreintes Git du fichier concerné sont identiques.

L'empreinte GL-001 est actualisée uniquement dans la copie de laboratoire. Aucune règle générale de détection n'est désactivée.

### 8. Validation finale

Après la révocation, la purge et l'actualisation de l'exception historique :

- 27 commits analysés.
- Aucune fuite détectée.
- Code de retour : 0.

La procédure « révoquer d'abord, purger ensuite » est ainsi démontrée sur une même clé de session Flask de test.

### 9. Limites

Gitleaks ne garantit pas la détection de tous les secrets possibles. Les exceptions doivent faire l'objet d'une revue indépendante.

La vérification de la variable d'environnement dans l'image Docker ne constitue pas un scan exhaustif de son contenu.

La démonstration est réalisée exclusivement en environnement local avec des données fictives.
