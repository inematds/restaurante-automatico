# O plano: a ideia, o que mudou e por quê

## A ideia de partida

Um restaurante em que consulta, reserva e entrada são automáticas. Na mesa há um QR, com o aviso "pedidos sem garçom, 10% de desconto, não temos taxa de garçom". O pedido vai sozinho para a cozinha e para o caixa. Por trás, estoque, fornecedores e pagamentos.

## O que ficou igual

Entrada pelo QR, pedido pelo celular, cozinha e caixa recebendo na hora, nenhuma taxa de garçom, e os bastidores no mesmo sistema.

## O que mudou

**1. Os 10%.** Numa conta de R$ 100 de comida:

| Modelo | O cliente paga | A casa recebe |
|---|---|---|
| Garçom com 10% | R$ 110 | R$ 100 (os R$ 10 são da equipe) |
| QR sem taxa | R$ 100 | R$ 100 |
| QR sem taxa **e** 10% de desconto | R$ 90 | R$ 90 |

Só tirar a taxa já deixa a conta do cliente R$ 10 menor. Dar mais 10% tira R$ 10 da casa. O padrão ficou: sem taxa, sem desconto e 5% de volta em cupom, que só custa quando a pessoa volta. Para usar a ideia original, mude `desconto_qr_pct` para 10.

A taxa costuma ser renda da equipe. Antes de tirar, refaça o salário com o contador.

**2. "Sem garçom" virou "sem esperar o garçom".** Alguém ainda leva o prato e atende quem chama. A tela do Salão mostra o que levar e quem chamou.

**3. Cardápio de papel continua.** Não há lei federal, mas um [levantamento da Sai Pedido](https://saipedido.com.br/cardapio-impresso-e-obrigatorio), de 04/11/2026, lista 13 estados que exigem cardápio impresso ou físico: AC, AM, CE, GO, MS, PA, PR, PE, PI, RJ, RR, SC e SE. Cidades também têm leis próprias. Segundo o mesmo levantamento, Roraima proíbe pedido só digital e taxa extra para quem não pede pelo digital. É um levantamento de empresa, não a lei: confirme na sua cidade.

## As três fases

| Fase | Automático | Continua com gente | Passe adiante quando |
|---|---|---|---|
| 1. Cliente | Entrada, mesa, fila, pedido, Pix, cupom | Juntar mesas para grupo, ajudar quem não usa celular | 7 de cada 10 mesas pedirem pelo celular sem ajuda |
| 2. Fluxo | Cozinha, "levar para a mesa", conta, atrasos no painel | Cozinhar, servir, conferir o Pix, emitir a nota | Uma semana sem redigitar pedido |
| 3. Bastidores | Baixa de estoque, lista de compras, custo, sobra do dia | Contar o estoque, fechar a compra, pagar | A contagem bater com o sistema por duas semanas |

Os números da última coluna são metas nossas para começar, não médias do setor.

## O que medir

Minutos do pedido ao prato pronto, pedidos atrasados por dia, mesas que pediram sem ajuda, diferença da contagem de estoque e custo da comida sobre a venda. O sistema mostra o preparo médio, os atrasos, a diferença e o custo.

## Próximas versões

[VERSOES.md](VERSOES.md).
