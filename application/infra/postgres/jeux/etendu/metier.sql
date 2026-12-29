-- SemiShop - metier_db - jeu etendu (2 clients, 20 commandes).
-- Idempotent : vide les tables, remet les identites et la sequence des references,
-- puis insere.

BEGIN;

TRUNCATE TABLE paiement, ligne_commande, commande, client RESTART IDENTITY CASCADE;
ALTER SEQUENCE commande_ref_seq RESTART WITH 1;

INSERT INTO client (id, email, nom, prenom, adresse_ligne1, code_postal, ville, pays) VALUES
    (1, 'client.un@exemple.test', 'Recette-Un', 'Cliente', '1 rue de l''Exemple', '75000', 'Ville-Exemple', 'France'),
    (2, 'client.deux@exemple.test', 'Recette-Deux', 'Client', '2 rue de l''Exemple', '75000', 'Ville-Exemple', 'France');

INSERT INTO commande (id, reference, client_id, statut, montant_ht, montant_tva,
                      montant_ttc, date_creation, date_maj)
SELECT k, 'NS-' || to_char(d, 'YYYY') || '-' || lpad(k::text, 6, '0'), c, s, ht, tva, ttc, d, d
FROM (VALUES
    (1, 1, 'LIVREE', 608.00, 121.60, 729.60, (now() AT TIME ZONE 'UTC') - interval '40 days'),
    (2, 2, 'LIVREE', 399.00, 79.80, 478.80, (now() AT TIME ZONE 'UTC') - interval '38 days'),
    (3, 1, 'LIVREE', 298.00, 59.60, 357.60, (now() AT TIME ZONE 'UTC') - interval '33 days'),
    (4, 2, 'LIVREE', 818.00, 163.60, 981.60, (now() AT TIME ZONE 'UTC') - interval '30 days'),
    (5, 1, 'ANNULEE', 399.00, 79.80, 478.80, (now() AT TIME ZONE 'UTC') - interval '20 days'),
    (6, 2, 'ANNULEE', 698.00, 139.60, 837.60, (now() AT TIME ZONE 'UTC') - interval '15 days'),
    (7, 1, 'EXPEDIEE', 629.00, 125.80, 754.80, (now() AT TIME ZONE 'UTC') - interval '12 days'),
    (8, 2, 'EXPEDIEE', 717.00, 143.40, 860.40, (now() AT TIME ZONE 'UTC') - interval '11 days'),
    (9, 1, 'EXPEDIEE', 289.00, 57.80, 346.80, (now() AT TIME ZONE 'UTC') - interval '10 days'),
    (10, 2, 'PREPAREE', 479.00, 95.80, 574.80, (now() AT TIME ZONE 'UTC') - interval '7 days'),
    (11, 1, 'PREPAREE', 468.00, 93.60, 561.60, (now() AT TIME ZONE 'UTC') - interval '6 days'),
    (12, 2, 'PREPAREE', 549.00, 109.80, 658.80, (now() AT TIME ZONE 'UTC') - interval '6 days'),
    (13, 1, 'PAYEE', 177.00, 35.40, 212.40, (now() AT TIME ZONE 'UTC') - interval '4 days'),
    (14, 2, 'PAYEE', 778.00, 155.60, 933.60, (now() AT TIME ZONE 'UTC') - interval '3 days'),
    (15, 1, 'PAYEE', 329.00, 65.80, 394.80, (now() AT TIME ZONE 'UTC') - interval '3 days'),
    (16, 2, 'PAYEE', 749.00, 149.80, 898.80, (now() AT TIME ZONE 'UTC') - interval '2 days'),
    (17, 1, 'VALIDEE', 578.00, 115.60, 693.60, (now() AT TIME ZONE 'UTC') - interval '3 days'),
    (18, 2, 'VALIDEE', 128.00, 25.60, 153.60, (now() AT TIME ZONE 'UTC') - interval '1 days'),
    (19, 1, 'VALIDEE', 479.00, 95.80, 574.80, (now() AT TIME ZONE 'UTC') - interval '1 days'),
    (20, 2, 'PANIER', 59.00, 11.80, 70.80, (now() AT TIME ZONE 'UTC') - interval '2 hours')
) AS t(k, c, s, ht, tva, ttc, d);

INSERT INTO ligne_commande (commande_id, produit_id, libelle_produit, prix_unitaire_ht, quantite) VALUES
    (1, 1, 'Dell Latitude 7420 reconditionne', 549.00, 1),
    (1, 10, 'Logitech MX Master 3 reconditionnee', 59.00, 1),
    (2, 5, 'Apple iPhone 12 reconditionne', 399.00, 1),
    (3, 8, 'Dell UltraSharp U2419H reconditionne', 149.00, 2),
    (4, 4, 'Apple MacBook Air M1 reconditionne', 749.00, 1),
    (4, 11, 'Keychron K2 reconditionne', 69.00, 1),
    (5, 5, 'Apple iPhone 12 reconditionne', 399.00, 1),
    (6, 1, 'Dell Latitude 7420 reconditionne', 549.00, 1),
    (6, 8, 'Dell UltraSharp U2419H reconditionne', 149.00, 1),
    (7, 2, 'Lenovo ThinkPad T14 reconditionne', 629.00, 1),
    (8, 6, 'Samsung Galaxy S21 reconditionne', 329.00, 2),
    (8, 10, 'Logitech MX Master 3 reconditionnee', 59.00, 1),
    (9, 9, 'LG 27UK850 reconditionne', 289.00, 1),
    (10, 3, 'HP EliteBook 840 G7 reconditionne', 479.00, 1),
    (11, 5, 'Apple iPhone 12 reconditionne', 399.00, 1),
    (11, 11, 'Keychron K2 reconditionne', 69.00, 1),
    (12, 1, 'Dell Latitude 7420 reconditionne', 549.00, 1),
    (13, 10, 'Logitech MX Master 3 reconditionnee', 59.00, 3),
    (14, 2, 'Lenovo ThinkPad T14 reconditionne', 629.00, 1),
    (14, 8, 'Dell UltraSharp U2419H reconditionne', 149.00, 1),
    (15, 6, 'Samsung Galaxy S21 reconditionne', 329.00, 1),
    (16, 4, 'Apple MacBook Air M1 reconditionne', 749.00, 1),
    (17, 9, 'LG 27UK850 reconditionne', 289.00, 2),
    (18, 11, 'Keychron K2 reconditionne', 69.00, 1),
    (18, 10, 'Logitech MX Master 3 reconditionnee', 59.00, 1),
    (19, 3, 'HP EliteBook 840 G7 reconditionne', 479.00, 1),
    (20, 10, 'Logitech MX Master 3 reconditionnee', 59.00, 1);

INSERT INTO paiement (commande_id, moyen, montant_ttc, statut, date)
SELECT c.id, v.moyen, c.montant_ttc, 'ACCEPTE', c.date_creation
FROM commande c
JOIN (VALUES
    (1, 'CB'),
    (2, 'VIREMENT'),
    (3, 'CB'),
    (4, 'CB'),
    (7, 'CB'),
    (8, 'VIREMENT'),
    (9, 'CB'),
    (10, 'CB'),
    (11, 'CB'),
    (12, 'VIREMENT'),
    (13, 'CB'),
    (14, 'CB'),
    (15, 'VIREMENT'),
    (16, 'CB')
) AS v(k, moyen) ON v.k = c.id;

SELECT setval(pg_get_serial_sequence('client', 'id'), (SELECT MAX(id) FROM client));
SELECT setval(pg_get_serial_sequence('commande', 'id'), (SELECT MAX(id) FROM commande));
SELECT setval('commande_ref_seq', (SELECT MAX(id) FROM commande));

COMMIT;
