# Modifications ajoutees au commit suivant

Cette archive est basee directement sur `MZ-Logistic-V2-mobile-gestion-livreurs-admin`.
La structure et les noms de dossiers sont conserves pour permettre de remplacer les fichiers puis de creer un nouveau commit sans reorganisation du projet.

## Fichiers modifies

- `backend/.env.example`
- `backend/app/core/email_service.py`
- `backend/app/api/routes/auth.py`
- `backend/app/api/routes/admin_couriers.py`
- `frontend/src/pages/shipper/TousColis.jsx`
- `frontend/src/pages/admin/Colis.jsx`
- `frontend/src/pages/admin/ColisConfirmes.jsx`
- `frontend/src/pages/admin/ColisRefuses.jsx`
- `README.md`

## Nouveau fichier

- `frontend/src/utils/printColis.js`

## Configuration obligatoire pour recevoir les emails

Copiez `.env.example` vers `.env`, renseignez une adresse Gmail et un mot de passe d'application, puis passez `MAIL_ENABLED` a `true`.

## Mise à jour de la version avec gestion des congés

Dans la version suivante, le bouton d'impression a été retiré des pages administrateur à la demande du projet. L'impression reste disponible uniquement pour l'expéditeur. Les fonctions email et OTP décrites ci-dessus restent inchangées.
