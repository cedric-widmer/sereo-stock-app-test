from __future__ import annotations

from typing import Dict, Iterable, Optional

import pandas as pd
import streamlit as st


FR_LABELS = {
    'code_produit': 'Code produit',
    'nom_produit': 'Nom produit',
    'cout': 'Coût',
    'tarif': 'Tarif',
    'date_validite': 'Début validité',
    'type': 'Type',
    'statut': 'Statut',
    'royalties': 'Royalties',
    'type_tva': 'Type TVA',
    'client_nom': 'Client',
    'client_adresse': 'Adresse',
    'client_cp': 'Code postal',
    'client_ville': 'Ville',
    'date_facture': 'Date',
    'debut_periode': 'Début de période',
    'quantite': 'Quantité',
    'entite': 'Entité',
    'numero_facture': 'N° facture',
    'stock_initial': 'Stock initial',
    'stock_minimum': 'Stock minimum',
    'stock_actuel': 'Stock actuel',
    'quantite_envoyee': 'Qté envoyée',
    'alerte': 'Alerte',
    'emplacement': 'Emplacement',
    'fournisseur': 'Fournisseur',
    'delai_appro_jours': 'Délai appro (j)',
    'quantite_mini_commande': 'Qté mini commande',
    'commentaire': 'Commentaire',
    'quantite_a_recommander': 'Qté à recommander',
}


def rename_for_display(df: pd.DataFrame) -> pd.DataFrame:
    renamed = df.copy()
    renamed.columns = [FR_LABELS.get(col, col) for col in renamed.columns]
    return renamed


def styled_stock_dataframe(df: pd.DataFrame):
    def highlight(row):
        if row.get('alerte') == 'Alerte':
            return ['background-color: #ffe5e5'] * len(row)
        return [''] * len(row)

    return df.style.apply(highlight, axis=1)


def show_import_mapping_editor(mapping_key: str, expected_fields: Iterable[str], available_columns: Iterable[str], defaults: Dict[str, Optional[str]]):
    updated = {}
    options = [''] + list(available_columns)
    for field in expected_fields:
        updated[field] = st.selectbox(
            f'Colonne pour {FR_LABELS.get(field, field)}',
            options=options,
            index=options.index(defaults.get(field)) if defaults.get(field) in options else 0,
            key=f'{mapping_key}_{field}',
        ) or None
    return updated


def download_file_button(file_path, label: str):
    with open(file_path, 'rb') as file_obj:
        st.download_button(label=label, data=file_obj.read(), file_name=file_path.name)
