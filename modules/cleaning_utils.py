import re
import unicodedata
from typing import Dict, Iterable, Optional

import pandas as pd

from config import DATE_FORMATS, STATUS_CANONICAL


def strip_accents(value: str) -> str:
    if value is None:
        return ''
    text = str(value)
    return ''.join(
        char for char in unicodedata.normalize('NFD', text) if unicodedata.category(char) != 'Mn'
    )


def normalize_text(value: object) -> str:
    if pd.isna(value):
        return ''
    text = str(value).strip()
    text = strip_accents(text).lower()
    text = re.sub(r'[^a-z0-9]+', ' ', text)
    return re.sub(r'\s+', ' ', text).strip()


def normalize_column_name(column_name: str) -> str:
    text = normalize_text(column_name)
    return text.replace(' ', '_')


def build_alias_lookup(aliases: Dict[str, Iterable[str]]) -> Dict[str, str]:
    lookup: Dict[str, str] = {}
    for target, possible_names in aliases.items():
        lookup[normalize_column_name(target)] = target
        for name in possible_names:
            lookup[normalize_column_name(name)] = target
    return lookup


def auto_map_columns(df: pd.DataFrame, aliases: Dict[str, Iterable[str]]) -> Dict[str, Optional[str]]:
    lookup = build_alias_lookup(aliases)
    mapped: Dict[str, Optional[str]] = {target: None for target in aliases.keys()}
    for column in df.columns:
        normalized = normalize_column_name(column)
        target = lookup.get(normalized)
        if target and mapped[target] is None:
            mapped[target] = column
    return mapped


def clean_string(value: object) -> Optional[str]:
    if pd.isna(value):
        return None
    text = str(value).strip()
    return text or None


def normalize_status(value: object) -> Optional[str]:
    text = normalize_text(value)
    if not text:
        return None
    text = text.replace(' ', '')
    return STATUS_CANONICAL.get(text, str(value).strip().title() if str(value).strip() else None)


def parse_date(value: object) -> Optional[str]:
    if pd.isna(value) or value in ('', None):
        return None

    if isinstance(value, pd.Timestamp):
        return value.date().isoformat()

    text = str(value).strip()
    if not text:
        return None

    parsed = pd.to_datetime(text, errors='coerce', dayfirst=True)
    if not pd.isna(parsed):
        return parsed.date().isoformat()

    for fmt in DATE_FORMATS:
        try:
            return pd.to_datetime(text, format=fmt).date().isoformat()
        except Exception:
            continue
    return None


def parse_numeric(value: object, default: float = 0.0) -> float:
    if pd.isna(value) or value in ('', None):
        return default
    text = str(value).strip().replace('\xa0', '').replace(' ', '')
    text = text.replace(',', '.')
    try:
        return float(text)
    except ValueError:
        return default


def empty_to_none(df: pd.DataFrame) -> pd.DataFrame:
    return df.replace(r'^\s*$', pd.NA, regex=True)
