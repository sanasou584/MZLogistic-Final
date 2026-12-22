# Google Maps + OSRM - MZ Logistic

Cette version affiche une vraie carte Google Maps et un trajet routier qui suit les routes, sans utiliser Google Routes API et sans tracking GPS temps reel.

## 1. Backend - routage OSRM

Le backend reprend le principe du code initial fourni et appelle le serveur OSRM public pour calculer la geometrie routiere :

```text
https://router.project-osrm.org/route/v1/driving/...
```

Configuration optionnelle dans `backend/.env` :

```env
OSRM_BASE_URL=https://router.project-osrm.org
OSRM_MAX_POINTS_PER_REQUEST=25
OSRM_TIMEOUT_SECONDS=25
```

Aucune cle Google Routes API n'est requise.

## 2. Flutter Web (Chrome / Edge)

Ouvrir :

`mobile/mz_livreur_app/web/index.html`

Puis remplacer `VOTRE_CLE_GOOGLE_MAPS` dans :

```html
<script src="https://maps.googleapis.com/maps/api/js?key=VOTRE_CLE_GOOGLE_MAPS"></script>
```

Puis :

```powershell
flutter pub get
flutter run -d chrome --web-port=8080 --dart-define=API_BASE_URL=http://127.0.0.1:8000
```

## 3. Flutter Android

Dans `mobile/mz_livreur_app/android/local.properties` :

```properties
GOOGLE_MAPS_API_KEY=VOTRE_CLE_GOOGLE_MAPS_ANDROID
```

## 4. Frontend Admin React

Dans `frontend/.env.local` :

```env
VITE_GOOGLE_MAPS_API_KEY=VOTRE_CLE_GOOGLE_MAPS_WEB
```

Puis :

```powershell
npm install
npm run dev
```

## APIs Google a activer

Pour le frontend web :

- Maps JavaScript API.

Pour Android :

- Maps SDK for Android.

**Google Routes API n'est pas utilisee dans cette version.**

La ligne routiere provient d'OSRM et est dessinee sur Google Maps.
