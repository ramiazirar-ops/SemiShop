SELECT COUNT(*)
FROM commande co
RIGHT JOIN client cl ON cl.id = co.client_id
WHERE cl.id IS NULL;

SELECT COUNT(*)
FROM ligne_commande
WHERE quantite > 0;

SELECT COUNT(*)
FROM commande;


-- SQL-08 : Cohérence des montants des commandes
-- Référence : RG-02
SELECT COUNT(*)
FROM commande
WHERE montant_ttc <> montant_ht + montant_tva;

-- 2. Vérification de la structure de la table commande

SELECT column_name, data_type,
       character_maximum_length,
       numeric_precision, numeric_scale,
       is_nullable, column_default
FROM information_schema.columns
WHERE table_schema = 'public'
AND table_name = 'commande';

-- 3. Preuve de l'écart EC-02
-- Valeur par défaut de date_maj
SELECT column_default
FROM information_schema.columns
WHERE table_name = 'commande'
AND column_name = 'date_maj';


-- 4. Vérification des contraintes de commande
SELECT constraint_name, constraint_type
FROM information_schema.table_constraints
WHERE table_name = 'commande'
AND table_schema = 'public';

-- 5. Vérification de la structure de ligne_commande
SELECT column_name, data_type,
       character_maximum_length,
       numeric_precision, numeric_scale,
       is_nullable, column_default
FROM information_schema.columns
WHERE table_name = 'ligne_commande'
AND table_schema = 'public';

-- 6. Vérification des contraintes de ligne_commande
SELECT constraint_name, constraint_type
FROM information_schema.table_constraints
WHERE table_name = 'ligne_commande'
AND table_schema = 'public';

-- 7. Vérification de la contrainte sur les statuts
SELECT check_clause
FROM information_schema.check_constraints
WHERE constraint_name = 'commande_statut_check';

-- 1. Inventaire des tables
-- FA-08 : absence de table d'historisation des statuts
SELECT table_name
FROM information_schema.tables
WHERE table_schema = 'public'
ORDER BY table_name;

