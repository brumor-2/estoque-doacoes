from contextlib import closing
from datetime import date
import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS item (
    id INTEGER PRIMARY KEY,
    nome TEXT NOT NULL UNIQUE,
    unidade TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS movimento (
    id INTEGER PRIMARY KEY,
    item_id INTEGER NOT NULL REFERENCES item(id),
    tipo TEXT NOT NULL CHECK (tipo IN ('entrada', 'saida')),
    quantidade INTEGER NOT NULL CHECK (quantidade > 0),
    chave TEXT NOT NULL UNIQUE,
    criado_em TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE TABLE IF NOT EXISTS necessidade (
    item_id INTEGER NOT NULL REFERENCES item(id),
    data_montagem TEXT NOT NULL,
    quantidade INTEGER NOT NULL CHECK (quantidade > 0),
    PRIMARY KEY (item_id, data_montagem)
);
CREATE VIEW IF NOT EXISTS saldo_item AS
SELECT i.id, i.nome, i.unidade,
       COALESCE(SUM(CASE WHEN m.tipo = 'entrada' THEN m.quantidade ELSE -m.quantidade END), 0) AS saldo
FROM item i LEFT JOIN movimento m ON m.item_id = i.id
GROUP BY i.id;
"""


class ErroEstoque(ValueError):
    pass


def conectar(caminho):
    db = sqlite3.connect(caminho, timeout=5)
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    return db


def inicializar(caminho, demo=False):
    with closing(conectar(caminho)) as db, db:
        db.executescript(SCHEMA)
        if demo:
            for nome, quantidade in (("Arroz", 10), ("Feijão", 24)):
                db.execute("INSERT OR IGNORE INTO item(nome, unidade) VALUES (?, 'pacotes')", (nome,))
                item = db.execute("SELECT id FROM item WHERE nome = ?", (nome,)).fetchone()
                db.execute(
                    "INSERT OR IGNORE INTO movimento(item_id, tipo, quantidade, chave) "
                    "VALUES (?, 'entrada', ?, ?)",
                    (item["id"], quantidade, f"demo-{nome}"),
                )
                db.execute(
                    "INSERT OR IGNORE INTO necessidade VALUES (?, ?, 20)",
                    (item["id"], date.today().isoformat()),
                )


def quantidade_positiva(valor):
    try:
        quantidade = int(valor)
    except (TypeError, ValueError):
        raise ErroEstoque("Informe uma quantidade inteira maior que zero.") from None
    if not 1 <= quantidade <= 1_000_000:
        raise ErroEstoque("Informe uma quantidade entre 1 e 1.000.000.")
    return quantidade


def registrar(db, item_id, tipo, quantidade, chave):
    if tipo not in ("entrada", "saida"):
        raise ErroEstoque("Selecione entrada ou saída.")
    if not chave or len(chave) > 80:
        raise ErroEstoque("Reabra o formulário para gerar um novo registro.")

    with db:
        db.execute("BEGIN IMMEDIATE")
        anterior = db.execute(
            "SELECT item_id, tipo, quantidade FROM movimento WHERE chave = ?", (chave,)
        ).fetchone()
        if anterior:
            if tuple(anterior) != (item_id, tipo, quantidade):
                raise ErroEstoque("Este formulário já foi enviado. Abra um novo registro.")
            return False

        item = db.execute("SELECT saldo FROM saldo_item WHERE id = ?", (item_id,)).fetchone()
        if item is None:
            raise ErroEstoque("Selecione um alimento cadastrado.")
        if tipo == "saida" and quantidade > item["saldo"]:
            raise ErroEstoque(f"Saldo insuficiente. Disponível: {item['saldo']}.")
        db.execute(
            "INSERT INTO movimento(item_id, tipo, quantidade, chave) VALUES (?, ?, ?, ?)",
            (item_id, tipo, quantidade, chave),
        )
    return True


def faltas(db, dia):
    return db.execute(
        "SELECT s.nome, s.unidade, s.saldo, n.quantidade, "
        "MAX(n.quantidade - s.saldo, 0) AS falta "
        "FROM necessidade n JOIN saldo_item s ON n.item_id = s.id "
        "WHERE n.data_montagem = ? ORDER BY s.nome",
        (dia,),
    ).fetchall()
