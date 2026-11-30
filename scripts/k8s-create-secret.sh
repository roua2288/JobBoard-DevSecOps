#!/usr/bin/env bash
# Crée le Secret d'exécution SANS que la valeur apparaisse dans un manifeste, un argument de commande ou les journaux.
# Procédure décrite dans security/SECRETS.md : fichier temporaire à droits restreints, supprimé aussitôt.
set -euo pipefail
NS=${NS:-jobboard}
umask 077
tmp="$(mktemp)"
trap 'rm -f "$tmp"' EXIT
secret="$(openssl rand -hex 32)"
echo "::add-mask::$secret"
printf 'SECRET_KEY=%s\n' "$secret" > "$tmp"
kubectl -n "$NS" create secret generic jobboard-runtime --from-env-file="$tmp"
echo "Secret jobboard-runtime créé dans $NS (valeur non affichée)."
