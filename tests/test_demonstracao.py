from contextlib import closing
from datetime import date

from estoque import conectar, faltas, inicializar


def test_reinicializar_demo_preserva_movimentos_e_planejamento(tmp_path):
    caminho = tmp_path / "estoque.sqlite3"
    dia = date.today().isoformat()
    inicializar(caminho, demo=True)
    with closing(conectar(caminho)) as banco, banco:
        banco.execute(
            "UPDATE necessidade SET quantidade = ? WHERE item_id = ? AND data_montagem = ?",
            (22, 1, dia),
        )

    inicializar(caminho, demo=True)

    with closing(conectar(caminho)) as banco:
        assert banco.execute("SELECT COUNT(*) FROM movimento").fetchone()[0] == 2
        arroz = faltas(banco, dia)[0]
        assert (arroz["saldo"], arroz["quantidade"], arroz["falta"]) == (10, 22, 12)
