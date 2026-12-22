# Nouvelles modifications - IA symbolique + PostgreSQL

Cette archive est basée directement sur :

`MZ-Logistic-V2-mobile-gestion-livreurs-admin-mail-otp-conges-postgresql-sans-impression-admin.zip`

La racine du projet reste exactement :

`MZ-Logistic-V2-mobile-gestion-livreurs-admin/`

## Ajouts backend

- `backend/app/models/tournee.py`
- `backend/app/services/symbolic_route_service.py`
- `backend/app/api/routes/admin_tournees.py`
- `backend/migrations/003_add_symbolic_expert_tournees.sql`
- `backend/IA_SYMBOLIQUE.md`
- dépendance `ortools==9.15.6755`

## Ajouts frontend admin

- `frontend/src/pages/admin/RoutePlanner.jsx`
- `frontend/src/pages/admin/TourneesAccepted.jsx`
- `frontend/src/pages/admin/TourneesHistory.jsx`
- routes admin ajoutées dans `frontend/src/App.jsx`

## Principe

Aucun dataset, aucune prédiction et aucun entraînement ne sont utilisés.
Le système applique des règles métier explicites, construit des groupes logistiques, évalue des affectations possibles par un coût symbolique puis confie la sélection globale et l'ordre des arrêts à OR-Tools.

Les congés, fins de contrat, jours de repos, états des véhicules, dépôts, poids, volumes et colis lourds sont pris en compte avant la sélection finale.
