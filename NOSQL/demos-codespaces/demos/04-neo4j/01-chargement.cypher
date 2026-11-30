// Graphe de démo : clients, identifiants partagés (fraude), achats, parrainages.
// Lancé par : ./demo load neo4j

MATCH (n) DETACH DELETE n;

CREATE CONSTRAINT client_id IF NOT EXISTS FOR (c:Client) REQUIRE c.id IS UNIQUE;
CREATE CONSTRAINT tel_num IF NOT EXISTS FOR (t:Telephone) REQUIRE t.numero IS UNIQUE;
CREATE CONSTRAINT adr_lib IF NOT EXISTS FOR (a:Adresse) REQUIRE a.libelle IS UNIQUE;
CREATE CONSTRAINT app_id IF NOT EXISTS FOR (d:Appareil) REQUIRE d.id IS UNIQUE;
CREATE CONSTRAINT com_id IF NOT EXISTS FOR (m:Commercant) REQUIRE m.id IS UNIQUE;

// 1 000 clients
UNWIND range(1, 1000) AS i
CREATE (:Client {id: i, nom: 'Client ' + i,
  ville: ['Paris', 'Lyon', 'Lille', 'Nantes', 'Bordeaux'][i % 5],
  inscription: date('2024-01-01') + duration({days: (i * 37) % 700})});

// 50 commerçants (le n°50 est la boutique utilisée par les fraudeurs)
UNWIND range(1, 50) AS k
CREATE (:Commercant {id: k,
  nom: CASE k WHEN 50 THEN 'Boutique Express' ELSE 'Commerçant ' + k END,
  categorie: ['Mode', 'High-tech', 'Alimentation', 'Maison', 'Loisirs'][k % 5]});

// Téléphones : un par client, sauf l'anneau A (clients 1-6) qui partage le même
// et l'anneau C (clients 13-15) qui partage un autre numéro
MATCH (c:Client)
WITH c, CASE
  WHEN c.id <= 6 THEN '06 00 00 00 01'
  WHEN 13 <= c.id <= 15 THEN '06 99 99 99 99'
  ELSE '06 ' + right('00000000' + toString(10000000 + c.id * 7919), 8) END AS numero
MERGE (t:Telephone {numero: numero})
CREATE (c)-[:A_TELEPHONE]->(t);

// Adresses : unique par client, sauf l'anneau B (7-12), l'anneau C (15-18)
// et des foyers légitimes de 2 personnes (clients 100-199)
MATCH (c:Client)
WITH c, CASE
  WHEN 7 <= c.id <= 12 THEN '12 rue des Lilas, Lille'
  WHEN 15 <= c.id <= 18 THEN '3 impasse du Port, Nantes'
  WHEN 100 <= c.id <= 199 THEN toString(c.id - c.id % 2) + ' avenue de la République, ' + c.ville
  ELSE toString(c.id) + ' rue Principale, ' + c.ville END AS libelle
MERGE (a:Adresse {libelle: libelle})
CREATE (c)-[:HABITE]->(a);

// Appareils : un par client, sauf l'anneau C (16-18) qui utilise le même terminal
// et le client 6 (anneau A) qui utilise aussi ce terminal -> les anneaux A et C sont liés
MATCH (c:Client)
WITH c, CASE WHEN c.id IN [6, 16, 17, 18] THEN 'DEV-SUSPECT' ELSE 'DEV-' + c.id END AS dev
MERGE (d:Appareil {id: dev})
CREATE (c)-[:UTILISE]->(d);

// Achats : 4 commerçants par client (+ la Boutique Express pour les clients des anneaux)
MATCH (c:Client)
UNWIND range(1, 4) AS k
MATCH (m:Commercant {id: (c.id * 7 + k * 13) % 49 + 1})
CREATE (c)-[:ACHETE {montant: toFloat((c.id * k) % 180 + 20), date: date('2025-01-01') + duration({days: (c.id * k) % 330})}]->(m);

MATCH (c:Client) WHERE c.id <= 18
MATCH (m:Commercant {id: 50})
CREATE (c)-[:ACHETE {montant: 950.0 + c.id, date: date('2025-11-28')}]->(m);

// Parrainages : le parrain du client i est le client floor(sqrt(i)) -> quelques « influenceurs »
MATCH (c:Client) WHERE c.id > 1
MATCH (p:Client {id: toInteger(floor(sqrt(c.id)))}) WHERE p.id <> c.id
CREATE (p)-[:A_PARRAINE]->(c);

MATCH (n) RETURN labels(n)[0] AS type, count(*) AS nombre ORDER BY nombre DESC;
