// Jeu de données MongoDB : catalogue e-commerce hétérogène + clients + commandes.
// Lancé par : ./demo load mongo
db = db.getSiblingDB("boutique");
db.dropDatabase();

// Générateur pseudo-aléatoire déterministe (mêmes données à chaque chargement)
let graine = 42;
const alea = () => (graine = (graine * 1103515245 + 12345) % 2147483648) / 2147483648;
const choix = (t) => t[Math.floor(alea() * t.length)];
const entre = (min, max) => Math.round(min + alea() * (max - min));

const marques = {
  smartphone: ["Pomme", "Samsong", "Xiaomo", "Fairfone"],
  livre: ["Gallimard", "Actes Sud", "Folio", "Eyrolles", "Dunod"],
  vetement: ["Petit Bateau", "Le Slip Français", "Armor Lux", "Patagonie"],
  electromenager: ["Seb", "Moulinex", "Krups", "Delonghi", "Smeg"],
};
const prenoms = ["Alice", "Bruno", "Chloé", "David", "Emma", "Farid", "Gaëlle", "Hugo", "Inès", "Jules"];
const commentaires = ["Très bon produit", "Conforme à la description", "Déçu par la qualité",
  "Livraison rapide", "Excellent rapport qualité/prix", "Je recommande", "Moyen"];

function avis() {
  return Array.from({ length: entre(0, 6) }, () => ({
    auteur: choix(prenoms), note: entre(1, 5), commentaire: choix(commentaires),
    date: new Date(2025, entre(0, 11), entre(1, 28)),
  }));
}

// Chaque catégorie a SES attributs : impossible à faire proprement dans une seule table SQL
const fabriques = {
  smartphone: (i) => ({ ecran_pouces: choix([6.1, 6.4, 6.7]), stockage_go: choix([128, 256, 512]),
    os: choix(["Android", "iOS"]), reseau: ["4G", "5G"], couleurs: ["noir", "blanc", choix(["bleu", "vert", "rose"])] }),
  livre: (i) => ({ auteur: choix(["V. Hugo", "A. Camus", "M. Duras", "J. Verne", "S. de Beauvoir"]),
    isbn: "978-2-07-" + String(100000 + i).slice(-6), pages: entre(90, 900), langue: "fr" }),
  vetement: (i) => ({ tailles: ["S", "M", "L", "XL"].slice(0, entre(2, 4)), matiere: choix(["coton bio", "laine", "lin", "polyester recyclé"]),
    entretien: { lavage_max: choix([30, 40]), seche_linge: alea() > 0.5 } }),
  electromenager: (i) => ({ puissance_w: entre(600, 2400), classe_energie: choix(["A", "B", "C", "D"]),
    garantie_ans: choix([2, 3, 5]), dimensions_cm: { h: entre(20, 90), l: entre(15, 60), p: entre(15, 60) } }),
};

const N = 20000;
let lot = [];
for (let i = 1; i <= N; i++) {
  const categorie = choix(Object.keys(fabriques));
  lot.push({
    _id: i, sku: `SKU-${String(i).padStart(6, "0")}`, categorie,
    nom: `${categorie} ${choix(marques[categorie])} n°${i}`,
    marque: choix(marques[categorie]), prix: Math.round((5 + alea() * 995) * 100) / 100,
    stock: entre(0, 500), date_ajout: new Date(2024, entre(0, 23), entre(1, 28)),
    ...fabriques[categorie](i), avis: avis(),
  });
  if (lot.length === 2000) { db.produits.insertMany(lot); lot = []; }
}
if (lot.length) db.produits.insertMany(lot);

// Clients et commandes : modèle « par référence » pour illustrer $lookup
db.clients.insertMany(Array.from({ length: 1000 }, (_, k) => ({
  _id: k + 1, prenom: choix(prenoms), ville: choix(["Paris", "Lyon", "Lille", "Nantes", "Bordeaux"]),
  fidelite: choix(["bronze", "argent", "or"]) })));

lot = [];
for (let c = 1; c <= 5000; c++) {
  const lignes = Array.from({ length: entre(1, 4) }, () => {
    const pid = entre(1, N);
    return { produit_id: pid, quantite: entre(1, 3) };
  });
  lot.push({ _id: c, client_id: entre(1, 1000), date: new Date(2025, entre(0, 11), entre(1, 28)),
    statut: choix(["payée", "expédiée", "livrée", "annulée"]), lignes });
}
db.commandes.insertMany(lot);

print(`Chargé : ${db.produits.countDocuments()} produits, ${db.clients.countDocuments()} clients, ${db.commandes.countDocuments()} commandes`);
