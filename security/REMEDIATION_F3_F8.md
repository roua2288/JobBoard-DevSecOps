# Correction F3 et F8

## F3 - IDOR sur GET /cv/<id>  (CWE-639, OWASP A01)
- Fichier : app/__init__.py, fonction cv_download()
- Cause : la route verifiait seulement la connexion (@require()), jamais le droit sur le CV demande.
- Correction : acces autorise uniquement si
  1. l'utilisateur est le proprietaire du CV (cvs.owner), ou
  2. l'utilisateur est un recruteur proprietaire d'une offre a laquelle ce CV a ete soumis (table applications + jobs).
  Sinon : evenement access_denied + HTTP 403.
- Tests : tests/test_f3_f8.py

## F8 - Exposition de la cle de session  (CWE-200, OWASP A02:2025 Security Misconfiguration)
- Fichier : app/__init__.py
- Cause : route GET /lab/session-key renvoyant SECRET_KEY, enregistree meme hors LAB_MODE.
- Correction : route supprimee. La cle ne doit jamais etre renvoyee par l'application.
- Si la cle a ete exposee dans un environnement reel : la regenerer (python -c "import secrets; print(secrets.token_hex(32))").
- Tests : tests/test_f3_f8.py

## Validation apres correction

- F3 : 4 tests Pytest reussis.
- F8 : 2 tests Pytest reussis.
- Total : 6/6 tests reussis.
- Commit de correction F3/F8 : 7d6ca7d.
- Commit SAST et DAST : 955cc1e.
- Pipeline global : .github/workflows/security.yml.

## Preuves

- Avant : evidence/lab07-4.2.txt
- Apres : evidence/F1-F8-after.txt et evidence/F1-F8-before-after.txt

## Limites

Les tests confirment les protections pour les
scenarios verifies, sans garantir une securite absolue.

