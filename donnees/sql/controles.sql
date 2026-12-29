-- Exemple de requete de controle, a rejouer sur la base du catalogue
-- (referentiel_db, voir la fiche d'environnement de recette pour ouvrir
-- une session SQL en lecture). Elle compte les produits par grade.
-- Adaptez-la, ajoutez les votres.
SELECT grade, COUNT(*) AS nb_produits
FROM produit
GROUP BY grade
ORDER BY grade;
