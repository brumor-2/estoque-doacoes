from datetime import date, timedelta
import os
from pathlib import Path
import secrets

import click
from flask import Flask, abort, flash, g, redirect, render_template, request, session, url_for

from estoque import ErroEstoque, conectar, faltas, inicializar, quantidade_positiva, registrar
from demonstracao import BancoDemonstracao


def create_app(config=None):
    app = Flask(__name__)
    app.config.from_mapping(
        SECRET_KEY=os.environ.get("ESTOQUE_SECRET_KEY") or secrets.token_hex(32),
        DATABASE=str(Path(app.instance_path) / "estoque.sqlite3"),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        DEMO_MODE=os.environ.get("ESTOQUE_DEMO") == "1",
        DEMO_DIRECTORY=str(Path(app.instance_path) / "sessoes"),
        DEMO_TTL=7200,
        DEMO_MAX_SESSIONS=500,
        PERMANENT_SESSION_LIFETIME=timedelta(hours=2),
        MAX_CONTENT_LENGTH=8192,
    )
    if config:
        app.config.update(config)
    demonstracao = BancoDemonstracao(
        app.config["DEMO_DIRECTORY"], app.config["DEMO_TTL"], app.config["DEMO_MAX_SESSIONS"]
    ) if app.config["DEMO_MODE"] else None

    def banco():
        if "db" not in g:
            caminho = demonstracao.caminho() if demonstracao else app.config["DATABASE"]
            g.db = conectar(caminho)
        return g.db

    @app.teardown_appcontext
    def fechar_banco(_erro):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    @app.cli.command("init-db")
    @click.option("--demo", is_flag=True, help="Inclui alimentos e quantidades fictícios.")
    def init_db(demo):
        Path(app.config["DATABASE"]).parent.mkdir(parents=True, exist_ok=True)
        inicializar(app.config["DATABASE"], demo=demo)
        click.echo("Banco inicializado.")

    @app.context_processor
    def formulario_seguro():
        if "csrf" not in session:
            session["csrf"] = secrets.token_hex(32)
        return {"csrf_token": session["csrf"]}

    @app.before_request
    def verificar_formulario():
        if request.method == "POST":
            enviado = request.form.get("csrf", "")
            esperado = session.get("csrf", "")
            if not esperado or not secrets.compare_digest(enviado.encode(), esperado.encode()):
                abort(400, "Formulário expirado. Volte à página anterior e recarregue.")

    @app.after_request
    def proteger_resposta(resposta):
        resposta.headers["Cache-Control"] = "no-store"
        resposta.headers["X-Content-Type-Options"] = "nosniff"
        resposta.headers["X-Frame-Options"] = "DENY"
        resposta.headers["Content-Security-Policy"] = "default-src 'self'; frame-ancestors 'none'; form-action 'self'; base-uri 'self'"
        return resposta

    @app.get("/healthz")
    def saude():
        from contextlib import closing
        with closing(conectar(":memory:")) as db:
            db.execute("SELECT 1").fetchone()
        return {"status": "ok", "sqlite": "ok", "revision": os.environ.get("RENDER_GIT_COMMIT", "local")}

    @app.get("/")
    def painel():
        db = banco()
        itens = db.execute("SELECT * FROM saldo_item ORDER BY nome").fetchall()
        historico = db.execute(
            "SELECT i.nome, i.unidade, m.tipo, m.quantidade, m.criado_em "
            "FROM movimento m JOIN item i ON i.id = m.item_id ORDER BY m.id DESC LIMIT 8"
        ).fetchall()
        return render_template("painel.html", itens=itens, historico=historico)

    @app.route("/movimentacao", methods=["GET", "POST"])
    def movimentacao():
        db = banco()
        itens = db.execute("SELECT * FROM item ORDER BY nome").fetchall()
        erro = None
        chave = request.form.get("chave") or secrets.token_urlsafe(24)
        if request.method == "POST":
            try:
                item_id = quantidade_positiva(request.form.get("item_id"))
                quantidade = quantidade_positiva(request.form.get("quantidade"))
                gravou = registrar(db, item_id, request.form.get("tipo"), quantidade, chave)
            except ErroEstoque as exc:
                erro = str(exc)
            else:
                flash("Movimentação registrada." if gravou else "Esta movimentação já foi registrada.")
                return redirect(url_for("painel"), code=303)
        return render_template("movimento.html", itens=itens, erro=erro, chave=chave), 422 if erro else 200

    @app.route("/montagem", methods=["GET", "POST"])
    def montagem():
        db = banco()
        valor = request.values.get("data", date.today().isoformat())
        dia = date.today().isoformat()
        erro = None
        try:
            dia = date.fromisoformat(valor).isoformat()
            if request.method == "POST":
                item_id = quantidade_positiva(request.form.get("item_id"))
                quantidade = quantidade_positiva(request.form.get("quantidade"))
                if not db.execute("SELECT 1 FROM item WHERE id = ?", (item_id,)).fetchone():
                    raise ErroEstoque("Selecione um alimento cadastrado.")
                with db:
                    db.execute(
                        "INSERT INTO necessidade VALUES (?, ?, ?) "
                        "ON CONFLICT(item_id, data_montagem) DO UPDATE SET quantidade = excluded.quantidade",
                        (item_id, dia, quantidade),
                    )
                flash("Quantidade planejada salva.")
                return redirect(url_for("montagem", data=dia), code=303)
        except ErroEstoque as exc:
            erro = str(exc)
        except ValueError:
            erro = "Informe uma data válida."
        itens = db.execute("SELECT * FROM item ORDER BY nome").fetchall()
        return render_template(
            "montagem.html", dia=dia, linhas=faltas(db, dia), itens=itens, erro=erro
        ), 422 if erro else 200

    return app
