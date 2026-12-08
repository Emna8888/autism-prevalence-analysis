"""PostgreSQL connection settings: test, apply, save (owner: Emna). No Streamlit here."""
import os
from pathlib import Path

from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL

ROOT = Path(__file__).resolve().parents[1]
ENV_KEYS = ("DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD")


def try_connect(host, port, database, user, password):
    """Open a connection with the given settings. Returns (server version, number of tables).

    Raises an exception on failure: pass it to explain_error() for a readable message.
    """
    url = URL.create("postgresql+psycopg2", username=user, password=password,
                     host=host, port=int(port), database=database)
    engine = create_engine(url, connect_args={"connect_timeout": 5})
    try:
        with engine.connect() as conn:
            version = conn.execute(text("SELECT version()")).scalar_one()
            tables = conn.execute(text(
                "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'public'")).scalar_one()
    finally:
        engine.dispose()
    return str(version).split(",")[0], int(tables)


def explain_error(error, host="", port=""):
    """Turn a connection error into a clear message for a non-technical user."""
    if isinstance(error, UnicodeDecodeError):      # subclass of ValueError: test it first
        return ("Connexion refusée : vérifiez le nom d'utilisateur et le mot de passe "
                "(le serveur a répondu par un message illisible).")
    if isinstance(error, ValueError):
        return "Le port doit être un nombre entier (par exemple 5432)."
    low = str(error).lower()
    if "password authentication failed" in low or "authentication failed" in low:
        return "Utilisateur ou mot de passe incorrect."
    if "does not exist" in low and "database" in low:
        return "La base de données indiquée n'existe pas. Vérifiez son nom dans pgAdmin."
    if any(k in low for k in ("could not connect", "connection refused", "timeout expired",
                              "could not translate host", "refused")):
        return (f"Impossible de joindre PostgreSQL sur {host}:{port}. "
                "Vérifiez qu'il est démarré et que l'hôte et le port sont corrects.")
    return "Erreur de connexion : " + str(error).strip().splitlines()[0][:200]


def apply_settings(values):
    """Use these settings for the running application (all pages read the environment)."""
    for key in ENV_KEYS:
        os.environ[key] = str(values[key])


def save_env(values, path=None):
    """Write the settings in the .env file, keeping the other lines untouched."""
    path = Path(path) if path else ROOT / ".env"
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    seen, out = set(), []
    for line in lines:
        key = line.split("=", 1)[0].strip()
        if key in values:
            out.append(f"{key}={values[key]}")
            seen.add(key)
        else:
            out.append(line)
    out += [f"{k}={v}" for k, v in values.items() if k not in seen]
    path.write_text("\n".join(out) + "\n", encoding="utf-8")