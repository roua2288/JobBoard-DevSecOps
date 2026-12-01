#!/usr/bin/env bash
# 4.5 : segmentation réseau. Séquence : référence -> refus par défaut -> autorisation ciblée -> l'application reste joignable.
# Nécessite un CNI qui applique les NetworkPolicy (Calico dans le pipeline).
#
# Deux clients jetables :
#   - "externe"  : namespace attacker, aucune autorisation. Doit toujours être bloqué après la segmentation.
#   - "contrôleur" : pod portant l'identité autorisée par k8s/network/02 (namespace ingress-nginx + label controller).
#     C'est une simulation par identité : on prouve la règle réseau sans dépendre de l'installation d'un vrai ingress-nginx.
set -euo pipefail
NS=jobboard
URL="http://jobboard.${NS}.svc.cluster.local:8000/health"
CTRL_LABELS="app.kubernetes.io/component=controller"

for ns in attacker ingress-nginx; do
  kubectl create namespace "$ns" --dry-run=client -o yaml | kubectl apply -f - >/dev/null
done

# Affiche OK (requête réussie), BLOCKED (le client a démarré mais la requête a échoué) ou ERROR (le client n'a jamais tourné :
# un pod en échec de téléchargement d'image ne doit JAMAIS être interprété comme un blocage réseau).
probe() {
  local ns=$1 labels=$2 name phase result=ERROR
  name="probe-$RANDOM$RANDOM"
  local args=(run "$name" -n "$ns" --image=busybox:1.37 --restart=Never)
  if [ -n "$labels" ]; then args+=(--labels="$labels"); fi
  args+=(--command -- sh -c "wget -q -T 5 -O - $URL | grep -q healthy")
  kubectl "${args[@]}" >/dev/null
  for _ in $(seq 1 60); do
    phase="$(kubectl get pod "$name" -n "$ns" -o jsonpath='{.status.phase}' 2>/dev/null || true)"
    case "$phase" in
      Succeeded) result=OK; break ;;
      Failed) result=BLOCKED; break ;;
    esac
    sleep 2
  done
  kubectl delete pod "$name" -n "$ns" --wait=false >/dev/null 2>&1 || true
  echo "$result"
}

# Une NetworkPolicy met quelques secondes à être appliquée : on réessaie jusqu'à obtenir le résultat attendu.
expect() {
  local label=$1 want=$2 ns=$3 labels=$4 got=none n
  for n in 1 2 3 4 5 6; do
    got="$(probe "$ns" "$labels")"
    if [ "$got" = "$want" ]; then echo "PASS - $label -> $got"; return 0; fi
    sleep 5
  done
  echo "FAIL - $label : attendu $want, obtenu $got"
  return 1
}

echo "== 1. Référence : sans NetworkPolicy, l'application est joignable"
kubectl -n "$NS" get networkpolicy 2>&1 | sed 's/^/   /'
expect "client externe, avant segmentation" OK attacker ""

echo "== 2. Refus par défaut"
kubectl apply -f k8s/network/01-default-deny.yaml
expect "client externe, après refus par défaut" BLOCKED attacker ""
expect "contrôleur ingress, après refus par défaut (rien n'est encore autorisé)" BLOCKED ingress-nginx "$CTRL_LABELS"

echo "== 3. Autorisation ciblée"
kubectl apply -f k8s/network/02-allow-ingress-controller.yaml
expect "contrôleur ingress, après autorisation ciblée" OK ingress-nginx "$CTRL_LABELS"
expect "client externe, reste bloqué" BLOCKED attacker ""
expect "pod du namespace ingress-nginx SANS le label controller, reste bloqué" BLOCKED ingress-nginx "app=autre"

echo "== 4. L'application n'est pas cassée par la segmentation (sondes kubelet incluses)"
echo "   attente de 45 s : laisse passer plusieurs cycles de sondes readiness/liveness sous refus par défaut"
sleep 45
expect "contrôleur ingress, après 45 s" OK ingress-nginx "$CTRL_LABELS"
ready="$(kubectl -n "$NS" get deploy jobboard -o jsonpath='{.status.readyReplicas}')"
restarts="$(kubectl -n "$NS" get pod -l app=jobboard -o jsonpath='{.items[0].status.containerStatuses[0].restartCount}')"
echo "   replicas prêts = ${ready:-0}, redémarrages = ${restarts:-?}"
[ "${ready:-0}" = "1" ] && echo "PASS - le Deployment reste prêt (1/1)" || { echo "FAIL - Deployment non prêt"; exit 1; }
[ "${restarts:-1}" = "0" ] && echo "PASS - aucun redémarrage causé par la segmentation" || { echo "FAIL - le pod a redémarré"; exit 1; }

echo "== 5. Egress fermé : l'application ne peut contacter aucun service (ex. DNS du cluster)"
dns_ip="$(kubectl -n kube-system get svc kube-dns -o jsonpath='{.spec.clusterIP}')"
out="$(kubectl -n "$NS" exec -i deploy/jobboard -- env DNS_IP="$dns_ip" python - <<'PY' 2>&1 || true
import os, socket
s = socket.socket()
s.settimeout(5)
try:
    s.connect((os.environ["DNS_IP"], 53))
    print("CONNECTED")
except Exception as e:
    print("BLOCKED:" + type(e).__name__)
PY
)"
echo "   $out"
echo "$out" | grep -q '^BLOCKED' && echo "PASS - connexion sortante vers kube-dns refusée" || { echo "FAIL - connexion sortante possible"; exit 1; }

echo "Segmentation réseau : toutes les vérifications ont réussi."
