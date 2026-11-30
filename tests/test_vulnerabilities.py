"""Non-régression globale : les 8 failles initiales (F1 à F8) sont neutralisées.

Le rejeu des mêmes attaques sur le commit initial (avant correction) est fait par
`python scripts/before_after.py`. Ici, le même scénario HTTP est rejoué sur le code
courant avec `vulnerable=False` : chaque assertion échoue si une faille réapparaît.
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import create_app
from scripts.compare_lab_live import replay


def test_eight_initial_vulnerabilities_are_fixed(capsys):
    with tempfile.TemporaryDirectory() as tmp:
        replay(create_app, Path(tmp), vulnerable=False)
    out = capsys.readouterr().out
    for fid in ("F1", "F2", "F3", "F4", "F5", "F6", "F7", "F8"):
        assert f"APRÈS {fid}" in out
