from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime
from typing import Iterable, Optional

import pandas as pd

from config import DB_PATH, DATA_DIR


CREATE_TABLES_SQL = """
CREATE TABLE IF NOT EXISTS import_history (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    file_type TEXT NOT NULL,
    file_name TEXT,
    imported_at TEXT NOT NULL,
    rows_count INTEGER DEFAULT 0,
    status TEXT NOT NULL,
    message TEXT
);

CREATE TABLE IF NOT EXISTS products_raw (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    import_batch_id INTEGER,
    code_produit TEXT,
    nom_produit TEXT,
    cout REAL,
    tarif REAL,
    date_validite TEXT,
    type TEXT,
    statut TEXT,
    royalties TEXT,
    type_tva TEXT,
    imported_at TEXT,
    FOREIGN KEY(import_batch_id) REFERENCES import_history(id)
);

CREATE TABLE IF NOT EXISTS sales_raw (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    import_batch_id INTEGER,
    code_produit TEXT,
    nom_produit TEXT,
    client_nom TEXT,
    client_adresse TEXT,
    client_cp TEXT,
    client_ville TEXT,
    date_facture TEXT,
    debut_periode TEXT,
    statut TEXT,
    quantite REAL,
    entite TEXT,
    numero_facture TEXT,
    imported_at TEXT,
    FOREIGN KEY(import_batch_id) REFERENCES import_history(id)
);

CREATE TABLE IF NOT EXISTS products_master (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code_produit TEXT UNIQUE,
    nom_produit TEXT,
    cout REAL,
    tarif REAL,
    type TEXT,
    statut TEXT,
    type_tva TEXT,
    active INTEGER DEFAULT 1,
    updated_at TEXT
);

CREATE TABLE IF NOT EXISTS product_settings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code_produit TEXT UNIQUE,
    stock_initial REAL DEFAULT 0,
    stock_minimum REAL DEFAULT 0,
    emplacement TEXT,
    fournisseur TEXT,
    delai_appro_jours INTEGER DEFAULT 0,
    quantite_mini_commande REAL DEFAULT 0,
    commentaire TEXT,
    updated_at TEXT
);
"""


@contextmanager
def get_connection():
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db() -> None:
    with get_connection() as conn:
        conn.executescript(CREATE_TABLES_SQL)


def log_import(file_type: str, file_name: str, rows_count: int, status: str, message: str) -> int:
    now = datetime.now().isoformat(timespec='seconds')
    with get_connection() as conn:
        cursor = conn.execute(
            """
            INSERT INTO import_history (file_type, file_name, imported_at, rows_count, status, message)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (file_type, file_name, now, rows_count, status, message),
        )
        return int(cursor.lastrowid)


def insert_dataframe(table_name: str, df: pd.DataFrame) -> None:
    if df.empty:
        return
    with get_connection() as conn:
        df.to_sql(table_name, conn, if_exists='append', index=False)


def fetch_dataframe(query: str, params: Optional[Iterable] = None) -> pd.DataFrame:
    with get_connection() as conn:
        return pd.read_sql_query(query, conn, params=params)


def execute(query: str, params: Optional[Iterable] = None) -> None:
    with get_connection() as conn:
        conn.execute(query, params or [])
