"""Entrada de produção: somente demonstração, cookies HTTPS e chave efêmera."""
import secrets

from app import create_app

# Um único worker importa esta chave; reinícios encerram as sessões de demonstração.
# Não é uma credencial persistente nem fica no repositório.
app = create_app({
    "DEMO_MODE": True,
    "SECRET_KEY": secrets.token_hex(32),
    "SESSION_COOKIE_SECURE": True,
})
