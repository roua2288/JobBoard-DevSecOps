#!/usr/bin/env bash
# 4.5 : moindre privilège. Les droits sont interrogés par usurpation d'identité (kubectl auth can-i --as).
set -euo pipefail
status=0
# $1 description, $2 attendu (yes|no), $3 compte de service, $4 namespace, $5 verbe, $6 ressource
check() {
  local got
  got="$(kubectl auth can-i "$5" "$6" -n "$4" --as="system:serviceaccount:jobboard:$3" 2>/dev/null || true)"
  if [ "$got" = "$2" ]; then echo "PASS - $1 ($3 : $5 $6 = $got)"; else echo "FAIL - $1 : attendu $2, obtenu '$got'"; status=1; fi
}

echo "== Compte de service de l'application (jobboard) : aucun droit sur l'API"
check "ne lit pas les Secrets"          no  jobboard jobboard get    secrets
check "ne liste pas les pods"           no  jobboard jobboard list   pods
check "ne crée pas de pods"             no  jobboard jobboard create pods
check "ne modifie pas le Deployment"    no  jobboard jobboard patch  deployments.apps

echo "== Compte de déploiement (jobboard-deployer) : droits limités au Deployment"
check "peut mettre à jour le Deployment"        yes jobboard-deployer jobboard patch  deployments.apps
check "peut lire les pods"                      yes jobboard-deployer jobboard get    pods
check "peut lire les journaux"                  yes jobboard-deployer jobboard get    pods/log
check "ne lit pas les Secrets"                  no  jobboard-deployer jobboard get    secrets
check "ne crée pas de Secrets"                  no  jobboard-deployer jobboard create secrets
check "n'ouvre pas de shell (pods/exec)"        no  jobboard-deployer jobboard create pods/exec
check "ne modifie pas les NetworkPolicy"        no  jobboard-deployer jobboard patch  networkpolicies.networking.k8s.io
check "ne crée pas de RoleBinding"              no  jobboard-deployer jobboard create rolebindings.rbac.authorization.k8s.io
check "n'a aucun droit hors du namespace"       no  jobboard-deployer kube-system list pods

[ "$status" -eq 0 ] && echo "RBAC : toutes les vérifications ont réussi." || { echo "RBAC : échec."; exit 1; }
