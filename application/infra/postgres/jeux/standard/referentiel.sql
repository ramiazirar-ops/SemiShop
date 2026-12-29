-- SemiShop - referentiel_db - jeu standard (12 references).
-- Idempotent : vide les tables, remet les identites a 1, puis insere.

BEGIN;

TRUNCATE TABLE produit, categorie RESTART IDENTITY CASCADE;

INSERT INTO categorie (libelle, slug, parent_id) VALUES
    ('Ordinateurs portables', 'laptops', NULL),
    ('Smartphones', 'smartphones', NULL),
    ('Ecrans', 'ecrans', NULL),
    ('Peripheriques', 'peripheriques', NULL);

INSERT INTO produit (sku, libelle, description, categorie_id, grade, prix_ht, taux_tva,
                     stock, actif, garantie_mois, image_hash) VALUES
    ('NS-LAP-0001', 'Dell Latitude 7420 reconditionne', 'Ultraportable 14 pouces, Core i5 11e gen, 16 Go RAM, SSD 256 Go.', 1, 'A', 549.00, 0.200, 5, TRUE, 24, '6efda4fc2043a6ba'),
    ('NS-LAP-0002', 'Lenovo ThinkPad T14 reconditionne', 'Chassis pro 14 pouces, Core i7 10e gen, 16 Go RAM, SSD 512 Go.', 1, 'B', 629.00, 0.200, 8, TRUE, 12, 'e4eb5dd489fe77f2'),
    ('NS-LAP-0003', 'HP EliteBook 840 G7 reconditionne', 'Portable 14 pouces, Core i5 10e gen, 8 Go RAM, SSD 256 Go.', 1, 'B', 479.00, 0.200, 3, TRUE, 12, '6efda4fc2043a6ba'),
    ('NS-LAP-0004', 'Apple MacBook Air M1 reconditionne', 'MacBook Air 13 pouces, puce M1, 8 Go RAM, SSD 256 Go.', 1, 'A', 749.00, 0.200, 4, TRUE, 24, 'e4eb5dd489fe77f2'),
    ('NS-PHO-0001', 'Apple iPhone 12 reconditionne', 'iPhone 12 64 Go, ecran OLED 6.1 pouces, double capteur.', 2, 'A', 399.00, 0.200, 10, TRUE, 24, '5796e2a86edce069'),
    ('NS-PHO-0002', 'Samsung Galaxy S21 reconditionne', 'Galaxy S21 128 Go, ecran AMOLED 6.2 pouces.', 2, 'B', 329.00, 0.200, 6, TRUE, 12, '5796e2a86edce069'),
    ('NS-PHO-0003', 'Google Pixel 6 reconditionne', 'Pixel 6 128 Go, puce Tensor, ecran 6.4 pouces.', 2, 'C', 269.00, 0.200, 0, TRUE, 12, '5796e2a86edce069'),
    ('NS-ECR-0001', 'Dell UltraSharp U2419H reconditionne', 'Ecran IPS 24 pouces Full HD, bordures fines.', 3, 'B', 149.00, 0.200, 7, TRUE, 12, 'd4effaef3798c9c4'),
    ('NS-ECR-0002', 'LG 27UK850 reconditionne', 'Ecran IPS 27 pouces 4K UHD, USB-C, HDR10.', 3, 'A', 289.00, 0.200, 2, TRUE, 12, 'd4effaef3798c9c4'),
    ('NS-PER-0001', 'Logitech MX Master 3 reconditionnee', 'Souris sans fil ergonomique, molette MagSpeed.', 4, 'B', 59.00, 0.200, 15, TRUE, 12, '3155b56fd25eb363'),
    ('NS-PER-0002', 'Keychron K2 reconditionne', 'Clavier mecanique compact 75 pourcent, sans fil.', 4, 'A', 69.00, 0.200, 9, TRUE, 12, 'cf27ca2be9c77c1b'),
    ('NS-PER-0003', 'Dell Dock WD19 reconditionne', 'Station d''accueil USB-C 130 W, sortie double 4K.', 4, 'C', 89.00, 0.200, 4, FALSE, 12, '3155b56fd25eb363');

COMMIT;
