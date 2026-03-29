from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pandas as pd

from config import (
    PRODUCT_COLUMN_ALIASES,
    PRODUCT_REQUIRED_FIELDS,
    SALES_COLUMN_ALIASES,
    SALES_REQUIRED_FIELDS,
    UPLOAD_DIR,
)
from modules.cleaning_utils import (
    auto_map_columns,
    clean_string,
    empty_to_none,
    normalize_status,
    parse_date,
    parse_numeric,
)


@dataclass
class ImportValidationResult:
    is_valid: bool
    message: str
    missing_fields: List[str]


@dataclass
class PreparedImport:
    cleaned_df: pd.DataFrame
    mapping: Dict[str, Optional[str]]
    validation: ImportValidationResult


STANDARD_PRODUCT_COLUMNS = [
    'code_produit', 'nom_produit', 'cout', 'tarif', 'date_validite', 'type', 'statut', 'royalties', 'type_tva'
]
STANDARD_SALES_COLUMNS = [
    'code_produit', 'nom_produit', 'client_nom', 'client_adresse', 'client_cp', 'client_ville',
    'date_facture', 'debut_periode', 'statut', 'quantite', 'entite', 'numero_facture'
]


def save_uploaded_file(uploaded_file) -> Path:
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    path = UPLOAD_DIR / uploaded_file.name
    with open(path, 'wb') as file_obj:
        file_obj.write(uploaded_file.getbuffer())
    return path


def load_dataframe_from_file(file_path: Path) -> pd.DataFrame:
    suffix = file_path.suffix.lower()
    if suffix == '.csv':
        encodings = ['utf-8', 'latin1', 'cp1252']
        for encoding in encodings:
            try:
                return pd.read_csv(file_path, dtype=str, encoding=encoding)
            except Exception:
                continue
        raise ValueError("Impossible de lire le fichier CSV. Vérifiez son encodage.")

    if suffix in {'.xlsx', '.xlsm', '.xls'}:
        return pd.read_excel(file_path, dtype=str)

    raise ValueError('Format non pris en charge. Utilisez un fichier .xlsx ou .csv.')


def validate_mapping(mapping: Dict[str, Optional[str]], required_fields: List[str]) -> ImportValidationResult:
    missing = [field for field in required_fields if not mapping.get(field)]
    if missing:
        labels = ', '.join(missing)
        return ImportValidationResult(False, f'Colonnes indispensables manquantes : {labels}', missing)
    return ImportValidationResult(True, 'Mapping valide.', [])


def apply_mapping(df: pd.DataFrame, mapping: Dict[str, Optional[str]], standard_columns: List[str]) -> pd.DataFrame:
    output = pd.DataFrame()
    for target in standard_columns:
        source = mapping.get(target)
        output[target] = df[source] if source in df.columns else None
    return output


def prepare_products_import(df: pd.DataFrame, mapping_override: Optional[Dict[str, Optional[str]]] = None) -> PreparedImport:
    if df.empty:
        validation = ImportValidationResult(False, 'Le fichier produits est vide.', PRODUCT_REQUIRED_FIELDS)
        return PreparedImport(pd.DataFrame(columns=STANDARD_PRODUCT_COLUMNS), {}, validation)

    df = empty_to_none(df.copy())
    mapping = mapping_override or auto_map_columns(df, PRODUCT_COLUMN_ALIASES)
    validation = validate_mapping(mapping, PRODUCT_REQUIRED_FIELDS)
    if not validation.is_valid:
        return PreparedImport(pd.DataFrame(columns=STANDARD_PRODUCT_COLUMNS), mapping, validation)

    cleaned = apply_mapping(df, mapping, STANDARD_PRODUCT_COLUMNS)
    cleaned['code_produit'] = cleaned['code_produit'].apply(clean_string)
    cleaned['nom_produit'] = cleaned['nom_produit'].apply(clean_string)
    cleaned['cout'] = cleaned['cout'].apply(parse_numeric)
    cleaned['tarif'] = cleaned['tarif'].apply(parse_numeric)
    cleaned['date_validite'] = cleaned['date_validite'].apply(parse_date)
    cleaned['type'] = cleaned['type'].apply(clean_string)
    cleaned['statut'] = cleaned['statut'].apply(clean_string)
    cleaned['royalties'] = cleaned['royalties'].apply(clean_string)
    cleaned['type_tva'] = cleaned['type_tva'].apply(clean_string)
    cleaned = cleaned[cleaned['code_produit'].notna()].copy()

    return PreparedImport(cleaned, mapping, validation)


def prepare_sales_import(df: pd.DataFrame, mapping_override: Optional[Dict[str, Optional[str]]] = None) -> PreparedImport:
    if df.empty:
        validation = ImportValidationResult(False, 'Le fichier ventes est vide.', SALES_REQUIRED_FIELDS)
        return PreparedImport(pd.DataFrame(columns=STANDARD_SALES_COLUMNS), {}, validation)

    df = empty_to_none(df.copy())
    mapping = mapping_override or auto_map_columns(df, SALES_COLUMN_ALIASES)
    validation = validate_mapping(mapping, SALES_REQUIRED_FIELDS)
    if not validation.is_valid:
        return PreparedImport(pd.DataFrame(columns=STANDARD_SALES_COLUMNS), mapping, validation)

    cleaned = apply_mapping(df, mapping, STANDARD_SALES_COLUMNS)
    string_columns = ['code_produit', 'nom_produit', 'client_nom', 'client_adresse', 'client_cp', 'client_ville', 'entite', 'numero_facture']
    for col in string_columns:
        cleaned[col] = cleaned[col].apply(clean_string)

    cleaned['date_facture'] = cleaned['date_facture'].apply(parse_date)
    cleaned['debut_periode'] = cleaned['debut_periode'].apply(parse_date)
    cleaned['statut'] = cleaned['statut'].apply(normalize_status)
    cleaned['quantite'] = cleaned['quantite'].apply(parse_numeric)
    cleaned = cleaned[cleaned['code_produit'].notna()].copy()
    cleaned = cleaned[cleaned['statut'].notna()].copy()

    return PreparedImport(cleaned, mapping, validation)


def get_mapping_options(df: pd.DataFrame) -> List[str]:
    return [''] + list(df.columns)
