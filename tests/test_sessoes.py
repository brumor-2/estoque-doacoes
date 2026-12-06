from datetime import date
import re

from app import create_app


def campos(cliente, pagina="/movimentacao"):
    html = cliente.get(pagina).get_data(as_text=True)
    return dict(re.findall(r'name="(csrf|chave)" value="([^"]+)"', html))


def demo(tmp_path):
    return create_app({"TESTING": True, "SECRET_KEY": "somente-teste",
                       "DEMO_MODE": True, "DEMO_DIRECTORY": str(tmp_path)})


def test_entrada_saida_planejamento_e_isolamento(tmp_path):
    app = demo(tmp_path)
    primeiro, segundo = app.test_client(), app.test_client()
    dados = campos(primeiro)
    resposta = primeiro.post("/movimentacao", data={**dados, "item_id": "1", "tipo": "entrada", "quantidade": "6"}, follow_redirects=True)
    assert "16 pacotes" in resposta.get_data(as_text=True)
    assert "Faltam 4 pacotes" in primeiro.get("/montagem").get_data(as_text=True)
    assert "10 pacotes" in segundo.get("/").get_data(as_text=True)
    assert "Faltam 10 pacotes" in segundo.get("/montagem").get_data(as_text=True)
    primeiro.post("/montagem", data={"csrf": dados["csrf"], "item_id": "1", "quantidade": "22", "data": date.today().isoformat()})
    assert "Faltam 6 pacotes" in primeiro.get("/montagem").get_data(as_text=True)
    assert "Faltam 10 pacotes" in segundo.get("/montagem").get_data(as_text=True)
    dados = campos(primeiro)
    primeiro.post("/movimentacao", data={**dados, "item_id": "1", "tipo": "saida", "quantidade": "2"})
    assert "14 pacotes" in primeiro.get("/").get_data(as_text=True)
    assert len(list(tmp_path.glob("*.sqlite3"))) == 2


def test_expiracao_e_limite(tmp_path, monkeypatch):
    app = demo(tmp_path)
    app.config["SESSION_REFRESH_EACH_REQUEST"] = False
    import demonstracao
    monkeypatch.setattr(demonstracao.time, "time", lambda: 10000)
    cliente = app.test_client()
    dados = campos(cliente)
    cliente.post("/movimentacao", data={**dados, "item_id": "1", "tipo": "entrada", "quantidade": "6"})
    monkeypatch.setattr(demonstracao.time, "time", lambda: 20000)
    assert "10 pacotes" in cliente.get("/").get_data(as_text=True)
    assert len(list(tmp_path.glob("*.sqlite3"))) == 1


def test_saude_nao_cria_sessao_e_csrf_continua_obrigatorio(tmp_path):
    app = demo(tmp_path)
    cliente = app.test_client()
    resposta = cliente.get("/healthz")
    assert resposta.json["status"] == "ok"
    assert "Set-Cookie" not in resposta.headers
    assert not list(tmp_path.glob("*.sqlite3"))
    assert cliente.post("/movimentacao", data={"quantidade": "6"}).status_code == 400
    assert resposta.headers["Cache-Control"] == "no-store"
