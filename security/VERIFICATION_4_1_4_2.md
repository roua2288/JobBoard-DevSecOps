# Vérification 4.1 et 4.2 · Phase initiale

Le [rapport adapté du Lab 7](VULNERABILITIES.md) contient les commandes Docker, la méthode de démonstration, les huit constats et leur cartographie OWASP 2025 / CWE. Le [modèle STRIDE](THREAT_MODEL.md) couvre les six catégories de menaces. La [sortie de test HTTP](../evidence/lab07-4.2.txt) contient uniquement la preuve des constats initiaux.

Pour le 4.1, construire et contrôler l’image volontairement vulnérable `jobboard:lab`. Pour le 4.2, exécuter `python scripts/before_after.py` (avant puis après correction) ; la traçabilité complète est dans [CONFORMITE_4_2_4_3.md](CONFORMITE_4_2_4_3.md). Attention : `jobboard:lab` embarque désormais le code corrigé.

## 4.2 - Validation collective apres correction

- Version initiale vulnerable : 4374948.
- Nombre de failles initiales : 8.
- Scenarios HTTP reproduits avant correction : 8/8.
- Modele de menace : STRIDE.
- Cartographie : OWASP Top 10:2025 et CWE.
- Tests de non-regression apres correction : 27/27.
- Duree : 19,89 secondes.
- Branche d'integration : integration.

### Documentation des corrections

- [F1 et F2 - Roua](REMEDIATION_F1_F2.md)
- [F3 et F8 - Sywar](REMEDIATION_F3_F8.md)
- [F4 et F7 - Linda](REMEDIATION_F4_F7.md)
- [F5 et F6 - Ahmed](REMEDIATION_F5_F6.md)

Les tests complementaires F4/F7 ont ete ajoutes
lors de l'integration collective.

### Preuves

- [Avant correction](../evidence/lab07-4.2.txt)
- [Apres correction](../evidence/F1-F8-after.txt)
- [Modele STRIDE](THREAT_MODEL.md)
- [Cartographie des vulnerabilites](VULNERABILITIES.md)

### Limites

Les resultats valident les scenarios testes.
La demonstration XSS dans le navigateur reste a confirmer.
La validation PDF ne garantit pas l'innocuite du contenu.
La demonstration finale reste a presenter.

