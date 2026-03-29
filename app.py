from __future__ import annotations

from pathlib import Path

import pandas as pd
import streamlit as st

from config import APP_ICON, APP_TITLE, ASSETS_DIR, PRODUCT_COLUMN_ALIASES, SALES_COLUMN_ALIASES
from modules.database import fetch_dataframe, init_db, insert_dataframe, log_import
from modules.delivery_utils import filter_deliveries, get_deliveries_view
from modules.export_utils import export_dataframe_to_excel
from modules.import_utils import (
    STANDARD_PRODUCT_COLUMNS,
    STANDARD_SALES_COLUMNS,
    load_dataframe_from_file,
    prepare_products_import,
    prepare_sales_import,
    save_uploaded_file,
)
from modules.stock_utils import (
    consolidate_products_master,
    get_products_master,
    get_reorder_view,
    get_stock_view,
    save_product_settings,
)
from modules.ui_helpers import download_file_button, rename_for_display, show_import_mapping_editor, styled_stock_dataframe

st.set_page_config(page_title=APP_TITLE, page_icon=APP_ICON, layout='wide')
init_db()

css_path = ASSETS_DIR / 'optional_styles.css'
if css_path.exists():
    st.markdown(f'<style>{css_path.read_text(encoding="utf-8")}</style>', unsafe_allow_html=True)


def get_dashboard_metrics():
    products_count = fetch_dataframe("SELECT COUNT(*) as n FROM products_master WHERE active = 1").iloc[0]['n']
    sales_count = fetch_dataframe("SELECT COUNT(*) as n FROM sales_raw").iloc[0]['n']
    deliveries_to_do = fetch_dataframe("SELECT COUNT(*) as n FROM sales_raw WHERE statut = 'Validée'").iloc[0]['n']
    under_min = len(get_reorder_view())
    last_import = fetch_dataframe("SELECT MAX(imported_at) as dt FROM import_history")
    last_import_value = last_import.iloc[0]['dt'] if not last_import.empty else None
    return products_count, sales_count, deliveries_to_do, under_min, last_import_value


def page_dashboard():
    st.title(APP_TITLE)
    st.caption("Vue d'ensemble de l'outil")
    products_count, sales_count, deliveries_to_do, under_min, last_import_value = get_dashboard_metrics()
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric('Produits actifs', int(products_count))
    c2.metric('Lignes de ventes', int(sales_count))
    c3.metric('Commandes à livrer', int(deliveries_to_do))
    c4.metric('Sous stock mini', int(under_min))
    c5.metric('Dernier import', last_import_value or 'Aucun')

    st.subheader('Produits sous stock mini')
    reorder_df = get_reorder_view()
    st.dataframe(rename_for_display(reorder_df), use_container_width=True, hide_index=True)


def process_import(uploaded_file, file_type: str):
    file_path = save_uploaded_file(uploaded_file)
    source_df = load_dataframe_from_file(file_path)

    if file_type == 'products':
        default_mapping = {k: v for k, v in prepare_products_import(source_df).mapping.items() if k in PRODUCT_COLUMN_ALIASES}
        with st.expander('Mapping des colonnes produits', expanded=True):
            user_mapping = show_import_mapping_editor('products_mapping', PRODUCT_COLUMN_ALIASES.keys(), source_df.columns, default_mapping)
        prepared = prepare_products_import(source_df, user_mapping)
        preview_cols = [col for col in STANDARD_PRODUCT_COLUMNS if col in prepared.cleaned_df.columns]
    else:
        default_mapping = {k: v for k, v in prepare_sales_import(source_df).mapping.items() if k in SALES_COLUMN_ALIASES}
        with st.expander('Mapping des colonnes ventes', expanded=True):
            user_mapping = show_import_mapping_editor('sales_mapping', SALES_COLUMN_ALIASES.keys(), source_df.columns, default_mapping)
        prepared = prepare_sales_import(source_df, user_mapping)
        preview_cols = [col for col in STANDARD_SALES_COLUMNS if col in prepared.cleaned_df.columns]

    st.write('Aperçu du fichier nettoyé')
    st.dataframe(rename_for_display(prepared.cleaned_df[preview_cols].head(20)), use_container_width=True, hide_index=True)

    if not prepared.validation.is_valid:
        st.error(prepared.validation.message)
        return

    if st.button(f'Importer le fichier {uploaded_file.name}', type='primary', key=f'import_{file_type}_{uploaded_file.name}'):
        batch_id = log_import(file_type, uploaded_file.name, len(prepared.cleaned_df), 'SUCCESS', 'Import réalisé')
        prepared.cleaned_df = prepared.cleaned_df.copy()
        prepared.cleaned_df['import_batch_id'] = batch_id
        prepared.cleaned_df['imported_at'] = pd.Timestamp.now().isoformat(timespec='seconds')

        target_table = 'products_raw' if file_type == 'products' else 'sales_raw'
        ordered_cols = ['import_batch_id'] + [c for c in prepared.cleaned_df.columns if c != 'import_batch_id']
        insert_dataframe(target_table, prepared.cleaned_df[ordered_cols])

        if file_type == 'products':
            consolidate_products_master()
        st.success('Import terminé avec succès.')
        st.rerun()


def page_imports():
    st.title('Import des fichiers')
    st.info("Importez d'abord l'export produits, puis l'export ventes.")

    tab1, tab2 = st.tabs(['Export produits', 'Export ventes'])
    with tab1:
        uploaded_products = st.file_uploader('Choisir le fichier produits (.xlsx ou .csv)', type=['xlsx', 'csv'], key='products_file')
        if uploaded_products:
            process_import(uploaded_products, 'products')

    with tab2:
        uploaded_sales = st.file_uploader('Choisir le fichier ventes (.xlsx ou .csv)', type=['xlsx', 'csv'], key='sales_file')
        if uploaded_sales:
            process_import(uploaded_sales, 'sales')


def page_products():
    st.title('Produits')
    df = get_products_master()
    st.dataframe(rename_for_display(df[['code_produit', 'nom_produit', 'cout', 'tarif', 'type', 'statut']]), use_container_width=True, hide_index=True)


def page_stock_settings():
    st.title('Paramètres stock')
    df = get_products_master()[[
        'code_produit', 'nom_produit', 'stock_initial', 'stock_minimum', 'emplacement',
        'fournisseur', 'delai_appro_jours', 'quantite_mini_commande', 'commentaire'
    ]]
    edited = st.data_editor(
        rename_for_display(df),
        use_container_width=True,
        hide_index=True,
        num_rows='fixed',
        key='stock_settings_editor',
    )

    reverse_labels = {v: k for k, v in {
        'code_produit': 'Code produit', 'nom_produit': 'Nom produit', 'stock_initial': 'Stock initial',
        'stock_minimum': 'Stock minimum', 'emplacement': 'Emplacement', 'fournisseur': 'Fournisseur',
        'delai_appro_jours': 'Délai appro (j)', 'quantite_mini_commande': 'Qté mini commande', 'commentaire': 'Commentaire'
    }.items()}
    normalized = edited.rename(columns=reverse_labels)
    normalized = normalized[[
        'code_produit', 'stock_initial', 'stock_minimum', 'emplacement',
        'fournisseur', 'delai_appro_jours', 'quantite_mini_commande', 'commentaire'
    ]]

    if st.button('Enregistrer les paramètres stock', type='primary'):
        save_product_settings(normalized)
        st.success('Paramètres enregistrés.')
        st.rerun()


def page_current_stock():
    st.title('Stock actuel')
    df = get_stock_view()
    display_df = rename_for_display(df[['code_produit', 'nom_produit', 'stock_initial', 'quantite_envoyee', 'stock_actuel', 'stock_minimum', 'alerte', 'emplacement']])
    st.dataframe(styled_stock_dataframe(df[['code_produit', 'nom_produit', 'stock_initial', 'quantite_envoyee', 'stock_actuel', 'stock_minimum', 'alerte', 'emplacement']]), use_container_width=True, hide_index=True)

    export_path = export_dataframe_to_excel(display_df, 'stock_actuel')
    download_file_button(export_path, 'Télécharger Excel stock actuel')


def render_deliveries_page(title: str, status: str, export_name: str):
    st.title(title)
    df = get_deliveries_view(status)

    col1, col2, col3, col4 = st.columns(4)
    date_from = col1.date_input('Date début', value=None, format='DD/MM/YYYY')
    date_to = col2.date_input('Date fin', value=None, format='DD/MM/YYYY')
    client = col3.text_input('Client contient')
    entites = ['Toutes'] + sorted([e for e in df['entite'].dropna().unique().tolist()]) if not df.empty else ['Toutes']
    entite = col4.selectbox('Entité', options=entites)
    commune = st.text_input('Commune contient')

    filtered = filter_deliveries(
        df,
        date_from=date_from.isoformat() if date_from else None,
        date_to=date_to.isoformat() if date_to else None,
        client=client,
        commune=commune,
        entite=entite,
    )
    display = rename_for_display(filtered)
    st.dataframe(display, use_container_width=True, hide_index=True)

    export_path = export_dataframe_to_excel(display, export_name)
    download_file_button(export_path, f'Télécharger Excel - {title}')


def page_reorder():
    st.title('Réapprovisionnement')
    df = get_reorder_view()
    display = rename_for_display(df)
    st.dataframe(display, use_container_width=True, hide_index=True)
    export_path = export_dataframe_to_excel(display, 'reapprovisionnement')
    download_file_button(export_path, 'Télécharger Excel réapprovisionnement')


def page_import_history():
    st.title('Historique des imports')
    df = fetch_dataframe('SELECT * FROM import_history ORDER BY imported_at DESC')
    st.dataframe(df, use_container_width=True, hide_index=True)


PAGES = {
    'Tableau de bord': page_dashboard,
    'Import des fichiers': page_imports,
    'Produits': page_products,
    'Paramètres stock': page_stock_settings,
    'Stock actuel': page_current_stock,
    'Commandes à livrer': lambda: render_deliveries_page('Commandes à livrer', 'Validée', 'commandes_a_livrer'),
    'Livraisons effectuées': lambda: render_deliveries_page('Livraisons effectuées', 'Envoyée', 'livraisons_effectuees'),
    'Réapprovisionnement': page_reorder,
    'Historique des imports': page_import_history,
}

st.sidebar.title('Menu')
page_name = st.sidebar.radio('Aller à', list(PAGES.keys()))
PAGES[page_name]()
