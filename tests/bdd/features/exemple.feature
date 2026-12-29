# language: fr
Fonctionnalité: Catalogue public (exemple de branchement)

  Scénario: Le catalogue renvoie une liste de produits
    Soit l'application joignable
    Quand je demande la premiere page du catalogue
    Alors la reponse a le statut 200
    Et la reponse contient une liste de produits
