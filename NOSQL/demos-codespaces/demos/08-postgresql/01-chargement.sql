-- PostgreSQL « multi-modèle » : relationnel + documents JSONB + vecteurs (pgvector)
-- Lancé par : ./demo load postgres
DROP TABLE IF EXISTS produits, articles CASCADE;
CREATE EXTENSION IF NOT EXISTS vector;

-- Colonnes relationnelles pour ce qui est commun et stable, JSONB pour ce qui varie
CREATE TABLE produits (
  id        bigint PRIMARY KEY,
  nom       text NOT NULL,
  categorie text NOT NULL,
  prix      numeric(10,2) NOT NULL CHECK (prix > 0),
  attributs jsonb NOT NULL DEFAULT '{}'
);

INSERT INTO produits
SELECT i,
       c || ' n°' || i,
       c,
       round((5 + random() * 995)::numeric, 2),
       CASE c
         WHEN 'smartphone' THEN jsonb_build_object(
              'stockage_go', (ARRAY[128,256,512])[1 + i % 3],
              'os', (ARRAY['Android','iOS'])[1 + (i / 4) % 2],
              'reseau', jsonb_build_array('4G', '5G'),
              'ecran', jsonb_build_object('pouces', (ARRAY[6.1,6.4,6.7])[1 + (i / 4) % 3], 'type', 'OLED'))
              || CASE WHEN i % 1000 = 0 THEN '{"edition": "collector"}'::jsonb ELSE '{}'::jsonb END
         WHEN 'livre' THEN jsonb_build_object(
              'auteur', (ARRAY['V. Hugo','A. Camus','M. Duras','J. Verne'])[1 + i % 4],
              'pages', 90 + i % 800, 'langue', 'fr')
         WHEN 'vetement' THEN jsonb_build_object(
              'tailles', (ARRAY['["S","M"]','["S","M","L"]','["M","L","XL"]'])[1 + i % 3]::jsonb,
              'matiere', (ARRAY['coton bio','laine','lin'])[1 + i % 3])
         ELSE jsonb_build_object(
              'puissance_w', 600 + i % 1800,
              'classe_energie', (ARRAY['A','B','C','D'])[1 + i % 4],
              'garantie_ans', (ARRAY[2,3,5])[1 + i % 3])
       END
FROM generate_series(1, 200000) AS i,
     LATERAL (SELECT (ARRAY['smartphone','livre','vetement','electromenager'])[1 + i % 4] AS c) AS cat;

ANALYZE produits;

-- Recherche par similarité vectorielle (vecteurs jouets à 3 dimensions : sport, cuisine, tech)
CREATE TABLE articles (id int PRIMARY KEY, titre text, embedding vector(3));
INSERT INTO articles VALUES
  (1, 'Les meilleures chaussures de trail',        '[0.9, 0.0, 0.2]'),
  (2, 'Préparer un marathon en 12 semaines',       '[1.0, 0.1, 0.0]'),
  (3, 'Recette de la tarte Tatin',                 '[0.0, 1.0, 0.0]'),
  (4, 'Nutrition du sportif : que manger avant ?', '[0.6, 0.7, 0.0]'),
  (5, 'Comparatif des montres GPS connectées',     '[0.6, 0.0, 0.8]'),
  (6, 'Robot cuiseur : lequel choisir ?',          '[0.0, 0.7, 0.6]'),
  (7, 'Bases de données NoSQL : le guide',         '[0.0, 0.0, 1.0]');
