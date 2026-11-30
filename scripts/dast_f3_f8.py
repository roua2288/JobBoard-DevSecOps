"""Contrôles HTTP authentifiés pour F3 (IDOR sur les CV) et F8 (clé de session exposée).
Cible : l'environnement de test jetable démarré par scripts.start_dast_f1_f2 (localhost:8002)."""
import io
import os
import re
import secrets

import requests
from flask import Flask
from pypdf import PdfWriter

BASE = "http://127.0.0.1:8002"
PASSWORD = os.environ["DAST_PASSWORD"]


def csrf_token(client):
    html = client.get(BASE + "/login", timeout=10).text
    return re.search(r'name="csrf" value="([^"]+)"', html).group(1)


def register_and_login(name, email, role):
    client = requests.Session()
    client.trust_env = False
    r = client.post(BASE + "/register", data={
        "name": name, "email": email, "password": PASSWORD, "confirm": PASSWORD,
        "role": role, "csrf": csrf_token(client)}, allow_redirects=False, timeout=10)
    assert r.status_code == 302, f"inscription {email}: HTTP {r.status_code}"
    r = client.post(BASE + "/login", data={
        "email": email, "password": PASSWORD, "csrf": csrf_token(client)},
        allow_redirects=False, timeout=10)
    assert r.status_code == 302, f"connexion {email}: HTTP {r.status_code}"
    return client


suffix = secrets.token_hex(4)
owner = register_and_login("Candidat DAST", f"cand-{suffix}@example.test", "candidate")
stranger_candidate = register_and_login("Autre candidat", f"cand2-{suffix}@example.test", "candidate")
stranger_recruiter = register_and_login("Autre recruteur", f"rec-{suffix}@example.test", "recruiter")

# --- F3 : IDOR sur GET /cv/<id> ---
buf = io.BytesIO()
pdf = PdfWriter(); pdf.add_blank_page(width=200, height=200); pdf.write(buf)
r = owner.post(BASE + "/cv/upload", data={"csrf": csrf_token(owner)},
               files={"cv": ("cv.pdf", buf.getvalue(), "application/pdf")},
               allow_redirects=False, timeout=10)
assert r.status_code == 302, f"upload CV: HTTP {r.status_code}"
cv_id = int(re.findall(r'href="/cv/(\d+)"', owner.get(BASE + "/dashboard", timeout=10).text)[-1])

own = owner.get(f"{BASE}/cv/{cv_id}", timeout=10)
assert own.status_code == 200 and own.content.startswith(b"%PDF-"), "le propriétaire doit pouvoir lire son CV"
for label, client in (("autre candidat", stranger_candidate), ("autre recruteur", stranger_recruiter)):
    resp = client.get(f"{BASE}/cv/{cv_id}", timeout=10)
    assert resp.status_code == 403, f"F3 : {label} obtient HTTP {resp.status_code} (403 attendu)"
    assert not resp.content.startswith(b"%PDF-"), f"F3 : le PDF a fuité vers {label}"
print("PASS F3 : CV lisible par son propriétaire, HTTP 403 pour un autre candidat et un autre recruteur")

# --- F8 : clé de session exposée ---
anon = requests.Session(); anon.trust_env = False
leak = anon.get(BASE + "/lab/session-key", timeout=10)
assert leak.status_code == 404, f"F8 : /lab/session-key répond HTTP {leak.status_code} (404 attendu)"
assert "signing_key" not in leak.text, "F8 : une clé est présente dans la réponse"

fake = Flask("forger"); fake.secret_key = secrets.token_hex(32)
cookie = fake.session_interface.get_signing_serializer(fake).dumps({"uid": 1})
forged = requests.Session(); forged.trust_env = False
forged.cookies.set("session", cookie)
metrics = forged.get(BASE + "/metrics", allow_redirects=False, timeout=10)
assert metrics.status_code in (302, 401, 403), f"F8 : cookie forgé accepté, HTTP {metrics.status_code}"
print("PASS F8 : /lab/session-key renvoie 404 et un cookie signé avec une autre clé est rejeté")
