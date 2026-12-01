#!/usr/bin/env bash
# 4.5 : contexte de sécurité restrictif effectif DANS le pod en marche, et secrets non exposés en clair.
set -euo pipefail
NS=jobboard
x() { kubectl -n "$NS" exec deploy/jobboard -- "$@"; }
pass() { echo "PASS - $*"; }
fail() { echo "FAIL - $*"; exit 1; }

kubectl -n "$NS" rollout status deployment/jobboard --timeout=300s

echo "== Contexte de sécurité effectif"
[ "$(x id -u)" = "10001" ] && pass "le processus s'exécute en UID 10001 (non-root)" || fail "UID inattendu"
if x sh -c 'touch /srv/ecriture-interdite' 2>/dev/null; then fail "système de fichiers racine modifiable"; else pass "système de fichiers racine en lecture seule"; fi
x sh -c 'touch /data/ecriture-autorisee && rm /data/ecriture-autorisee' && pass "volume de données /data accessible en écriture" || fail "/data non inscriptible"
status="$(x sh -c "grep -E '^(CapEff|NoNewPrivs|Seccomp):' /proc/1/status")"
echo "$status"
echo "$status" | grep -Eq '^CapEff:[[:space:]]+0+$'        && pass "aucune capability Linux (CapEff = 0)"        || fail "capabilities présentes"
echo "$status" | grep -Eq '^NoNewPrivs:[[:space:]]+1$'     && pass "élévation de privilèges interdite (NoNewPrivs = 1)" || fail "NoNewPrivs absent"
echo "$status" | grep -Eq '^Seccomp:[[:space:]]+2$'        && pass "profil seccomp actif (RuntimeDefault)"        || fail "seccomp inactif"
x sh -c 'test ! -e /var/run/secrets/kubernetes.io/serviceaccount/token' && pass "aucun jeton de compte de service monté dans le pod" || fail "jeton de compte de service présent"

echo "== Secrets non exposés en clair"
inline="$(kubectl -n "$NS" get deploy jobboard -o jsonpath='{.spec.template.spec.containers[0].env[?(@.name=="SECRET_KEY")].value}')"
[ -z "$inline" ] && pass "SECRET_KEY n'a aucune valeur en clair dans le Deployment" || fail "valeur en clair dans le Deployment"
ref="$(kubectl -n "$NS" get deploy jobboard -o jsonpath='{.spec.template.spec.containers[0].env[?(@.name=="SECRET_KEY")].valueFrom.secretKeyRef.name}')"
[ "$ref" = "jobboard-runtime" ] && pass "SECRET_KEY provient du Secret jobboard-runtime (secretKeyRef)" || fail "secretKeyRef absent"
secret="$(kubectl -n "$NS" get secret jobboard-runtime -o jsonpath='{.data.SECRET_KEY}' | base64 -d)"
echo "::add-mask::$secret"
[ -n "$secret" ] || fail "Secret vide"
if grep -rqF -- "$secret" k8s scripts tests .github app Dockerfile 2>/dev/null; then fail "la valeur du secret figure dans le dépôt"; else pass "la valeur du secret ne figure ni dans les manifestes ni dans le code"; fi
if kubectl -n "$NS" logs deploy/jobboard | grep -qF -- "$secret"; then fail "secret présent dans les journaux"; else pass "secret absent des journaux de l'application"; fi
if kubectl -n "$NS" describe pods | grep -qF -- "$secret"; then fail "secret visible dans kubectl describe"; else pass "secret absent de kubectl describe"; fi

echo "== Application répond dans le pod"
x python -c "import urllib.request; r=urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=5); assert r.status==200; print(r.read().decode())" && pass "GET /health = 200" || fail "/health ne répond pas 200"
echo "Contrôles d'exécution : tous réussis."
