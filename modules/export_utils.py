from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pandas as pd

from config import DEFAULT_EXPORT_FILENAME_PREFIX, EXPORT_DIR


def export_dataframe_to_excel(df: pd.DataFrame, export_name: str) -> Path:
    EXPORT_DIR.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    file_path = EXPORT_DIR / f'{DEFAULT_EXPORT_FILENAME_PREFIX}_{export_name}_{timestamp}.xlsx'
    with pd.ExcelWriter(file_path, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='Données', index=False)
    return file_path
