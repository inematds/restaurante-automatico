# O que já existe pronto

Consulta de 16/12/2026. Lemos as páginas oficiais; **nenhum sistema foi testado**. Preço muda: confirme antes de contratar.

## Se você quer abrir a casa já

**Get In** para reserva e fila, mais **Sischef Enterprise** para mesa, cozinha, caixa, nota fiscal e bastidores. Se o preço do Sischef não couber, a **Saipos** publica o preço de entrada. Este sistema serve para testar o modelo, aprender ou ter um próprio, e hoje precisa de um emissor de nota fiscal ao lado.

## Fase 1: o cliente (reserva, fila e entrada)

| Sistema | O que anuncia | Preço na página |
|---|---|---|
| [Get In](https://restaurante.getinapp.com.br/) | Reserva, fila digital e cardápio num plano; faz parte do ecossistema iFood | R$ 100 por mês, depois de 30 dias grátis |
| [Tagme](https://tagme.com.br/produtos/reservas-online) | Reserva pelo Google, Instagram e site, confirmação no WhatsApp, pagamento antecipado | sob consulta |
| [reserva-restaurante](https://github.com/inematds/reserva-restaurante) | Projeto aberto do INEMA: reserva, confirmação, espera e chat | grátis |

IA no WhatsApp, pesquisa de satisfação e histórico do cliente aparecem na página do Get In, mas ela não diz se entram nos R$ 100.

## Fase 2: o fluxo (mesa, cozinha e caixa)

| Sistema | O que anuncia | Preço na página |
|---|---|---|
| [Sischef](https://sischef.com/planos) | Pedido por QR e NFC-e em todos os planos; tela da cozinha e cartão integrado no Enterprise | sob consulta |
| [Saipos](https://saipos.com/planos-e-precos) | QR na mesa, tela da cozinha, NFC-e, estoque e financeiro; robô do WhatsApp, CRM, rotas e app do entregador à parte | a partir de R$ 240,79 |
| [Takeat](https://takeat.app/planos) | Plano montado para a casa, sem fidelidade | sob consulta |
| [Yooga](https://yooga.com.br/planos) | QR na mesa no Essencial, NFC-e no Completo, tela da cozinha no Premium | sob consulta |

## Fase 3: os bastidores (estoque, fornecedor e dinheiro)

| Sistema | O que anuncia | Preço na página |
|---|---|---|
| Sischef Enterprise | Ficha técnica, CMV, nota por XML, DRE, fluxo de caixa e conciliação | sob consulta |
| Gestão de CMV | Custo dos pratos e estoque | R$ 97 por mês, com fidelidade de 12 meses |
| Omie | Gestão completa, sugestão de compra e captura de notas | a partir de R$ 339 por mês |
| Conta Azul Controle | Financeiro e notas | R$ 349,90 por mês no plano anual |

## Código aberto

| Projeto | Licença | O que falta para o Brasil |
|---|---|---|
| [satisfecho/pos](https://github.com/satisfecho/pos) | AGPL-3.0 | Não achamos NFC-e nem português na lista de idiomas |
| [ury-erp/ury](https://github.com/ury-erp/ury) | AGPL-3.0 | Não achamos NFC-e |
| [TastyIgniter](https://github.com/tastyigniter/TastyIgniter) | MIT | Não achamos NFC-e |

Por isso escrevemos um próprio, pequeno e em português, em vez de adaptar um desses.

## O que eles têm e nós não

Está em [VERSOES.md](VERSOES.md), dividido em v2 e v3.
