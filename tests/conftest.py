import pytest


@pytest.fixture(autouse=True)
def banco_temporario(tmp_path, monkeypatch):
    monkeypatch.setenv("GASTOS_DB_PATH", str(tmp_path / "teste.db"))
