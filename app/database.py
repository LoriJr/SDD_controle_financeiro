import os
import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "gastos.db"


def db_path() -> Path:
    """Caminho do banco; pode ser sobrescrito por GASTOS_DB_PATH (usado nos testes)."""
    return Path(os.environ.get("GASTOS_DB_PATH", DEFAULT_DB_PATH))


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(db_path())
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    """Cria a pasta, o arquivo e as tabelas do banco se não existirem."""
    path = db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS transacoes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                data TEXT NOT NULL,
                descricao TEXT NOT NULL,
                valor_centavos INTEGER NOT NULL,
                tipo TEXT NOT NULL
            )
            """
        )
    conn.close()
