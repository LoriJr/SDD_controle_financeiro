import pytest

from app.__main__ import ler_config


@pytest.mark.parametrize("vazio", [False, True])
def test_padroes(monkeypatch, vazio):
    for nome in ("HOST", "PORT"):
        monkeypatch.setenv(nome, "") if vazio else monkeypatch.delenv(nome, raising=False)
    assert ler_config() == ("127.0.0.1", 8000)


def test_le_do_ambiente(monkeypatch):
    monkeypatch.setenv("HOST", "0.0.0.0")
    monkeypatch.setenv("PORT", "9123")
    assert ler_config() == ("0.0.0.0", 9123)


@pytest.mark.parametrize("porta", ["abc", "0", "65536", "-1", "80.5", "9" * 5000])
def test_porta_invalida_encerra_com_mensagem(monkeypatch, porta):
    monkeypatch.setenv("PORT", porta)
    with pytest.raises(SystemExit, match="PORT deve ser um número"):
        ler_config()
