# Roteiro de validação do estoque

Use uma base local de demonstração inicializada com `flask --app app init-db --demo`. Os alimentos e as quantidades usados no teste são fictícios. Confirme o aceite da pessoa participante antes de começar.

| Tarefa | Resultado esperado | Limite |
|---|---|---|
| Localizar onde registrar uma doação | Abre o formulário de movimentação | 30 s |
| Registrar a entrada de 6 pacotes de arroz | Saldo de arroz passa de 10 para 16 pacotes | 90 s |
| Consultar a montagem da data atual | Identifica falta de 4 pacotes de arroz e saldo suficiente de feijão pelo texto da tela | 45 s |

Leia o objetivo de cada tarefa e cronometre sem indicar onde clicar. Registre separadamente tempo, resultado, erros e ajuda. Ao fim, pergunte como a pessoa avalia a facilidade de realizar as tarefas, de 1 (muito difícil) a 5 (muito fácil). A meta é concluir as três tarefas corretamente e sem ajuda, respeitar o limite da entrada e obter nota de pelo menos 4.

Para uma rodada posterior, restaure os dados de demonstração em uma nova base local para manter as mesmas condições. Registre a versão testada e quais mudanças foram feitas entre as rodadas. Este documento descreve o protocolo e deve ser complementado com as observações obtidas nas sessões.
