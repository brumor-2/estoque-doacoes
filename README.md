# Estoque de doações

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
