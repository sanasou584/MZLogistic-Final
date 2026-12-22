# Nouvelles modifications

Cette archive conserve exactement le dossier racine :

```text
MZ-Logistic-V2-mobile-gestion-livreurs-admin
```

Elle est derivee de la version :

```text
MZ-Logistic-V2-mobile-gestion-livreurs-admin-mail-otp-impression-colis
```

## Ajouts

- gestion des demandes de conge dans Flutter ;
- historique et statut des demandes du livreur ;
- page administrateur Livreurs > Conges ;
- approbation et refus avec motif ;
- table PostgreSQL `courier_leave_requests` ;
- statut livreur calcule `temporary_leave` pendant un conge approuve ;
- configuration PostgreSQL par defaut ;
- pilote `psycopg2-binary==2.9.12` ;
- script Windows utilisant un venv court pour eviter l'erreur Long Path.

## Suppression

- suppression du bouton `Imprimer` dans les pages colis administrateur.

L'impression reste disponible uniquement pour l'expediteur.
