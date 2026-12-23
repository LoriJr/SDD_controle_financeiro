import re

from fastapi.testclient import TestClient

from app.main import app


def test_raiz_serve_o_dashboard():
    with TestClient(app) as c:
        r = c.get("/")
        assert r.status_code == 200
        assert r.headers["content-type"] == "text/html; charset=utf-8"
        assert 'buscar("saldo")' in r.text
        assert 'buscar("resumo?mes=" +' in r.text
        assert re.search(r'cdn\.jsdelivr\.net/npm/chart\.js@\d+\.\d+\.\d+/', r.text)
        assert 'integrity="sha384-' in r.text
        assert 'href="export.csv"' in r.text
