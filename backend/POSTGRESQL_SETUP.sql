-- Executez ces commandes dans pgAdmin > Query Tool, connecte a la base postgres.
-- La commande CREATE DATABASE doit etre executee hors d'une transaction explicite.

CREATE ROLE mz_user
WITH LOGIN
PASSWORD 'MzLogistic2026Db';

CREATE DATABASE mz_logistic
WITH OWNER = mz_user
ENCODING = 'UTF8';

-- Si le role existe deja, utilisez plutot :
-- ALTER ROLE mz_user WITH LOGIN PASSWORD 'MzLogistic2026Db';
