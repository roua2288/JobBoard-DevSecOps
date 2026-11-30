# JobBoard · Rapport 4.1 et 4.2 : constats avant correction, puis corrections vérifiées

Méthode adaptée du **Lab 7 – Analyse d’une application vulnérable**, TEK-UP University. La cible est JobBoard sur localhost avec des données fictives. Les constats suivent la démarche du TP : emplacement, cause, impact, reproduction et preuve.

## 4.1 · Lancement de l’application

JobBoard utilise Flask, SQLite et trois rôles (candidat, recruteur et administrateur). Les CV, les candidatures et les données de compte représentent les actifs sensibles.

Le Dockerfile construit les dépendances en amont ; le code vulnérable est copié tel quel. L’image finale `jobboard:lab` repose sur `python:3.12-slim` et exécute le service sous l’UID et le GID 10001. Le mot de passe fictif et la clé de session sont générés au démarrage. La clé est exposée volontairement à l’exécution dans le scénario F8. Le dépôt Git, la base et les fichiers de démonstration ne sont pas copiés dans l’image.

Depuis le sous-dossier `jobboard`, dans PowerShell :

```powershell
docker build --target lab -t jobboard:lab .
docker run --rm -it -p 127.0.0.1:8001:8001 --name jobboard-lab jobboard:lab
```

Dans un deuxième terminal :

```powershell
docker ps --filter name=jobboard-lab
docker exec jobboard-lab id
curl.exe -i http://127.0.0.1:8001/health
```

Preuves à relever sur Docker Desktop : port publié sur 127.0.0.1, UID 10001, réponse HTTP 200, absence de secrets dans le résultat du scan. Pour lancer la vérification complète sous Windows avec Git Bash et Python accessibles :

```powershell
$env:MSYS_NO_PATHCONV = "1"
& "$env:ProgramFiles\Git\bin\bash.exe" scripts/verify_container.sh jobboard:lab 8001
```

Le contrôle Docker et Trivy est exécuté par la CI (jobs `container` et `iac`). Depuis les corrections, `jobboard:lab` embarque le code corrigé ; l'état vulnérable se reproduit avec `python scripts/before_after.py`. Les preuves HTTP ci-dessous proviennent d’une exécution locale sur des instances temporaires.

## 4.2 · Constats initiaux et preuves

| ID | Où et cause | Impact | Manipulation et preuve observée | Classement |
|---|---|---|---|---|
| F1 · Injection SQL | GET `/?q=…`. La recherche concatène le texte saisi dans la requête. | Lecture d’une offre privée. | Dans la recherche, saisir `' OR 1=1 -- ` avec l’espace final. HTTP 200 et affichage de `OFFRE_FICTIVE_NON_PUBLIEE`. | OWASP A05:2025 · CWE-89 |
| F2 · XSS réfléchie | GET `/?q=…`. La saisie est ajoutée au HTML brut et la CSP manque sur cette route. | Un lien piégé peut exécuter du JavaScript dans l’origine de JobBoard. | Rechercher `<script>alert("XSS JobBoard")</script>` dans le navigateur. Le test automatisé a observé une balise brute et l’absence de CSP. L’alerte est à observer dans le navigateur. | OWASP A05:2025 · CWE-79 |
| F3 · IDOR | GET `/cv/<id>`. Le serveur vérifie la connexion sans vérifier les droits sur le CV. | Lecture du CV d’un autre utilisateur. | Déposer un CV fictif en candidat puis ouvrir son lien avec le compte recruteur tiers. HTTP 200 et retour du PDF. | OWASP A01:2025 · CWE-639 |
| F4 · Contrôle d’accès défaillant (Broken Access Control) : élévation de privilèges | POST `/register`. Le serveur accepte la valeur `admin` envoyée dans le rôle. | Création d’un compte administrateur par un visiteur. | Remplacer la valeur du champ rôle par `admin` dans les outils développeur et soumettre le formulaire. Inscription HTTP 302, métriques HTTP 200 après connexion. | OWASP A01:2025 · CWE-269 |
| F5 · CSRF | POST `/profile`. La route omet le contrôle du jeton. | Modification du profil au nom d’une victime connectée. | Le test envoie une requête de profil avec le cookie, sans jeton et avec un en-tête `Origin` distinct. HTTP 302 et profil modifié. | OWASP A01:2025 · CWE-352 |
| F6 · Tentatives non limitées | POST `/login`. Le compteur d’essais ne bloque aucune requête. | Répétition des essais de mot de passe. | Envoyer cinq mauvais mots de passe puis le bon sur le même compte. Le sixième essai est accepté (HTTP 302). | OWASP A07:2025 · CWE-307 |
| F7 · Faux PDF | POST `/cv/upload`. La validation accepte le fichier sur la seule extension. | Stockage d’un contenu arbitraire dans l’espace des CV. | Créer un fichier texte nommé `faux.pdf` et l’envoyer depuis l’espace candidat. HTTP 302 et un fichier enregistré. | OWASP A06:2025 · CWE-434 |
| F8 · Exposition de la clé de session | GET `/lab/session-key`. Une route de démonstration divulgue la clé générée au démarrage. | Falsification d’une session administrateur. | Le test récupère la clé via la route et signe un cookie de démonstration pour le compte admin fictif. HTTP 200 sur la route puis sur `/metrics` sans connexion. | OWASP A02:2025 (Security Misconfiguration) · CWE-200 |

Dans JobBoard, la charge SQL générique s’applique à la recherche d’offres. Elle rend le filtre vrai pour tous les résultats et révèle ainsi le brouillon fictif. Dans le Lab 7, la charge s’applique à la connexion de Juice Shop, où le premier compte retourné peut être un compte différent de l’administrateur. Les deux résultats s’expliquent par la requête et la manière dont l’application utilise les lignes retournées.

Pour reproduire les preuves initiales sur des instances jetables, avec Python 3.12 et Git installés :

```powershell
py -3.12 -m pip install -r requirements.txt requests
py -3.12 scripts/before_after.py
```

Voir [la sortie HTTP réelle avant correction](../evidence/lab07-4.2.txt) et [le modèle STRIDE](THREAT_MODEL.md). Un build réussi ne détecte pas ces failles métier : elles sont couvertes par les tests de non-régression et les contrôles dynamiques.

## 4.2 · Correction et vérification (chaque faille : décrite → exploitée → corrigée)

Chaque faille a été **décrite** (tableau ci-dessus), **exploitée** (rejeu HTTP sur le commit initial `4374948`) puis **corrigée** (même rejeu sur le code corrigé, avec les attentes inversées).

| ID | Correctif | Commit | Tests de non-régression | Résultat du rejeu APRÈS |
|---|---|---|---|---|
| F1 | Requête SQL paramétrée | `d94331e` | `tests/test_f1_f2.py` | offre privée visible = False |
| F2 | Échappement Jinja2 + CSP rétablie | `9d5262b` | `tests/test_f1_f2.py` | script brut = False, CSP = True |
| F3 | Contrôle de propriété / relation candidature, 403 sinon | `7d6ca7d` | `tests/test_f3_f8.py` | HTTP 403 |
| F4 | Rôles d'inscription limités à candidat / recruteur | `d88274d` | `tests/test_f4_f7.py` | inscription HTTP 400, `/metrics` HTTP 302 |
| F5 | Jeton CSRF exigé sans exemption de route | `dbe8a3b` | `tests/test_f5_f6.py` | HTTP 400, profil inchangé |
| F6 | Limitation 5 échecs par (IP, e-mail) et 20 par IP, HTTP 429 | `f222edf` | `tests/test_f5_f6.py` | 6e essai HTTP 429 |
| F7 | Extension **et** signature `%PDF-` vérifiées | `80d646a` | `tests/test_f4_f7.py` | HTTP 400, 0 fichier enregistré |
| F8 | Route `/lab/session-key` supprimée | `7d6ca7d` | `tests/test_f3_f8.py` | HTTP 404, cookie forgé refusé |

Démonstration complète, avant puis après, en une commande (historique Git requis) :

```bash
python scripts/before_after.py
```

Sortie réelle : [evidence/F1-F8-before-after.txt](../evidence/F1-F8-before-after.txt). Tests : `python -m pytest -q` (28 tests). Détail par contributeur : `REMEDIATION_F1_F2.md`, `REMEDIATION_F3_F8.md`, `REMEDIATION_F4_F7.md`, `REMEDIATION_F5_F6.md`. Traçabilité exigence par exigence : [CONFORMITE_4_2_4_3.md](CONFORMITE_4_2_4_3.md).

Limite connue : l'exécution de l'alerte JavaScript de F2 se constate dans un navigateur ; le rejeu automatisé prouve la balise brute et l'absence de CSP (avant), l'échappement et la CSP (après).

## Surface de dépendances

Le manifeste Python verrouille **13 paquets**, dont **6 utilisés directement par le projet** : Flask, Werkzeug, PyMySQL, pypdf, ReportLab et Gunicorn (serveur de l’image de référence). Les 7 autres sont des dépendances transitives verrouillées. Le comptage repose sur le manifeste et les imports ou lanceurs du projet. Il illustre le risque de chaîne d’approvisionnement **OWASP A03:2025** sans conclure qu’un paquet précis est vulnérable.

Références : Lab 7, parties A à C. [OWASP Top 10:2025](https://top10.owasp.org/2025/), [complément pour CWE-434](https://top10.owasp.org/2025/A06_2025-Insecure_Design/).
