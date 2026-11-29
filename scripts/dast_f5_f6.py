import os
import requests
from html.parser import HTMLParser

BASE = "http://127.0.0.1:8002"
PASSWORD = os.environ["DAST_PASSWORD"]


class TokenParser(HTMLParser):
    token = None

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "input" and attrs.get("name") == "csrf":
            self.token = attrs.get("value")


def csrf_from(client, path):
    page = client.get(BASE + path, timeout=10)
    page.raise_for_status()
    parser = TokenParser()
    parser.feed(page.text)
    assert parser.token, "CSRF token missing on " + path
    return parser.token


def login(client, email, password):
    return client.post(
        BASE + "/login",
        data={"email": email, "password": password,
              "csrf": csrf_from(client, "/login")},
        allow_redirects=False,
        timeout=10
    )


# ---------- F5 : CSRF sur /profile ----------
with requests.Session() as client:
    assert login(client, "test@example.test", PASSWORD).status_code == 302
    print("PASS - Authenticated session")

    token = csrf_from(client, "/profile")

    response = client.post(
        BASE + "/profile",
        data={"name": "PIRATE", "email": "test@example.test"},
        headers={"Origin": "http://evil.example"},
        allow_redirects=False,
        timeout=10
    )
    assert response.status_code == 400, response.status_code
    print("PASS - F5 POST /profile without CSRF token rejected (400)")

    profile = client.get(BASE + "/profile", timeout=10)
    assert "PIRATE" not in profile.text
    print("PASS - F5 profile unchanged after forged request")

    response = client.post(
        BASE + "/profile",
        data={"name": "Test", "email": "test@example.test", "csrf": token},
        allow_redirects=False,
        timeout=10
    )
    assert response.status_code == 302, response.status_code
    print("PASS - F5 POST /profile with valid token accepted (302)")

# ---------- F6 : limitation des tentatives ----------
with requests.Session() as attacker:
    for attempt in range(1, 6):
        response = login(attacker, "victime@example.test", "mauvais-mot-de-passe")
        assert response.status_code == 401, (attempt, response.status_code)
    print("PASS - F6 five wrong passwords answered with 401")

    response = login(attacker, "victime@example.test", PASSWORD)
    assert response.status_code == 429, response.status_code
    assert int(response.headers.get("Retry-After", "0")) > 0
    print("PASS - F6 sixth attempt with the CORRECT password blocked (429)")

    dashboard = attacker.get(BASE + "/dashboard", allow_redirects=False, timeout=10)
    assert dashboard.status_code == 302
    print("PASS - F6 no session created while blocked")

print("All F5 and F6 authenticated HTTP security checks passed.")
