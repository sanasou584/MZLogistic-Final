# Demarrage PostgreSQL sous Windows

Cette version utilise PostgreSQL par defaut.

## 1. Creer le role et la base

Dans pgAdmin, ouvrez Query Tool sur la base `postgres`, puis executez les commandes du fichier :

```text
POSTGRESQL_SETUP.sql
```

Configuration fournie :

```text
Utilisateur : mz_user
Mot de passe : MzLogistic2026Db
Base : mz_logistic
Port : 5432
```

Vous pouvez modifier ces valeurs, mais la meme configuration doit etre reportee dans `backend/.env`.

## 2. Creer le fichier .env

Depuis `backend` :

```powershell
Copy-Item .env.example .env
```

La ligne principale est :

```env
DATABASE_URL=postgresql+psycopg2://mz_user:MzLogistic2026Db@127.0.0.1:5432/mz_logistic
```

Le fichier `.env` contient des secrets et ne doit pas etre commite.

## 3. Eviter l'erreur Windows Long Path

Le chemin du projet est long. Le script `START_POSTGRESQL_WINDOWS.ps1` cree donc le venv dans :

```text
%USERPROFILE%\.venvs\mzlogistic
```

Depuis PowerShell :

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\START_POSTGRESQL_WINDOWS.ps1
```

Le script installe `psycopg2-binary==2.9.12`, verifie son import, puis demarre FastAPI.

## 4. Test manuel

```powershell
$python = "$env:USERPROFILE\.venvs\mzlogistic\Scripts\python.exe"
& $python -c "from sqlalchemy import create_engine, text; from app.core.config import settings; e=create_engine(settings.DATABASE_URL); c=e.connect(); print(c.execute(text('SELECT 1')).scalar()); c.close()"
```

Le resultat attendu est `1`.

## 5. Migrations congés

Sur une base neuve, SQLAlchemy cree automatiquement les tables au demarrage.
Pour une base existante, les scripts manuels sont disponibles dans :

```text
migrations/001_add_courier_management_columns.sql
migrations/002_add_courier_leave_requests.sql
```
