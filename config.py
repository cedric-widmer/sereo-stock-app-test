from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / 'data'
UPLOAD_DIR = DATA_DIR / 'uploads'
EXPORT_DIR = DATA_DIR / 'exports'
DB_PATH = DATA_DIR / 'app.db'
ASSETS_DIR = BASE_DIR / 'assets'

APP_TITLE = 'Sereo - Stocks et tournées'
APP_ICON = '📦'

DATE_FORMATS = ['%d/%m/%Y', '%Y-%m-%d', '%d-%m-%Y', '%d/%m/%y']

PRODUCT_REQUIRED_FIELDS = ['code_produit']
SALES_REQUIRED_FIELDS = ['code_produit', 'nom_produit', 'statut', 'quantite', 'date_facture']

PRODUCT_COLUMN_ALIASES = {
    'code_produit': [
        'code produit', 'code_produit', 'code', 'ref', 'reference', 'référence', 'article code'
    ],
    'nom_produit': [
        'nom produit', 'nom_produit', 'libelle', 'libellé', 'designation', 'désignation', 'produit'
    ],
    'cout': ['cout', 'coût', 'prix achat', 'prix_achat', 'cout unitaire'],
    'tarif': ['tarif', 'prix vente', 'prix_vente', 'tarif vente', 'pv'],
    'date_validite': ['debut de validite', 'début de validité', 'date validite', 'date_validite'],
    'type': ['type', 'famille', 'categorie', 'catégorie'],
    'statut': ['statut', 'status'],
    'royalties': ['soumis a royalties', 'soumis à royalties', 'royalties'],
    'type_tva': ['type de tva', 'tva', 'type_tva'],
}

SALES_COLUMN_ALIASES = {
    'code_produit': ['code produit', 'code_produit', 'code', 'ref', 'reference', 'référence'],
    'nom_produit': ['nom produit', 'nom_produit', 'libelle', 'libellé', 'designation', 'désignation', 'produit'],
    'client_nom': ['nom client', 'client', 'client_nom', 'nom du client'],
    'client_adresse': ['adresse', 'client adresse', 'adresse client', 'client_adresse'],
    'client_cp': ['code postal', 'cp', 'client cp', 'client_cp'],
    'client_ville': ['ville', 'commune', 'client ville', 'client_ville'],
    'date_facture': ['date', 'date facture', 'date_facture'],
    'debut_periode': ['debut de periode', 'début de période', 'debut_periode'],
    'statut': ['statut', 'status'],
    'quantite': ['quantite', 'quantité', 'qte', 'qté'],
    'entite': ['entite', 'entité', 'agence', 'code agence', 'site'],
    'numero_facture': ['numero facture', 'num facture', 'n facture', 'facture', 'numero_facture'],
}

STATUS_CANONICAL = {
    'brouillon': 'Brouillon',
    'validée': 'Validée',
    'validee': 'Validée',
    'validee': 'Validée',
    'validé': 'Validée',
    'valide': 'Validée',
    'envoyée': 'Envoyée',
    'envoyee': 'Envoyée',
    'envoye': 'Envoyée',
    'expediee': 'Envoyée',
    'expédiée': 'Envoyée',
    'livree': 'Envoyée',
    'livrée': 'Envoyée',
}

DEFAULT_EXPORT_FILENAME_PREFIX = 'sereo_export'
