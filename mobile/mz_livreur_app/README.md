# MZ Livreur — Authentification, inscription et profil

Cette application Flutter est reliée au backend FastAPI fourni dans le même ZIP.

## Fonctions

- inscription d'un livreur ;
- attente de validation administrateur ;
- authentification JWT ;
- persistance du token ;
- consultation et modification du profil ;
- déconnexion ;
- mode clair et sombre.

## Démarrage

```powershell
cd mobile\mz_livreur_app
flutter pub get
flutter run
```

Pour un émulateur Android, l'application utilise automatiquement :

```text
http://10.0.2.2:8000
```

Pour un téléphone réel, utilisez l'adresse IP locale du PC :

```powershell
flutter run --dart-define=API_BASE_URL=http://192.168.1.14:8000
```

Remplacez `192.168.1.14` par l'adresse IPv4 du PC. Le téléphone et le PC doivent être connectés au même réseau Wi-Fi.

## Endpoints API

```text
POST  /auth/courier/register
POST  /auth/courier/login
GET   /auth/me
PATCH /auth/me
```

L'administrateur peut valider le compte depuis Swagger :

```text
GET  /admin/couriers/pending
POST /admin/couriers/{courier_id}/approve
```


## Planification Google Maps

La carte de planification utilise Google Maps pour l'affichage et OSRM pour calculer la geometrie routiere. Google Routes API n'est pas utilisee et aucun tracking GPS live n'est active.
