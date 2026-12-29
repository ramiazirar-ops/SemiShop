
SELECT COUNT(*) AS nombre_categories_racines
FROM public.categorie
WHERE parent_id IS NULL;


SELECT COUNT(*) AS nombre_produits
FROM public.produit;

--SQL -01 : Produit associé à une catégorie existante
-- EF-BOC-02, EF-BOC-03
SELECT COUNT(*)
FROM produit p
LEFT JOIN categorie c ON c.id = p.categorie_id
WHERE c.id IS NULL;

--SQL - 02: Unicité du SKU
-- EF-BOC-02, EF-BOC-03
SELECT sku, COUNT(*)
FROM produit
GROUP BY sku
HAVING COUNT(*) > 1;


--SQL -03 / Stock valide
--EF-BOC-02, EF-BOC-03  
SELECT COUNT(*)
FROM produit
WHERE stock < 0 OR stock > 100000;


--SQL-04 / PRIX HT valide
-- EF-BOC-02, EF-BOC-03
SELECT COUNT(*)
FROM produit
WHERE prix_ht < 0.01 or prix_ht > 99999999.99;


-- SQL-05 : Vérification des grades des produits
-- Références : RG-07, EF-BOC-02, EF-BOC-03
SELECT COUNT(*) 
FROM produit 
WHERE grade NOT IN ('A', 'B', 'C') OR grade IS null

-- SQL-06 : Vérification des durées de garantie
-- Références : RG-11, EF-BOC-02, EF-BOC-03 
SELECT COUNT(*)
FROM produit
WHERE garantie_mois < 12
   OR garantie_mois > 60
   OR garantie_mois IS NULL;

-- SQL-07 : Vérification des taux de TVA
-- Références : EF-BOC-02, EF-BOC-03
SELECT COUNT(*)
FROM produit
WHERE taux_tva < 0
   OR taux_tva > 1
   OR taux_tva IS null


   
-- 1. Vérification de la structure de produit
  
SELECT column_name, data_type,
       character_maximum_length,
       numeric_precision, numeric_scale,
       is_nullable, column_default
FROM information_schema.columns
WHERE table_schema = 'public'
AND table_name = 'produit';

-- 2. Preuve de l'écart EC-01
-- Valeur par défaut de la garantie
SELECT column_default
FROM information_schema.columns
WHERE table_name = 'produit'
AND column_name = 'garantie_mois';


-- 3. Vérification des contraintes existantes
SELECT constraint_name, constraint_type
FROM information_schema.table_constraints
WHERE table_name = 'produit'
AND table_schema = 'public';

-- 4. Analyse des contraintes CHECK
SELECT constraint_name, check_clause
FROM information_schema.check_constraints
WHERE constraint_name IN (
    'produit_grade_check',
    'produit_prix_ht_check',
    'produit_stock_check'
);

-- AM-01 : Renforcer l'intégrité de la garantie
-- Base : referentiel_db
-- Proposition de migration
-- Ne pas exécuter sans validation
ALTER TABLE produit
ADD CONSTRAINT produit_garantie_mois_check
CHECK (garantie_mois BETWEEN 12 AND 60);

-- Vérification après mise en oeuvre
SELECT constraint_name, check_clause
FROM information_schema.check_constraints
WHERE constraint_name = 'produit_garantie_mois_check';
