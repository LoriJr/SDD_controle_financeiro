import os
import sqlite3
from pathlib import Path

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "data" / "gastos.db"
MAX_INTEIRO = 2**63 - 1  # maior INTEGER do SQLite


def id_possivel(id: int) -> bool:
    """Falso para ids que não cabem no SQLite (e portanto não existem); consultá-los daria erro."""
    return abs(id) <= MAX_INTEIRO


def db_path() -> Path:
    """Caminho do banco; pode ser sobrescrito por GASTOS_DB_PATH (usado nos testes)."""
    return Path(os.environ.get("GASTOS_DB_PATH", DEFAULT_DB_PATH))


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(db_path())
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def _colunas(conn: sqlite3.Connection, tabela: str) -> set[str]:
    return {row["name"] for row in conn.execute(f"PRAGMA table_info({tabela})")}


def init_db() -> None:
    """Cria a pasta, o arquivo e as tabelas do banco se não existirem, e migra o esquema."""
    path = db_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = get_connection()
    try:
        with conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS categorias (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nome TEXT NOT NULL,
                    nome_chave TEXT NOT NULL UNIQUE
                )
                """
            )
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS transacoes (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    data TEXT NOT NULL,
                    descricao TEXT NOT NULL,
                    valor_centavos INTEGER NOT NULL,
                    tipo TEXT NOT NULL,
                    categoria_id INTEGER REFERENCES categorias(id)
                )
                """
            )
            # Aula 3: bancos criados antes não têm categoria_id.
            if "categoria_id" not in _colunas(conn, "transacoes"):
                conn.execute(
                    "ALTER TABLE transacoes ADD COLUMN categoria_id INTEGER "
                    "REFERENCES categorias(id)"
                )
    finally:
        conn.close()
