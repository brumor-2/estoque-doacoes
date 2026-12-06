# Estoque de doações

## Demonstração online

A entrada `wsgi:app` ativa uma demonstração Flask/SQLite com dados fictícios e um
banco separado por cookie de sessão assinado. O identificador aleatório é gerado
no servidor; visitantes não escolhem nomes de arquivos. As sessões duram até duas
horas; bancos expirados são removidos ao acessar o estoque. Há limite de 500
sessões. Não use esta configuração para dados reais nem como autenticação.

Hospedagem: Render Web Service, plano **Free**, Python 3.12, sem disco persistente.
Build: `pip install -r requirements-prod.txt`.
Início: `gunicorn --workers 1 --threads 4 --bind 0.0.0.0:$PORT wsgi:app`.
Mantenha um único worker: a chave de assinatura é efêmera por processo e o lock
de criação/limpeza dos bancos é local ao processo. Reinícios e novas publicações
encerram as sessões. O armazenamento gratuito é descartável; a base de cada nova
sessão é preenchida automaticamente. Não há estoque compartilhado na demonstração.

O Render termina HTTPS e redireciona HTTP. Cookies da demonstração usam Secure,
HttpOnly e SameSite=Lax. O aplicativo mantém CSRF, limita formulários a 8 KiB e
envia cabeçalhos de proteção e `Cache-Control: no-store`.

`GET /healthz` verifica SQLite em memória sem criar sessão nem modificar estoques
e informa o commit fornecido por `RENDER_GIT_COMMIT`. O monitor HTTP no GitHub
Actions deve exigir HTTPS, HTTP 200 e os campos `status=ok` e `sqlite=ok`.
No plano gratuito o serviço pode suspender por inatividade e demorar a responder.
Monitoramento agendado não representa disponibilidade contínua garantida.

MVP acadêmico inspirado no fluxo de cestas do Grupo Assistencial Irmão Romano. O aplicativo registra entradas e saídas, mostra saldos e calcula o déficit de alimentos por data de montagem. A base de demonstração usa dados fictícios.

## Executar localmente

Requer Python 3.12 ou compatível. No diretório do projeto:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements-dev.txt
.venv\Scripts\python -m flask --app app init-db --demo
.venv\Scripts\python -m flask --app app run
```

No Linux ou macOS, use `.venv/bin/python` em lugar de `.venv\Scripts\python`. Abra http://127.0.0.1:5000.

No painel, registre uma entrada de seis pacotes de arroz. O saldo passa de 10 para 16 e a montagem da data atual indica falta de quatro pacotes. A inicialização de demonstração pode ser repetida sem duplicar as entradas iniciais.

## Testes

```powershell
.venv\Scripts\python -m pytest -q
```

O workflow em `.github/workflows/testes.yml` executa os testes no GitHub em push e pull request. Estados da CI remota ficam disponíveis após a publicação do repositório.

## Escopo desta versão

Demonstração local com cadastro de itens inicializado por comando. Há proteção de formulários, validação no servidor, registro idempotente e transação de saída. Autenticação, perfis de acesso e implantação com HTTPS estão pendentes. Mantenha esta versão no endereço local e use dados fictícios. As validações com a equipe da organização dependem de contato e participação confirmada.
