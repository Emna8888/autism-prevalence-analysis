"""Source files: listing, reading and saving (owner: Emna). No Streamlit here."""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIRS = ("data", "reference")
EXTENSIONS = (".xlsx", ".xls", ".csv")


def list_folders():
    """Source folders that exist in the project."""
    return [d for d in SOURCE_DIRS if (ROOT / d).is_dir()]


def list_files(folder):
    """Excel and CSV files of a source folder (temporary Excel lock files ignored)."""
    path = ROOT / folder
    if not path.is_dir():
        return []
    return sorted(p for p in path.iterdir()
                  if p.is_file() and p.suffix.lower() in EXTENSIONS and not p.name.startswith("~$"))


def sheet_names(path):
    """Sheet names of an Excel file (empty list for a CSV)."""
    if Path(path).suffix.lower() == ".csv":
        return []
    return pd.ExcelFile(path).sheet_names


def read_source(path, sheet=None):
    """Read a source file into a DataFrame (first sheet by default for Excel)."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"Fichier introuvable : {path.name}")
    if path.suffix.lower() == ".csv":
        try:
            return pd.read_csv(path)
        except UnicodeDecodeError:
            return pd.read_csv(path, encoding="latin-1")
    return pd.read_excel(path, sheet_name=sheet if sheet else 0)


def save_upload(folder, name, data):
    """Save an uploaded file in a source folder. Only the file name is kept (no path)."""
    target = ROOT / folder / Path(name).name
    target.write_bytes(data)
    return target