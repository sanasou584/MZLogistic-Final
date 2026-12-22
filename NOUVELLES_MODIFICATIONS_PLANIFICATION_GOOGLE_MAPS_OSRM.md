# MZ Logistic - Planification sans tracking + Google Maps + trajet routier OSRM

Cette version repart exactement du ZIP **MZ Logistic - Google Maps avec vrai trajet routier**, mais remplace l'appel Google Routes API par le principe de routage deja present dans le code initial fourni : **OSRM**.

## Architecture retenue

1. Le moteur d'IA symbolique + OR-Tools genere la tournee et fixe l'ordre des arrets.
2. Le backend reprend cet ordre sans le modifier.
3. Le backend appelle `router.project-osrm.org/route/v1/driving/...` avec `overview=full` et `geometries=geojson`.
4. OSRM renvoie la geometrie routiere, la distance et la duree estimee.
5. Le frontend React et Flutter affichent cette geometrie sur une vraie carte Google Maps.

Donc :

- **OR-Tools** = ordre des arrets.
- **OSRM** = geometrie routiere entre les points dans cet ordre.
- **Google Maps** = affichage de la carte, des marqueurs et de la ligne routiere.
- **Tracking live** = desactive.

## Pourquoi cette version

Le code initial fourni utilisait deja le serveur public OSRM :

```text
https://router.project-osrm.org/route/v1/driving/{coordonnees}?overview=full&geometries=geojson&steps=true
```

Cette version reutilise le meme principe afin de ne pas imposer l'activation de **Google Routes API**.

## Configuration backend

Aucune cle Google Routes API n'est necessaire.

Les valeurs optionnelles suivantes sont disponibles dans `backend/.env` :

```env
OSRM_BASE_URL=https://router.project-osrm.org
OSRM_MAX_POINTS_PER_REQUEST=25
OSRM_TIMEOUT_SECONDS=25
```

Les grandes tournees sont automatiquement decoupees en segments de 25 points maximum, puis les geometries sont recollees dans le meme ordre OR-Tools.

## Configuration Google Maps - Admin React

Creer `frontend/.env.local` :

```env
VITE_GOOGLE_MAPS_API_KEY=VOTRE_CLE_GOOGLE_MAPS
```

La cle sert uniquement a afficher la vraie carte Google Maps.

## Configuration Google Maps - Flutter Web

Dans `mobile/mz_livreur_app/web/index.html`, remplacer :

```text
VOTRE_CLE_GOOGLE_MAPS
```

par votre cle.

## Configuration Google Maps - Flutter Android

Dans `mobile/mz_livreur_app/android/local.properties` :

```properties
GOOGLE_MAPS_API_KEY=VOTRE_CLE_GOOGLE_MAPS_ANDROID
```

## Fonctionnalites conservees

### Admin

- planification des tournees acceptees ;
- filtres date, depot, livreur ;
- vraie Google Map ;
- depot et arrets numerotes ;
- vraie geometrie routiere OSRM ;
- aucun tracking GPS du livreur.

### Livreur

- `Ma planification` ;
- uniquement ses tournees acceptees ;
- vraie Google Map ;
- trajet routier OSRM ;
- `Mes colis affectes` ;
- uniquement les colis de ses propres tournees ;
- ouverture de la position d'un colis dans Google Maps ;
- aucun tracking GPS live.

## Endpoints

```text
GET /admin/tournees/{route_id}/road-route
GET /courier/tournees/{route_id}/road-route
```

Les deux endpoints retournent notamment :

```json
{
  "source": "osrm",
  "map_provider": "Google Maps",
  "tracking_enabled": false,
  "preserves_ortools_stop_order": true,
  "road_path": [],
  "road_distance_km": 0,
  "road_duration_minutes": 0
}
```

Le livreur ne peut demander la geometrie que pour une tournee qui lui est reellement affectee.
