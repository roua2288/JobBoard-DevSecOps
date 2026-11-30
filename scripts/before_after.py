"""Démonstration 4.2 : rejoue les 8 attaques AVANT puis APRÈS correction.

AVANT : worktree Git du commit initial (application volontairement vulnérable).
APRÈS : arborescence courante (application corrigée).

Usage (depuis la racine du dépôt, historique Git complet) :
    python scripts/before_after.py            # affiche AVANT puis APRÈS
    python scripts/before_after.py --after    # APRÈS seulement (utilisé par la CI)

Code de sortie 0 uniquement si les 8 failles sont exploitables AVANT et
neutralisées APRÈS (ou, avec --after, neutralisées).
"""
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASELINE_COMMIT = "4374948"  # feat: initial JobBoard application before security remediation

RUNNER = (
    "import sys, tempfile\n"
    "from pathlib import Path\n"
    "sys.path.insert(0, '.')\n"
    "from app import create_app\n"
    "from scripts.compare_lab_live import replay\n"
    "with tempfile.TemporaryDirectory() as t:\n"
    "    replay(create_app, Path(t), vulnerable=%s)\n"
)


def run(cwd: Path, vulnerable: bool) -> list[str]:
    result = subprocess.run(
        [sys.executable, "-c", RUNNER % vulnerable],
        cwd=cwd, capture_output=True, text=True, timeout=180,
    )
    if result.returncode:
        sys.stderr.write(result.stdout[-2000:] + result.stderr[-2000:])
        raise SystemExit(f"Rejeu {'AVANT' if vulnerable else 'APRÈS'} en échec : "
                         "au moins une attente F1-F8 n'est pas vérifiée.")
    return [line for line in result.stdout.splitlines() if line.startswith(("AVANT", "APRÈS"))]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--after", action="store_true", help="Rejouer uniquement sur le code corrigé.")
    args = parser.parse_args()

    if not args.after:
        with tempfile.TemporaryDirectory(prefix="jobboard-baseline-") as tmp:
            worktree = Path(tmp) / "baseline"
            subprocess.run(["git", "worktree", "add", "--detach", str(worktree), BASELINE_COMMIT],
                           cwd=ROOT, check=True, capture_output=True)
            try:
                print("\n".join(run(worktree, vulnerable=True)))
            finally:
                subprocess.run(["git", "worktree", "remove", "--force", str(worktree)],
                               cwd=ROOT, capture_output=True)
    print("\n".join(run(ROOT, vulnerable=False)))
    print("OK: 8 failles exploitées avant correction, neutralisées après." if not args.after
          else "OK: 8 failles neutralisées sur le code courant.")


if __name__ == "__main__":
    main()
