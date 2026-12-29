-- SemiShop - base referentiel_db - schema du catalogue.

CREATE TABLE categorie (
    id        BIGSERIAL    PRIMARY KEY,
    libelle   VARCHAR(120) NOT NULL,
    slug      VARCHAR(140) NOT NULL UNIQUE,
    parent_id BIGINT       REFERENCES categorie(id)
);

CREATE TABLE produit (
    id            BIGSERIAL     PRIMARY KEY,
    sku           VARCHAR(40)   NOT NULL UNIQUE,
    libelle       VARCHAR(200)  NOT NULL,
    description   TEXT,
    categorie_id  BIGINT        NOT NULL REFERENCES categorie(id),
    grade         VARCHAR(1)    NOT NULL CHECK (grade IN ('A', 'B', 'C')),
    prix_ht       NUMERIC(10,2) NOT NULL CHECK (prix_ht >= 0),
    taux_tva      NUMERIC(4,3)  NOT NULL DEFAULT 0.200,
    stock         INTEGER       NOT NULL DEFAULT 0 CHECK (stock >= 0),
    actif         BOOLEAN       NOT NULL DEFAULT TRUE,
    garantie_mois INTEGER       NOT NULL DEFAULT 12,
    date_ajout    TIMESTAMP     NOT NULL DEFAULT now(),
    image_hash    VARCHAR(64)
);

CREATE INDEX idx_produit_categorie ON produit(categorie_id);
CREATE INDEX idx_produit_grade     ON produit(grade);
CREATE INDEX idx_produit_actif     ON produit(actif);
