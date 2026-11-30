# Contribution individuelle - F4 et F7

**Auteur :** Linda
**Projet :** JobBoard - DevSecOps
**Branche :** linda/fix-f4-f7

## 1. F4 - Broken Access Control

- Fichier : app/__init__.py
- Route : POST /register
- OWASP : A01:2025 - Broken Access Control
- CWE : CWE-269
- STRIDE : Elevation of Privilege

### Cause

Absence de validation suffisante du role
lors de l'inscription.

### Impact

Attribution non autorisee de privileges administrateur.

### Correction

Restriction des roles autorises aux candidats
et aux recruteurs.

### Validation

- Inscription administrateur refusee.
- Role inconnu refuse.
- Roles legitimes acceptes.
- Pytest : 4/4 tests reussis.
- Commit : d88274d.

## 2. F7 - File Upload

- Fichier : app/__init__.py
- Route : POST /cv/upload
- OWASP : A06:2025 - Insecure Design
- CWE : CWE-434
- STRIDE : Tampering

### Cause

Validation insuffisante du contenu des fichiers.

### Impact

Stockage de fichiers non conformes dans
l'espace reserve aux CV.

### Correction

Verification de l'extension et de la signature PDF.

### Validation

- Faux PDF refuse.
- Extension invalide refusee.
- PDF valide accepte.
- Pytest : 3/3 tests reussis.
- Commit : 80d646a.

## 3. Resultats

- Total : 7/7 tests reussis.
- Tests : tests/test_f4_f7.py.
- Validation collective : commit 7f4794c.

## 4. Preuves

- Avant : evidence/lab07-4.2.txt
- Apres : evidence/F1-F8-after.txt

## 5. Limites

La verification de la signature PDF ne garantit
pas que tout document accepte est inoffensif.
