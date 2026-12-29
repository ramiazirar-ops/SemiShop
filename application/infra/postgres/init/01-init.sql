-- SemiShop - initialisation de PostgreSQL.
-- Cree les deux bases applicatives au premier demarrage du conteneur, quand le
-- volume de donnees est vide. Chaque service applique ensuite son schema au
-- demarrage (voir infra/postgres/migrations).
--
-- Le conteneur cree deja la base par defaut portant le nom de POSTGRES_USER ;
-- les bases ci-dessous appartiennent a ce meme utilisateur.

CREATE DATABASE referentiel_db;
CREATE DATABASE metier_db;

GRANT ALL PRIVILEGES ON DATABASE referentiel_db TO CURRENT_USER;
GRANT ALL PRIVILEGES ON DATABASE metier_db TO CURRENT_USER;
