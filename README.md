# Sereo Stock App

Application locale simple pour gérer les stocks, les commandes à livrer et les livraisons à partir de deux extractions Ximi.

## Objectif

Cette première version permet de :

- importer un export produits / tarifs Ximi ;
- importer un export articles de facture Ximi ;
- consolider une base produits propre ;
- saisir les paramètres internes de stock ;
- calculer le stock actuel ;
- visualiser les commandes à livrer ;
- suivre les livraisons effectuées ;
- générer les listes de réapprovisionnement ;
- exporter les vues principales en Excel.

## Stack technique

- Python 3.11+
- Streamlit
- SQLite
- Pandas
- Openpyxl

## Structure du projet

```text
sereo_stock_app/
│
├── app.py
├── requirements.txt
├── README.md
├── config.py
│
├── data/
│   ├── uploads/
│   ├── exports/
│   └── app.db
│
├── modules/
│   ├── database.py
│   ├── models.py
│   ├── import_utils.py
│   ├── cleaning_utils.py
│   ├── stock_utils.py
│   ├── delivery_utils.py
│   ├── export_utils.py
│   └── ui_helpers.py
│
└── assets/
    └── optional_styles.css
```

## Installation

### 1. Créer un environnement Python

Sous Windows :

```bash
python -m venv .venv
.venv\Scripts\activate
```

Sous macOS / Linux :

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Installer les dépendances

```bash
pip install -r requirements.txt
```

## Lancement

```bash
streamlit run app.py
```

Ensuite, ouvrez dans votre navigateur l'adresse donnée par Streamlit.

## Utilisation conseillée

### Étape 1 : importer l'export produits

Formats acceptés : `.xlsx` et `.csv`

L'application :
- détecte automatiquement les colonnes ;
- vous laisse corriger le mapping si besoin ;
- importe les données dans `products_raw` ;
- alimente ensuite `products_master`.

### Étape 2 : importer l'export ventes

L'application :
- détecte les colonnes ;
- normalise les statuts ;
- convertit les dates et quantités ;
- charge les lignes dans `sales_raw`.

### Étape 3 : renseigner les paramètres stock

Dans la page **Paramètres stock**, vous pouvez saisir :

- stock initial ;
- stock minimum ;
- emplacement ;
- fournisseur ;
- délai d'approvisionnement ;
- quantité minimum de commande ;
- commentaire.

### Étape 4 : exploiter les vues

- **Stock actuel** : calcul automatique selon les lignes `Envoyée`
- **Commandes à livrer** : lignes au statut `Validée`
- **Livraisons effectuées** : lignes au statut `Envoyée`
- **Réapprovisionnement** : produits sous stock mini

## Règles métier intégrées

- `Brouillon` : ne décrémente pas le stock
- `Validée` : apparaît dans les commandes à livrer
- `Envoyée` : décrémente le stock

Formule :

```text
stock_actuel = stock_initial - somme(quantités au statut Envoyée)
```

## Base de données

La base SQLite `data/app.db` est créée automatiquement au premier lancement.

Tables créées :

- `import_history`
- `products_raw`
- `sales_raw`
- `products_master`
- `product_settings`

## Évolutions prévues plus tard

Le projet est structuré pour pouvoir ajouter ensuite :

- optimisation de tournées ;
- gestion multi-sites ;
- préparation de picking ;
- historique détaillé par produit ;
- règles d'approvisionnement plus avancées.

## Points d'attention

- les colonnes secondaires peuvent manquer ;
- les colonnes indispensables côté ventes sont : `code_produit`, `nom_produit`, `statut`, `quantite`, `date_facture` ;
- pour les produits, seule la présence de `code_produit` est indispensable ;
- en cas d'import successif, les historiques sont conservés.

## Idée d'amélioration rapide

La prochaine étape utile serait d'ajouter un bouton :

- **"Marquer comme livrée"**

pour pouvoir piloter les tournées directement dans l'outil.
