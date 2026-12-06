from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import date
import re

import pytest

from app import create_app
from estoque import ErroEstoque, conectar, faltas, inicializar, registrar


@pytest.fixture
def caminho(tmp_path):
    arquivo = tmp_path / "estoque.sqlite3"
    inicializar(arquivo, demo=True)
    return arquivo


def test_calculo_da_falta(caminho):
    with closing(conectar(caminho)) as db:
        assert registrar(db, 1, "entrada", 6, "entrada")
        arroz, feijao = faltas(db, date.today().isoformat())
        assert (arroz["saldo"], arroz["falta"]) == (16, 4)
        assert (feijao["saldo"], feijao["falta"]) == (24, 0)


def test_reenvio_nao_duplica(caminho):
    with closing(conectar(caminho)) as db:
        assert registrar(db, 1, "entrada", 6, "duplicada")
        assert not registrar(db, 1, "entrada", 6, "duplicada")
        with pytest.raises(ErroEstoque):
            registrar(db, 1, "entrada", 7, "duplicada")
        assert db.execute("SELECT saldo FROM saldo_item WHERE id = 1").fetchone()[0] == 16


def test_saidas_concorrentes_preservam_saldo(caminho):
    def saida(chave):
        with closing(conectar(caminho)) as db:
            try:
                return registrar(db, 1, "saida", 6, chave)
            except ErroEstoque:
                return False

    with ThreadPoolExecutor(2) as pool:
        resultados = list(pool.map(saida, ["saida-a", "saida-b"]))
    assert sorted(resultados) == [False, True]
    with closing(conectar(caminho)) as db:
        assert db.execute("SELECT saldo FROM saldo_item WHERE id = 1").fetchone()[0] == 4


def test_fluxo_http(caminho):
    app = create_app({"DATABASE": caminho, "TESTING": True})
    with app.test_client() as cliente:
        pagina = cliente.get("/movimentacao").get_data(as_text=True)
        dados = {campo: re.search(f'name="{campo}" value="([^"]+)"', pagina)[1] for campo in ("csrf", "chave")}
        dados.update(item_id="1", tipo="entrada", quantidade="6")
        assert cliente.post("/movimentacao", data={**dados, "csrf": ""}).status_code == 400
        assert cliente.post("/movimentacao", data={**dados, "quantidade": "0"}).status_code == 422
        resposta = cliente.post("/movimentacao", data=dados, follow_redirects=True)
        assert "16 pacotes" in resposta.get_data(as_text=True)
        assert "Faltam 4 pacotes" in cliente.get("/montagem").get_data(as_text=True)
        resposta = cliente.post("/montagem", data={
            "csrf": dados["csrf"], "data": date.today().isoformat(),
            "item_id": "1", "quantidade": "22",
        }, follow_redirects=True)
        assert "Faltam 6 pacotes" in resposta.get_data(as_text=True)
