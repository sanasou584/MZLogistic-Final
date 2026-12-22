# MZ Logistic - Planification sans tracking + Google Maps

Cette version est construite sur la même base **MZ Logistic - IA symbolique + PostgreSQL** et conserve la même racine de projet.

## Admin

- Page `/admin/planification`.
- Affiche uniquement les tournées acceptées.
- Filtres date, dépôt et livreur.
- Vraie carte Google Maps avec dépôt, arrêts et trajet routier OSRM.
- Aucun tracking GPS temps réel.

Configuration : créer `frontend/.env.local` :

```env
VITE_GOOGLE_MAPS_API_KEY=VOTRE_CLE_GOOGLE_MAPS
```

## Livreur

- `Ma planification` : uniquement les tournées `accepted` du livreur authentifié.
- Vraie Google Map pour chaque tournée avec dépôt + arrêts + trajet routier OSRM dans l’ordre OR-Tools.
- `Mes colis affectés` : uniquement les colis appartenant aux tournées du livreur.
- Bouton `Voir le colis sur Google Maps` pour localiser chaque colis affecté.
- Aucun tracking de la position du livreur.

### Flutter Web

Remplacer `VOTRE_CLE_GOOGLE_MAPS` dans :

`mobile/mz_livreur_app/web/index.html`

### Flutter Android

Ajouter dans :

`mobile/mz_livreur_app/android/local.properties`

```properties
GOOGLE_MAPS_API_KEY=VOTRE_CLE_GOOGLE_MAPS_ANDROID
```

Puis lancer :

```powershell
flutter pub get
flutter run -d chrome --web-port=8080 --dart-define=API_BASE_URL=http://127.0.0.1:8000
```

## Backend

Endpoints livreur :

- `GET /courier/planification`
- `GET /courier/tournees/{route_id}`
- `GET /courier/colis-affectes`

Ils utilisent le livreur authentifié et ne permettent pas de consulter les tournées d'un autre livreur.


Le trajet routier est calcule par OSRM selon le principe du code initial fourni. Google Routes API n'est pas utilisee.
