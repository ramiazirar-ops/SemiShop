-- SemiShop - metier_db - jeu standard (2 clients).
-- Idempotent : vide les tables, remet les identites et la sequence des references,
-- puis insere.

BEGIN;

TRUNCATE TABLE paiement, ligne_commande, commande, client RESTART IDENTITY CASCADE;
ALTER SEQUENCE commande_ref_seq RESTART WITH 1;

INSERT INTO client (id, email, nom, prenom, adresse_ligne1, code_postal, ville, pays) VALUES
    (1, 'client.un@exemple.test', 'Recette-Un', 'Cliente', '1 rue de l''Exemple', '75000', 'Ville-Exemple', 'France'),
    (2, 'client.deux@exemple.test', 'Recette-Deux', 'Client', '2 rue de l''Exemple', '75000', 'Ville-Exemple', 'France');

SELECT setval(pg_get_serial_sequence('client', 'id'), (SELECT MAX(id) FROM client));
SELECT setval('commande_ref_seq', 1, false);

COMMIT;
