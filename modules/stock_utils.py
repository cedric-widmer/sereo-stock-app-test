from __future__ import annotations

from datetime import datetime

import pandas as pd

from modules.database import execute, fetch_dataframe, get_connection


def consolidate_products_master() -> int:
    latest_products = fetch_dataframe(
        """
        SELECT code_produit, nom_produit, cout, tarif, type, statut, type_tva
        FROM products_raw
        WHERE code_produit IS NOT NULL
        ORDER BY id DESC
        """
    )
    if latest_products.empty:
        return 0

    latest_products = latest_products.drop_duplicates(subset=['code_produit'], keep='first').copy()
    latest_products['updated_at'] = datetime.now().isoformat(timespec='seconds')
    latest_products['active'] = 1

    with get_connection() as conn:
        for row in latest_products.to_dict(orient='records'):
            conn.execute(
                """
                INSERT INTO products_master (code_produit, nom_produit, cout, tarif, type, statut, type_tva, active, updated_at)
                VALUES (:code_produit, :nom_produit, :cout, :tarif, :type, :statut, :type_tva, :active, :updated_at)
                ON CONFLICT(code_produit) DO UPDATE SET
                    nom_produit = excluded.nom_produit,
                    cout = excluded.cout,
                    tarif = excluded.tarif,
                    type = excluded.type,
                    statut = excluded.statut,
                    type_tva = excluded.type_tva,
                    active = excluded.active,
                    updated_at = excluded.updated_at
                """,
                row,
            )
            conn.execute(
                """
                INSERT OR IGNORE INTO product_settings (code_produit, stock_initial, stock_minimum, delai_appro_jours, quantite_mini_commande, updated_at)
                VALUES (?, 0, 0, 0, 0, ?)
                """,
                (row['code_produit'], row['updated_at']),
            )
    return len(latest_products)


def get_products_master() -> pd.DataFrame:
    return fetch_dataframe(
        """
        SELECT pm.code_produit, pm.nom_produit, pm.cout, pm.tarif, pm.type, pm.statut, pm.type_tva, pm.active,
               ps.stock_initial, ps.stock_minimum, ps.emplacement, ps.fournisseur,
               ps.delai_appro_jours, ps.quantite_mini_commande, ps.commentaire
        FROM products_master pm
        LEFT JOIN product_settings ps ON ps.code_produit = pm.code_produit
        ORDER BY pm.nom_produit COLLATE NOCASE
        """
    )


def save_product_settings(df: pd.DataFrame) -> None:
    if df.empty:
        return
    now = datetime.now().isoformat(timespec='seconds')
    with get_connection() as conn:
        for row in df.to_dict(orient='records'):
            payload = {
                'code_produit': row.get('code_produit'),
                'stock_initial': float(row.get('stock_initial') or 0),
                'stock_minimum': float(row.get('stock_minimum') or 0),
                'emplacement': row.get('emplacement') or None,
                'fournisseur': row.get('fournisseur') or None,
                'delai_appro_jours': int(float(row.get('delai_appro_jours') or 0)),
                'quantite_mini_commande': float(row.get('quantite_mini_commande') or 0),
                'commentaire': row.get('commentaire') or None,
                'updated_at': now,
            }
            conn.execute(
                """
                INSERT INTO product_settings (
                    code_produit, stock_initial, stock_minimum, emplacement, fournisseur,
                    delai_appro_jours, quantite_mini_commande, commentaire, updated_at
                )
                VALUES (
                    :code_produit, :stock_initial, :stock_minimum, :emplacement, :fournisseur,
                    :delai_appro_jours, :quantite_mini_commande, :commentaire, :updated_at
                )
                ON CONFLICT(code_produit) DO UPDATE SET
                    stock_initial = excluded.stock_initial,
                    stock_minimum = excluded.stock_minimum,
                    emplacement = excluded.emplacement,
                    fournisseur = excluded.fournisseur,
                    delai_appro_jours = excluded.delai_appro_jours,
                    quantite_mini_commande = excluded.quantite_mini_commande,
                    commentaire = excluded.commentaire,
                    updated_at = excluded.updated_at
                """,
                payload,
            )


def get_stock_view() -> pd.DataFrame:
    return fetch_dataframe(
        """
        SELECT
            pm.code_produit,
            pm.nom_produit,
            COALESCE(ps.stock_initial, 0) AS stock_initial,
            COALESCE(SUM(CASE WHEN sr.statut = 'Envoyée' THEN sr.quantite ELSE 0 END), 0) AS quantite_envoyee,
            COALESCE(ps.stock_initial, 0) - COALESCE(SUM(CASE WHEN sr.statut = 'Envoyée' THEN sr.quantite ELSE 0 END), 0) AS stock_actuel,
            COALESCE(ps.stock_minimum, 0) AS stock_minimum,
            CASE
                WHEN (COALESCE(ps.stock_initial, 0) - COALESCE(SUM(CASE WHEN sr.statut = 'Envoyée' THEN sr.quantite ELSE 0 END), 0)) <= COALESCE(ps.stock_minimum, 0)
                THEN 'Alerte'
                ELSE 'OK'
            END AS alerte,
            COALESCE(ps.emplacement, '') AS emplacement,
            COALESCE(ps.fournisseur, '') AS fournisseur,
            COALESCE(ps.delai_appro_jours, 0) AS delai_appro_jours,
            COALESCE(ps.quantite_mini_commande, 0) AS quantite_mini_commande,
            COALESCE(ps.commentaire, '') AS commentaire
        FROM products_master pm
        LEFT JOIN product_settings ps ON ps.code_produit = pm.code_produit
        LEFT JOIN sales_raw sr ON sr.code_produit = pm.code_produit
        GROUP BY
            pm.code_produit, pm.nom_produit, ps.stock_initial, ps.stock_minimum,
            ps.emplacement, ps.fournisseur, ps.delai_appro_jours, ps.quantite_mini_commande, ps.commentaire
        ORDER BY pm.nom_produit COLLATE NOCASE
        """
    )


def get_reorder_view() -> pd.DataFrame:
    df = get_stock_view()
    if df.empty:
        return df
    df = df[df['stock_actuel'] <= df['stock_minimum']].copy()
    df['quantite_a_recommander'] = (df['stock_minimum'] - df['stock_actuel']).clip(lower=0)
    df['quantite_a_recommander'] = df[['quantite_a_recommander', 'quantite_mini_commande']].max(axis=1)
    return df[[
        'code_produit', 'nom_produit', 'stock_actuel', 'stock_minimum',
        'quantite_a_recommander', 'fournisseur', 'delai_appro_jours', 'emplacement'
    ]].sort_values(by=['fournisseur', 'nom_produit'], na_position='last')
