"""Fait échouer le build si une exception de sécurité est expirée ou non documentée.

Contrôle `.gitleaksignore` : chaque empreinte doit être précédée d'un commentaire
    # exception: <id> | review-until: AAAA-MM-JJ | owner: <responsable>
dont la date n'est pas dépassée et au plus 90 jours après aujourd'hui.
Politique : security/GATE_POLICY.md §4.
"""
import re
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAX_DAYS = 90
HEADER = re.compile(r"^#\s*exception:\s*(?P<id>[\w-]+)\s*\|\s*review-until:\s*(?P<until>\d{4}-\d{2}-\d{2})\s*\|\s*owner:\s*(?P<owner>.+)$")


def check(path: Path, today: date) -> list[str]:
    errors, pending = [], None
    if not path.exists():
        return errors
    for number, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = raw.strip()
        if not line:
            continue
        match = HEADER.match(line)
        if match:
            pending = (match["id"], date.fromisoformat(match["until"]))
            continue
        if line.startswith("#"):
            continue
        if pending is None:
            errors.append(f"{path.name}:{number}: empreinte sans commentaire « exception: … » (id, échéance, responsable).")
            continue
        ident, until = pending
        if until < today:
            errors.append(f"{path.name}:{number}: exception {ident} expirée le {until} - revalider ou supprimer.")
        elif until > today + timedelta(days=MAX_DAYS):
            errors.append(f"{path.name}:{number}: exception {ident} dépasse {MAX_DAYS} jours ({until}).")
        pending = None
    return errors


def main() -> int:
    errors = check(ROOT / ".gitleaksignore", date.today())
    for error in errors:
        print(f"ERREUR {error}")
    print("OK: registre d'exceptions valide." if not errors else f"{len(errors)} exception(s) invalide(s).")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
