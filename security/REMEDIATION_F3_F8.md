# Correction F3 et F8

## F3 - IDOR sur GET /cv/<id>  (CWE-639, OWASP A01)
- Fichier : app/__init__.py, fonction cv_download()
- Cause : la route verifiait seulement la connexion (@require()), jamais le droit sur le CV demande.
- Correction : acces autorise uniquement si
  1. l'utilisateur est le proprietaire du CV (cvs.owner), ou
  2. l'utilisateur est un recruteur proprietaire d'une offre a laquelle ce CV a ete soumis (table applications + jobs).
  Sinon : evenement access_denied + HTTP 403.
- Tests : tests/test_f3_f8.py

## F8 - Exposition de la cle de session  (CWE-200, OWASP A01)
- Fichier : app/__init__.py
- Cause : route GET /lab/session-key renvoyant SECRET_KEY, enregistree meme hors LAB_MODE.
- Correction : route supprimee. La cle ne doit jamais etre renvoyee par l'application.
- Si la cle a ete exposee dans un environnement reel : la regenerer (python -c "import secrets; print(secrets.token_hex(32))").
- Tests : tests/test_f3_f8.py
