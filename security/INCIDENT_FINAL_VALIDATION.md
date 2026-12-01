# Rapport final de validation - 4.7

## 1. Contexte

- Projet : JobBoard-DevSecOps
- Responsable : Roua Ben Amor
- Date : 01/12/2026
- Branche : feature/monitoring
- Environnement : Docker Compose local
- Incident : tentative d'acces non autorise
- Cible : endpoint /metrics
- Outils : Prometheus, Grafana, Loki, Alloy et Python

## 2. Detection

Une tentative d'acces a une ressource reservee
a l'administrateur a ete rejouee.

JobBoard a produit un journal JSON access_denied.

Correlation ID :
34a6139234134299a26792aa9e41019f

Le compteur access_denied est passe de 2 a 3.
Prometheus a declenche automatiquement
l'alerte JobBoardAccessDenied.

Le meme evenement a ete retrouve dans Loki.
Le detecteur Python a egalement genere une alerte
unauthorized_access lors de son execution manuelle.

## 3. Confinement

Une action administrative de desactivation
du compte de test a ete enregistree.

Heure locale : 03:00:59

Correlation ID :
94aed53914af4f46ae21dd291040a2de

Le blocage effectif de la session doit etre
confirme par une preuve fonctionnelle distincte.

## 4. Eradication

Les protections existantes ont ete verifiees.

Resultat : 33 tests reussis en 23.48 secondes.

Aucune intrusion reussie n'a ete observee
dans le cadre de cet exercice.

Aucune nouvelle correction applicative
n'a ete necessaire pendant cette phase.

## 5. Retablissement

Une action de reactivation a ete enregistree
a 03:05:27, suivie d'un login_success a 03:05:39.

Correlation ID reactivation :
996bb8c566524479bffeb16d6812a240

Correlation ID connexion :
5b2e6cb6327d4a80aabd05cb2c90d2b0

L'application est restee disponible.

Les quatre regles Prometheus sont revenues
a l'etat inactive avec health=ok.

Les journaux centralises ne contiennent pas
l'identite du compte. La verification de
l'espace recruteur complete ces preuves.

## 6. Retour d'experience

Points positifs :

- Detection automatique par Prometheus.
- Centralisation autonome des logs.
- Investigation par identifiant de correlation.
- Absence de donnees sensibles dans les
  journaux structures observes.
- Dashboard Grafana avec 12 panels.
- Conservation des preuves techniques.
- Demarrage automatise des cinq services.
- Absence de regression dans les 33 tests.

Ameliorations possibles :

- Ajouter des notifications automatiques.
- Tester la rotation effective des fichiers.
- Verifier la reproductibilite sur un environnement vierge.
- Ajouter des scenarios de detection supplementaires.
- Etendre le monitoring au deploiement Kubernetes.

## 7. Resultats

| Indicateur | Avant | Pendant | Apres |
|---|---:|---:|---:|
| Access denied | 2 | 3 | 3 |
| Alertes actives | 0 | 1 | 0 |

Compteur user_toggled : 2 vers 4.
Compteur login_success final : 10.
Tests de non-regression : 33/33.
Etat final de JobBoard : healthy.

## 8. Preuves

Les preuves techniques sont disponibles dans :

evidence/monitoring/final/

## 9. Conclusion

L'exercice confirme la detection automatique
d'une tentative d'acces non autorise,
sa journalisation et sa correlation.

Le plan de reponse a incident a ete deroule
avec intervention manuelle de l'administrateur.

La detection est automatique mais la reponse
n'est pas entierement automatisee.

Les preuves fonctionnelles du confinement
et du retablissement completent la validation.
