from __future__ import annotations

from typing import Optional

import pandas as pd

from modules.database import fetch_dataframe


def get_deliveries_view(status: str) -> pd.DataFrame:
    return fetch_dataframe(
        """
        SELECT
            date_facture,
            client_nom,
            client_adresse,
            client_cp,
            client_ville,
            nom_produit,
            code_produit,
            quantite,
            statut,
            entite,
            numero_facture
        FROM sales_raw
        WHERE statut = ?
        ORDER BY date_facture DESC, client_nom COLLATE NOCASE
        """,
        [status],
    )


def filter_deliveries(
    df: pd.DataFrame,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    client: Optional[str] = None,
    commune: Optional[str] = None,
    entite: Optional[str] = None,
) -> pd.DataFrame:
    if df.empty:
        return df

    filtered = df.copy()
    if date_from:
        filtered = filtered[filtered['date_facture'].fillna('') >= date_from]
    if date_to:
        filtered = filtered[filtered['date_facture'].fillna('') <= date_to]
    if client:
        filtered = filtered[filtered['client_nom'].fillna('').str.contains(client, case=False, na=False)]
    if commune:
        filtered = filtered[filtered['client_ville'].fillna('').str.contains(commune, case=False, na=False)]
    if entite and entite != 'Toutes':
        filtered = filtered[filtered['entite'].fillna('') == entite]

    return filtered
