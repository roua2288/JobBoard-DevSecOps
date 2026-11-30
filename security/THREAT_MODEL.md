# Modèle de menace STRIDE · JobBoard (4.2)

Méthode : **STRIDE** appliqué à chaque élément et chaque flux du schéma ci-dessous, puis cartographie vers l'**OWASP Top 10:2025** et les CWE. Les huit failles F1 à F8 (voir [VULNERABILITIES.md](VULNERABILITIES.md)) sont les menaces réalisées ; les autres lignes sont des menaces analysées et leur parade.

## 1. Périmètre, actifs, acteurs

- **Actifs** : identités et mots de passe hachés, cookies de session et `SECRET_KEY`, **CV (données personnelles)**, offres en attente de validation, candidatures, journaux d'événements.
- **Acteurs** : visiteur anonyme, candidat, recruteur, administrateur, attaquant externe (cas le plus défavorable : visiteur malveillant ou compte légitime hostile).

## 2. Schéma de flux et frontières de confiance

```
 [Navigateur]  ──(1) HTTPS/HTTP──▶  [Flask / Gunicorn]  ──(2)──▶  [SQLite / MySQL]
  (non fiable)                       (zone applicative)    ──(3)──▶  [Dossier privé des CV]
                                              ▲
 [Pipeline CI]──(4) build/scan──▶ [Image conteneur] ──(5)──▶ [Kubernetes : Secret, NetworkPolicy]
```

| Frontière | Entre | Risque principal |
|---|---|---|
| TB1 | Navigateur → Flask (1) | Toute entrée est hostile : injection, XSS, CSRF, rôle falsifié |
| TB2 | Rôles à l'intérieur de Flask | Un compte accède aux ressources d'un autre (IDOR, élévation) |
| TB3 | Flask → base et stockage CV (2, 3) | Requêtes construites par concaténation, fichier arbitraire stocké |
| TB4 | Dépôt / CI → image → cluster (4, 5) | Secret poussé, dépendance vulnérable, configuration dangereuse |

## 3. STRIDE : menaces, failles réalisées, parades

| STRIDE | Menace concrète | Faille (frontière) | OWASP 2025 · CWE | Parade mise en œuvre |
|---|---|---|---|---|
| **S** Usurpation | Un visiteur lit la clé de session via une route de démonstration et signe un cookie administrateur | **F8** (TB1) | A02 · CWE-200 | Route supprimée ; clé jamais renvoyée ; règle SAST `jobboard-f8-secret-key-exposed` ; test cookie forgé refusé |
| **S** Usurpation | Essais de mots de passe illimités (force brute, spraying) | **F6** (TB1) | A07 · CWE-307 | Limitation 5 échecs/(IP, e-mail) et 20/IP, HTTP 429, événement `login_blocked` |
| **T** Altération | Un site tiers fait modifier le profil d'une victime connectée | **F5** (TB1) | A01 · CWE-352 | Jeton CSRF exigé sur tout POST/PUT/PATCH/DELETE, SameSite=Lax ; règle SAST `jobboard-f5-…` |
| **T** Altération | Entrée utilisateur concaténée dans une requête SQL | **F1** (TB3) | A05 · CWE-89 | Requêtes paramétrées ; règles SAST `jobboard-f1-…` et `jobboard-sql-string-formatting` |
| **T** Altération | Fichier arbitraire déposé comme « CV » | **F7** (TB3) | A06 · CWE-434 | Extension + signature `%PDF-` ; taille limitée (2 Mo) ; stockage privé |
| **R** Répudiation | Un acteur conteste une action (modération, changement de statut) | — (analysée) | A09 · CWE-778 | Journal d'événements structuré (acteur, action, corrélation) ; détecteur `scripts/detect.py` |
| **I** Divulgation | Un utilisateur lit le CV d'un autre en devinant l'identifiant | **F3** (TB2) | A01 · CWE-639 | Contrôle de propriété / relation de candidature, 403 + événement `access_denied` |
| **I** Divulgation | Script injecté lisant la page d'un autre utilisateur | **F2** (TB1) | A05 · CWE-79 | Échappement Jinja2, CSP rétablie ; règle SAST `jobboard-f2-…` |
| **D** Déni de service | Téléversements ou connexions répétés saturant stockage ou CPU | — (analysée) | A06 · CWE-770 | Taille limitée (2 Mo), limitation des connexions (F6) ; quotas de stockage et limitation de débit : amélioration restante |
| **E** Élévation | Un visiteur envoie `role=admin` à l'inscription | **F4** (TB2) | A01 · CWE-269 | Rôles autorisés limités à candidat/recruteur ; test inscription admin refusée |
| **E** Élévation | Conteneur root ou privilégié permettant l'évasion | — (chaîne de livraison, TB4) | A02 · CWE-250 | UID 10001, `runAsNonRoot`, `readOnlyRootFilesystem`, `allowPrivilegeEscalation: false`, Trivy config bloquant |
| Chaîne d'approvisionnement | Dépendance ou image avec CVE HIGH/CRITICAL ; secret poussé dans Git | — (TB4) | A03 · CWE-1395 / A04 · CWE-798 | Trivy SCA et image, Gitleaks historique complet : bloquants ([GATE_POLICY.md](GATE_POLICY.md)) |

## 4. Cartographie OWASP Top 10:2025 des failles initiales

| OWASP 2025 | Failles | Remarque |
|---|---|---|
| A01 Broken Access Control | F3 (IDOR), F4 (élévation de privilèges), F5 (CSRF) | Trois failles distinctes : catégorie la plus touchée |
| A02 Security Misconfiguration | F8 (secret exposé par une route de démonstration) | Route de debug livrée active |
| A05 Injection | F1 (SQL), F2 (XSS) | Deux mécanismes : requête et rendu HTML |
| A06 Insecure Design | F7 (validation de contenu absente) | Contrôle non prévu à la conception |
| A07 Authentication Failures | F6 (tentatives non limitées) | |
| A03 Software Supply Chain Failures | surface analysée (13 paquets) | Aucune CVE affirmée ici : le contrôle SCA du pipeline décide |

## 5. Risque résiduel

- Limitation de débit F6 en mémoire (non partagée entre réplicas) : à remplacer par un limiteur partagé en production.
- Quotas de stockage et limitation de débit globale non implémentés (menace D).
- Une signature PDF valide ne prouve pas que le contenu est inoffensif (antivirus / sandbox non fournis).
