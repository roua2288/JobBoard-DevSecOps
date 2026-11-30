# Registre des exceptions de sécurité

Politique : [GATE_POLICY.md §4](GATE_POLICY.md). Contrôlé automatiquement par `scripts/check_exceptions.py` (job `secrets`).

## Exceptions de vulnérabilité (SCA, image, IaC, SAST)

Aucune exception accordée à ce jour.

Modèle à copier pour toute demande (à valider par un second membre de l'équipe avant fusion) :

| Champ | Contenu |
|---|---|
| Identifiant / emplacement | CVE ou règle, paquet ou fichier concerné |
| Gravité | HIGH ou CRITICAL |
| Justification et exploitabilité | pourquoi le code vulnérable n'est pas atteignable, ou pas de correctif disponible |
| Mesure compensatoire | contrôle en place pendant l'exception |
| Responsable | nom |
| Approbateur | nom (différent du responsable) |
| Expiration | ≤ 7 jours (CRITICAL) ou ≤ 30 jours (HIGH) |

Mise en œuvre technique : fichier `.trivyignore.yaml` avec `statement` et `expired_at` pour chaque CVE (Trivy ignore l'entrée après la date) et référence à ce registre.

## Faux positifs de secrets (Gitleaks)

| ID | Empreinte (`.gitleaksignore`) | Nature | Vérification | Revue avant |
|---|---|---|---|---|
| GL-001 | commit `7f4794c`, `tests/test_f4_f7.py`, règle `generic-api-key`, ligne 9 | Mot de passe **de test fictif** (compte jetable de la base éphémère de test) | Valeur remplacée dans le code courant par `secrets.token_urlsafe(24)` ; la valeur historique ne protège aucune ressource réelle | 2027-02-27 |
| GL-002 | commit `7d6ca7d`, `tests/test_f3_f8.py`, règle `generic-api-key`, ligne 15 | Idem (tests F3/F8) | Idem | 2027-02-27 |

Responsable : équipe JobBoard. **À faire avant la soutenance : un second membre confirme le classement « faux positif » (approbation explicite) et l'inscrit ici.**

Pourquoi par empreinte et sur 90 jours : l'empreinte désigne un commit + fichier + ligne précis, donc ne masque aucune nouvelle fuite ; la revue à 90 jours oblige à reconfirmer que la valeur n'a jamais été réelle ou à réécrire l'historique pour la supprimer.
