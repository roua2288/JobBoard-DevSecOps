#!/usr/bin/env bash
# Crée EN LOCAL une branche jetable `proof/<scenario>` qui doit faire échouer le pipeline.
# Rien n'est poussé par ce script : c'est à vous de faire `git push -u origin proof/<scenario>`,
# de capturer le run rouge dans l'onglet Actions, puis de supprimer la branche
# (git push origin --delete proof/<scenario>). `main` et `integration` restent propres.
#
# Usage :  bash scripts/make_proof_branch.sh secret     # secret poussé  -> job Gitleaks rouge
#          bash scripts/make_proof_branch.sh critical   # CVE critique   -> jobs Trivy rouges
set -euo pipefail
scenario="${1:-}"
case "$scenario" in
  secret)
    git switch -c proof/secret
    token="ghp_$(python3 -c 'import secrets;print(secrets.token_hex(18))')"   # jeton fictif aléatoire
    printf 'GITHUB_TOKEN=%s\n' "$token" > deploy.env
    git add -f deploy.env
    git commit -m "proof: fake token to demonstrate the Gitleaks gate"
    ;;
  critical)
    git switch -c proof/critical
    printf 'PyYAML==5.3.1\n' >> requirements.txt   # CVE-2020-14343 (critique)
    git add requirements.txt
    git commit -m "proof: vulnerable dependency to demonstrate the Trivy gate"
    ;;
  *)
    echo "Usage: $0 secret|critical" >&2; exit 2 ;;
esac
echo "Branche locale créée. Poussez-la vous-même : git push -u origin $(git branch --show-current)"
