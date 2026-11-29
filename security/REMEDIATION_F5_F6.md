# Contribution individuelle - F5 et F6

**Auteur :** <Ton nom>
**Projet :** JobBoard - DevSecOps
**Branche :** ahmed

## 1. Objectif

Identifier, analyser et corriger deux vulnerabilites
de JobBoard, puis automatiser leur validation dans
un pipeline CI/CD securise (meme methode que F1 et F2).

## 2. F5 - CSRF sur le profil

- Fichier : app/__init__.py
- Fonction : before()
- Route : POST /profile
- OWASP : A01:2025 - Broken Access Control
- CWE : CWE-352
- STRIDE : Tampering / Spoofing

### Cause

Le controle du jeton CSRF exclut explicitement la route
profile (`request.endpoint != 'profile'`). Une requete
POST sans jeton est donc acceptee.

### Impact

Un site tiers peut faire modifier le nom et l'email du
profil d'une victime connectee (prise de controle de compte
possible via changement d'email).

### Correction

Suppression de l'exception : le jeton CSRF est exige sur
toutes les methodes POST, PUT, PATCH et DELETE, sans
route exemptee. Le formulaire profile.html envoie deja
le champ `csrf`.

### Validation

- Semgrep : regle jobboard-f5-csrf-route-exemption.
- Pytest : 3 tests F5 (sans jeton, faux jeton, jeton valide).
- Controle HTTP authentifie : POST sans jeton = 400,
  profil inchange, POST avec jeton = 302.
- Commit : <hash>.

## 3. F6 - Tentatives de connexion non limitees

- Fichier : app/__init__.py
- Fonction : login()
- Route : POST /login
- OWASP : A07:2025 - Authentication Failures
- CWE : CWE-307
- STRIDE : Spoofing

### Cause

Le compteur `attempts` etait alimente mais jamais compare
a un seuil : aucune requete n'etait bloquee.

### Impact

Essais illimites de mots de passe (force brute,
credential stuffing, password spraying).

### Correction

- Seuil de 5 echecs par couple (IP, email) sur 300 s.
- Seuil de 20 echecs par IP, tous comptes confondus
  (anti password spraying).
- Verification du blocage AVANT le controle du mot de
  passe : le bon mot de passe est refuse pendant le blocage.
- Seuls les echecs sont comptes ; un succes remet a zero
  le compteur du couple (IP, email), pas celui de l'IP.
- Reponse HTTP 429 avec en-tete Retry-After.
- Evenement `login_blocked` journalise (visible dans /metrics).

### Validation

- Pytest : 6 tests F6 (blocage au 6e essai, seuil non
  atteint, remise a zero, isolation par compte, spraying
  par IP, journalisation).
- Controle HTTP authentifie : 5 x 401 puis 429 avec le
  bon mot de passe, aucune session creee.
- Commit : <hash>.

## 4. Pipeline DevSecOps

Fichier : .github/workflows/security-f5-f6.yml
Jobs : SAST (Semgrep) -> Tests Pytest -> DAST (controles
HTTP authentifies + OWASP ZAP baseline).

## 5. Resultats avant et apres correction

| Indicateur | Avant | Apres |
|------------|-------|-------|
| F5 : POST /profile sans jeton | 302, profil modifie | 400, profil inchange |
| F6 : 6e essai avec le bon mot de passe | 302 | 429 |
| Tests Pytest F5/F6 reussis | 3/9 | 9/9 |
| Tests Pytest F5/F6 echoues | 6 | 0 |

## 6. Limites

- Le limiteur F6 est en memoire du processus : il est remis a
  zero au redemarrage et non partage entre replicas. En
  production, utiliser un limiteur partage (ingress, Redis).
- Derriere un proxy, `request.remote_addr` doit refleter l'IP
  cliente (ProxyFix configure), sinon tous les clients
  partagent la meme IP.
- Le blocage par IP peut penaliser des utilisateurs legitimes
  derriere un meme NAT (seuil de 20 echecs).
- F6 est une faille de logique : Semgrep ne peut pas la
  detecter de facon fiable, la protection repose sur les tests.
- Les autres vulnerabilites (F3, F4, F7, F8) sont hors perimetre.
