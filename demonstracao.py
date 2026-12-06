"""Bancos descartáveis por sessão, para uma instância com um worker e threads."""
from pathlib import Path
import re
import secrets
from threading import Lock
import time

from flask import abort, session

from estoque import inicializar


class BancoDemonstracao:
    def __init__(self, diretorio, ttl, limite):
        self.diretorio = Path(diretorio)
        self.ttl = ttl
        self.limite = limite
        self.lock = Lock()

    def caminho(self):
        # O cookie é assinado pelo Flask; nunca aceitar um caminho do visitante.
        with self.lock:
            agora = time.time()
            self.diretorio.mkdir(parents=True, exist_ok=True)
            arquivos = list(self.diretorio.glob("*.sqlite3"))
            for arquivo in arquivos:
                # O nascimento da sessão é fixo: não depende de acessos posteriores.
                partes = arquivo.stem.split("-")
                if len(partes) == 2 and partes[0].isdigit() and agora - int(partes[0]) > self.ttl:
                    arquivo.unlink(missing_ok=True)
            identificador = session.get("demo_id", "")
            valido = isinstance(identificador, str) and re.fullmatch(r"[0-9]+-[0-9a-f]{64}", identificador)
            caminho = self.diretorio / f"{identificador}.sqlite3" if valido else None
            if caminho is None or not caminho.exists() or agora - int(identificador.split("-")[0]) > self.ttl:
                if len(list(self.diretorio.glob("*.sqlite3"))) >= self.limite:
                    abort(503, "Demonstração ocupada. Tente novamente mais tarde.")
                identificador = f"{int(agora)}-{secrets.token_hex(32)}"
                caminho = self.diretorio / f"{identificador}.sqlite3"
                inicializar(caminho, demo=True)
                session["demo_id"] = identificador
                session.permanent = True
            return caminho
