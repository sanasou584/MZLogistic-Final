# MZ Logistic - Authentification, colis et vehicules - Authentification, utilisateurs, inscription expéditeur et colis

Projet autonome FastAPI + React/Vite.

## Fonctions

- Authentification administrateur.
- Inscription et authentification expéditeur.
- Validation de l'expéditeur par l'administrateur.
- Inscription expéditeur avec téléphone principal, téléphone secondaire, gouvernorat, délégation, localité et adresse complémentaire.
- Validation identique des localités côté React et côté FastAPI.
- Gestion des colis côté expéditeur et administrateur.
- Design existant conservé, avec le nouveau design fourni pour `ShipperRegister`.

## Backend PostgreSQL

Cette version demarre avec PostgreSQL. Creez le role et la base a l'aide de :

```text
backend/POSTGRESQL_SETUP.sql
```

Puis, dans PowerShell :

```powershell
cd backend
Copy-Item .env.example .env
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\START_POSTGRESQL_WINDOWS.ps1
```

Le script utilise un environnement virtuel court dans `%USERPROFILE%\.venvs\mzlogistic` afin d'eviter l'erreur Windows Long Path lors de l'installation de `psycopg2-binary`.

API : http://127.0.0.1:8000/docs

Compte admin initial :

- Email : `admin@mz.com`
- Mot de passe : `Admin1234`

La configuration detaillee se trouve dans `backend/POSTGRESQL_WINDOWS.md`.

## Frontend

```powershell
cd frontend
npm config set registry https://registry.npmjs.org/
npm install
npm run dev
```

Application : http://localhost:5173


## Gestion des vehicules

La page administrateur `/admin/vehicules` permet de :

- afficher, rechercher et filtrer les vehicules ;
- creer un vehicule ;
- modifier son nom, son matricule, son statut et ses capacites ;
- saisir les dimensions internes du camion et calculer son volume ;
- supprimer un vehicule.

API protegee par le role administrateur :

- `GET /admin/vehicles/`
- `POST /admin/vehicles/`
- `PUT /admin/vehicles/{vehicle_id}`
- `DELETE /admin/vehicles/{vehicle_id}`

## Application mobile Flutter — livreur

Le dossier `mobile/mz_livreur_app` contient :

- inscription du livreur ;
- attente de validation par l'administrateur ;
- authentification JWT ;
- tableau de bord mobile ;
- consultation et modification du profil ;
- demande de congé avec dates et motif ;
- suivi du statut et de l'historique des congés ;
- déconnexion et mode clair/sombre.

Démarrage :

```powershell
cd mobile\mz_livreur_app
flutter pub get
flutter run
```

Sur émulateur Android, l'API utilisée par défaut est `http://10.0.2.2:8000`.
Pour un téléphone réel :

```powershell
flutter run --dart-define=API_BASE_URL=http://192.168.1.14:8000
```

Validation d'un livreur depuis Swagger :

- `GET /admin/couriers/pending`
- `POST /admin/couriers/{courier_id}/approve`
- `DELETE /admin/couriers/{courier_id}` pour refuser.

## Gestion des livreurs par l'administrateur

Le portail administrateur contient maintenant deux pages supplémentaires, intégrées au menu existant sans modifier le design général :

- `/admin/livreurs` : demandes d'inscription des livreurs ;
- `/admin/livreurs/approuves` : gestion des livreurs validés.

Fonctions disponibles :

- rechercher un livreur par nom, email ou téléphone ;
- consulter les demandes en attente ;
- approuver un livreur en lui affectant une région, un dépôt, un jour de repos et une date de fin de contrat ;
- refuser une demande ;
- consulter et filtrer les livreurs approuvés ;
- modifier la région, le dépôt et le jour de repos ;
- modifier le statut : actif, congé temporaire ou contrat terminé ;
- renouveler un contrat terminé avec une nouvelle date future ;
- supprimer un compte livreur.

API administrateur :

- `GET /admin/couriers/pending`
- `GET /admin/couriers/approved`
- `POST /admin/couriers/{courier_id}/approve`
- `PATCH /admin/couriers/{courier_id}`
- `POST /admin/couriers/{courier_id}/reject`
- `DELETE /admin/couriers/{courier_id}`

Le démarrage du backend vérifie automatiquement les colonnes administratives du livreur dans une ancienne base locale. Pour PostgreSQL, une migration manuelle est aussi fournie dans :

```text
backend/migrations/001_add_courier_management_columns.sql
```

### Parcours de test

1. Créer un compte depuis l'application Flutter avec `/auth/courier/register`.
2. Se connecter au portail web comme administrateur.
3. Ouvrir **Livreurs > Demandes**.
4. Cliquer sur **Affecter et confirmer**.
5. Choisir la région, le dépôt, le jour de repos et une date de contrat future.
6. Retrouver le compte dans **Livreurs > Approuvés**.
7. Le livreur peut ensuite se connecter depuis l'application mobile.

## Ajout : emails, OTP et impression des colis

Cette version conserve la meme structure de projet et ajoute uniquement les fichiers necessaires afin de faciliter un nouveau commit Git.

### Activer les emails Gmail

1. Activez la validation en deux etapes sur le compte Gmail utilise.
2. Creez un mot de passe d'application Gmail de 16 caracteres.
3. Dans `backend/.env`, configurez :

```env
MAIL_ENABLED=true
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
MAIL_USERNAME=votre-adresse@gmail.com
MAIL_PASSWORD=votre-mot-de-passe-application
MAIL_FROM=votre-adresse@gmail.com
MAIL_STARTTLS=true
MAIL_SSL_TLS=false
```

N'utilisez pas le mot de passe Gmail normal dans `MAIL_PASSWORD`.

Les emails suivants sont pris en charge :

- confirmation apres acceptation d'un expediteur ;
- confirmation apres acceptation d'un livreur ;
- code OTP a six chiffres pour la reinitialisation du mot de passe ;
- expiration du code OTP apres dix minutes.

### Impression des colis

Le bouton `Imprimer` reste disponible uniquement dans la liste des colis de l'expéditeur.
Il a été supprimé des pages administrateur suivantes :

- tous les colis ;
- colis confirmés ;
- colis refusés.

La fiche expéditeur imprimée contient les informations du destinataire, l'adresse, le dépôt, le poids, les dimensions, le prix, les produits, le numéro de suivi et un QR code.

## Gestion des congés livreur et administrateur

### Application Flutter livreur

La route mobile `/conges` permet au livreur de :

- sélectionner une date de début et une date de fin ;
- saisir le motif de sa demande ;
- envoyer une seule demande en attente à la fois ;
- consulter l'historique de ses demandes ;
- voir les statuts `En attente`, `Approuvée` et `Refusée` ;
- consulter la raison indiquée par l'administrateur en cas de refus.

API livreur :

- `GET /courier/leaves`
- `POST /courier/leaves`

### Portail administrateur

La page `/admin/livreurs/conges`, accessible depuis **Livreurs > Congés**, permet de :

- consulter les congés actuellement actifs ;
- consulter les demandes en attente ;
- approuver une demande ;
- refuser une demande avec une raison obligatoire ;
- consulter l'historique des demandes traitées.

API administrateur :

- `GET /admin/courier-leaves`
- `POST /admin/courier-leaves/{request_id}/approve`
- `POST /admin/courier-leaves/{request_id}/deny`

La table `courier_leave_requests` est créée automatiquement au démarrage sur une nouvelle base. Une migration PostgreSQL manuelle est également fournie :

```text
backend/migrations/002_add_courier_leave_requests.sql
```

Lorsqu'un congé approuvé couvre la date actuelle, le statut calculé du livreur devient automatiquement `temporary_leave`. Une fois la période terminée, son statut normal est de nouveau utilisé.

## Génération des tournées - Système expert IA symbolique

Cette version ajoute un moteur de génération sans machine learning : règles métier explicites + OR-Tools.

- Page admin : `http://localhost:5173/admin/route-planner`
- API : `POST /admin/tournees/generate`
- Documentation : `backend/IA_SYMBOLIQUE.md`

Le backend démarre toujours avec PostgreSQL via `backend/START_POSTGRESQL_WINDOWS.ps1`.
