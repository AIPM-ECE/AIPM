# integration/ : Moodle et format Boostcamp

**Responsable** : Omar · branche `omar/integration-boostcamp`

Boostcamp, la plateforme de l'ECE, repose sur Moodle. Comme nous n'y avons pas accès, nous travaillons sur une instance Moodle à nous (conseil du superviseur technique, réunion du 08/12).

## Ce qui va ici

- La configuration d'un Moodle local de test (service Docker, ajouté dans `infra/` avec Jalil).
- L'intégration d'AIPM comme **outil externe LTI 1.3** dans un cours Moodle : Moodle transmet l'identité et le rôle (enseignant, étudiant), qui alimentent les rôles d'AIPM.
- Les routes de lancement `/lti/login` et `/lti/launch` (voir [docs/CONTRAT_API.md](../docs/CONTRAT_API.md)), à écrire avec Elfried côté back-end.
- Le format Boostcamp : structure des cours, consignes et rendus, pour le contrôle des livrables.

## Avantage

Le jour où l'école voudra AIPM dans le vrai Boostcamp, il suffira de le déclarer comme outil externe, sans recoder.
