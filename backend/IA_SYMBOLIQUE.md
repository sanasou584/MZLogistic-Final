# Système expert d'IA symbolique - MZ Logistic

Cette version n'utilise **aucun modèle de machine learning** et ne réalise **aucun entraînement**.
La génération des tournées combine :

1. une base de règles métier explicites ;
2. un moteur de décision symbolique ;
3. OR-Tools Routing pour l'ordre des arrêts ;
4. OR-Tools CP-SAT pour choisir globalement les affectations livreur-véhicule.

## Règles principales

- seuls les colis acceptés et en attente sont planifiables ;
- regroupement par dépôt de départ et gouvernorat de destination ;
- maximum 60 colis par groupe normal ;
- un colis de 500 kg ou plus peut créer une tournée dédiée ;
- exclusion des livreurs inactifs, non approuvés, en congé, en repos ou en fin de contrat ;
- priorité aux livreurs du même dépôt et de la même région ;
- exclusion des véhicules en maintenance ou inactifs ;
- respect des capacités de poids et de volume ;
- préférence pour le véhicule compatible avec le moins de capacité inutilisée ;
- un livreur et un véhicule sont utilisés au maximum une fois dans la même génération ;
- OR-Tools minimise le coût symbolique global et l'ordre des arrêts.

## API

- `POST /admin/tournees/generate`
- `GET /admin/tournees/expert-rules`
- `GET /admin/tournees/proposed`
- `GET /admin/tournees/accepted`
- `GET /admin/tournees/history`
- `POST /admin/tournees/{id}/accept`
- `POST /admin/tournees/{id}/reject`

Exemple de génération :

```json
{
  "execution_date": "2026-08-08",
  "depot_depart": "kairouan",
  "start_hour": 8
}
```

## PostgreSQL

Sur une nouvelle base, SQLAlchemy crée automatiquement `tournees` et `tournee_colis` au démarrage.
Le fichier `migrations/003_add_symbolic_expert_tournees.sql` permet aussi de voir ou créer manuellement le schéma.

## Important

Le terme exact à utiliser dans le rapport est :

> Système expert d'IA symbolique pour la planification logistique, combiné à de l'optimisation combinatoire avec OR-Tools.

Il ne faut pas présenter cette version comme un modèle entraîné ou un système de machine learning.
