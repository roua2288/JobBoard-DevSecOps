#!/bin/sh
# 4.5 : une charge non durcie est refusée par le contrôle d'admission ; une charge durcie est acceptée.
# Les refus viennent de deux mécanismes : Pod Security Admission (labels du namespace) et la ValidatingAdmissionPolicy jobboard-hardening.
# --dry-run=server exécute toute la chaîne d'admission sans créer le pod.
set -eu
NS=jobboard
DIR="$(dirname "$0")/../tests/k8s"
out="$(mktemp)"
trap 'rm -f "$out"' EXIT

# $1 fichier, $2 motif attendu dans le message de refus, $3 description.
# Une politique d'admission nouvellement créée met quelques secondes à devenir active : on réessaie tant que la charge est acceptée.
expect_reject() {
  n=0
  while [ "$n" -lt 12 ]; do
    if kubectl create -n "$NS" -f "$DIR/$1" --dry-run=server >"$out" 2>&1; then
      n=$((n + 1)); sleep 5
    else
      cat "$out"
      if grep -qF "$2" "$out"; then echo "PASS: $3"; return 0; fi
      echo "FAIL: $3 : refus sans le motif attendu ($2)"; return 1
    fi
  done
  cat "$out"; echo "FAIL: $3 : charge non conforme ACCEPTÉE"; return 1
}

echo "== Témoin positif : une charge durcie doit être acceptée"
if kubectl create -n "$NS" -f "$DIR/good.yaml" --dry-run=server >"$out" 2>&1; then
  cat "$out"; echo "PASS: charge durcie acceptée (le test de refus n'est donc pas trivial)"
else
  cat "$out"; echo "FAIL: la charge durcie est refusée"; exit 1
fi

echo "== Refus par Pod Security Admission"
expect_reject bad-root.yaml 'violates PodSecurity' "pod root sans contexte de sécurité refusé"
expect_reject bad-privileged.yaml 'violates PodSecurity' "pod privilégié refusé"

echo "== Refus par la ValidatingAdmissionPolicy jobboard-hardening"
expect_reject bad-no-limits.yaml "ValidatingAdmissionPolicy 'jobboard-hardening'" "pod sans limites ni système de fichiers en lecture seule refusé"
expect_reject bad-latest-tag.yaml "ValidatingAdmissionPolicy 'jobboard-hardening'" "image :latest refusée"

echo "Admission : toutes les vérifications ont réussi."
