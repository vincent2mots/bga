-- Keyspace répliqué 3 fois dans le datacenter dc1
DROP KEYSPACE IF EXISTS iot;
CREATE KEYSPACE iot
  WITH replication = {'class': 'NetworkTopologyStrategy', 'dc1': 3};

USE iot;

-- Requête n°1 : « les mesures d'un capteur pour une journée, les plus récentes d'abord »
--   clé de partition (capteur_id, jour) : une partition par capteur et par jour (taille bornée)
--   clé de clustering ts : tri physique sur disque à l'intérieur de la partition
CREATE TABLE mesures_par_capteur (
  capteur_id  text,
  jour        date,
  ts          timestamp,
  site        text,
  temperature float,
  humidite    float,
  PRIMARY KEY ((capteur_id, jour), ts)
) WITH CLUSTERING ORDER BY (ts DESC);

-- Requête n°2 : « les alertes de surchauffe d'un site pour une journée »
--   même donnée, autre table : on modélise par REQUÊTE, on duplique sans complexe
CREATE TABLE alertes_par_site (
  site        text,
  jour        date,
  ts          timestamp,
  capteur_id  text,
  temperature float,
  PRIMARY KEY ((site, jour), ts, capteur_id)
) WITH CLUSTERING ORDER BY (ts DESC, capteur_id ASC);
