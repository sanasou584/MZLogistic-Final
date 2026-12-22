# Modifications : gestion des congés et retrait de l’impression administrateur

Cette archive est basée directement sur `MZ-Logistic-V2-mobile-gestion-livreurs-admin-mail-otp-impression-colis`.
Les noms et l’arborescence existants sont conservés pour permettre de recopier les fichiers dans le dépôt actuel et créer un nouveau commit sans déplacer les modules.

## Nouveaux fichiers

- `backend/app/models/courier_leave.py`
- `backend/app/schemas/courier_leave.py`
- `backend/app/services/courier_leave_service.py`
- `backend/app/api/routes/courier_leaves.py`
- `backend/app/api/routes/admin_courier_leaves.py`
- `backend/migrations/002_add_courier_leave_requests.sql`
- `frontend/src/pages/admin/LivreursConges.jsx`
- `mobile/mz_livreur_app/lib/screens/conges.dart`

## Fichiers modifiés

- `backend/app/main.py`
- `backend/app/api/deps.py`
- `backend/app/api/routes/auth.py`
- `backend/app/api/routes/admin_couriers.py`
- `backend/app/models/__init__.py`
- `backend/app/models/user.py`
- `frontend/src/App.jsx`
- `frontend/src/pages/admin/AdminLayout.jsx`
- `frontend/src/pages/admin/Colis.jsx`
- `frontend/src/pages/admin/ColisConfirmes.jsx`
- `frontend/src/pages/admin/ColisRefuses.jsx`
- `mobile/mz_livreur_app/lib/main.dart`
- `mobile/mz_livreur_app/lib/screens/dashboard.dart`
- `README.md`
- `NOUVELLES_MODIFICATIONS_MAIL_OTP_IMPRESSION.md`

## Gestion des congés

### Livreur

- créer une demande avec date de début, date de fin et motif ;
- empêcher plusieurs demandes simultanément en attente ;
- empêcher le chevauchement avec une demande en attente ou approuvée ;
- consulter l’historique et la raison d’un refus ;
- afficher automatiquement le statut de congé pendant une période approuvée.

### Administrateur

- consulter les demandes en attente, l’historique et les congés en cours ;
- approuver une demande ;
- refuser une demande avec une raison obligatoire ;
- vérifier la date de fin de contrat et les chevauchements.

## Impression

Le bouton `Imprimer` a été supprimé uniquement des pages administrateur :

- `frontend/src/pages/admin/Colis.jsx`
- `frontend/src/pages/admin/ColisConfirmes.jsx`
- `frontend/src/pages/admin/ColisRefuses.jsx`

L’impression des colis reste disponible pour l’expéditeur dans `frontend/src/pages/shipper/TousColis.jsx`.

## Fonctionnalités conservées

- emails de confirmation après approbation ;
- code OTP et réinitialisation du mot de passe ;
- gestion des livreurs ;
- impression côté expéditeur ;
- structure précédente du projet.
