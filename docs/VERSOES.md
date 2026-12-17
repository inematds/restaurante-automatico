# Versões: o que já funciona e o que vem depois

A v1 está pronta e testada. A **v2** e a **v3** são plano: reúnem tudo o que o Get In, o Sischef e a Saipos anunciam e este sistema ainda não tem. Nada da v2 ou da v3 deve ser prometido a um cliente antes de estar marcado como pronto aqui.

Base da comparação: páginas oficiais lidas em 16/12/2026 ([Get In](https://restaurante.getinapp.com.br/), [Sischef](https://sischef.com/planos), [Saipos](https://saipos.com/planos-e-precos)). Nenhum dos três foi testado. A coluna "quem tem" diz só o que vimos anunciado nessas páginas.

## v1 — pronta

| Parte | O que faz |
|---|---|
| Cliente | Entra pelo QR da porta, recebe a mesa ou a vez na fila, pede e paga pelo celular com Pix, ganha cupom para voltar |
| Cozinha, salão e caixa | O pedido cai na tela da cozinha, depois em "levar para a mesa", e já está na conta. A conta se divide. O chamado aparece no salão |
| Bastidores | O estoque baixa pela receita, a lista de compras sai por fornecedor, a nota do fornecedor entra pelo XML, há contas a pagar e a sobra do dia |
| Gerente | Painel com os pedidos por etapa, os atrasados em vermelho, as mesas e os avisos |

## v2 — vender com tudo em ordem e fazer o cliente voltar

Critério para começar: a v1 rodando uma semana inteira numa casa de verdade.

| # | Recurso | Quem tem | Do que depende |
|---|---|---|---|
| 1 | Nota fiscal do consumidor (NFC-e) e carta de correção | Sischef; Saipos (NFC-e) | Certificado digital da casa e um emissor contratado; conferir com o contador |
| 2 | Pix confirmado sozinho | não comparado | Contrato com banco ou provedor que avise o pagamento. A porta de entrada do aviso já existe |
| 3 | Cartão ligado ao caixa (TEF e maquininha) | Sischef, Saipos | Contrato com a operadora da maquininha |
| 4 | Câmera no salão: chegaram, todos saíram, mão levantada | não achamos em nenhum dos três | **Em preparo.** Regras, avisos, marcação das mesas e simulador prontos. Falta ligar o detector numa câmera real |
| 5 | WhatsApp: confirmação, lembrete de reserva e aviso de pedido | Get In, Sischef; Saipos à parte | Número da casa na API oficial ou no `reserva-restaurante` |
| 6 | Robô que responde dúvidas e marca mesa | Get In, Sischef; Saipos à parte | O item 5 |
| 7 | Histórico do cliente, campanhas e cashback | Get In, Sischef; Saipos tem CRM à parte | Consentimento do cliente (LGPD) |
| 8 | Pesquisa de satisfação depois da visita | Get In | O item 5, ou QR na saída |
| 9 | Continuar atendendo sem internet | Sischef (o essencial); a contingência da Saipos não cobre queda de internet | Servidor dentro da casa e plano para o Pix |
| 10 | Resultado do mês (DRE), fluxo de caixa, contas a receber e contas que se repetem | Sischef, Saipos | Só trabalho nosso |
| 11 | Comanda no celular do garçom e desempenho por atendente | Saipos; Sischef tem SmartPOS | Um acesso por pessoa da equipe |
| 12 | Preço por horário | Sischef | Só trabalho nosso |

## v3 — crescer: entrega, autoatendimento e mais lojas

Critério para começar: nota fiscal e cartão da v2 em uso, sem conserto manual no fim do dia.

| # | Recurso | Quem tem | Do que depende |
|---|---|---|---|
| 1 | iFood, Rappi, 99Food e outros na mesma fila de pedidos | Sischef, Saipos; Get In recebe reserva e fila pelo iFood | Aprovação de cada plataforma |
| 2 | Página própria de entrega, com taxa por bairro ou distância e pedido agendado | Sischef, Saipos (site próprio) | Pagamento pela internet |
| 3 | App do entregador, rota e acerto | Sischef; Saipos à parte | O item 1 ou 2 |
| 4 | Totem e tablet na mesa | Sischef; Saipos (totem) | Equipamento e o cartão da v2 |
| 5 | Balança | Sischef, Saipos | Equipamento |
| 6 | Catraca | Sischef | Equipamento |
| 7 | Venda de menu fechado, evento e experiência na reserva | Get In | Pagamento antecipado e regra de devolução |
| 8 | Várias lojas, com comparação | Get In, Sischef, Saipos | Banco de dados e acesso por loja |
| 9 | Conciliação com o banco e com a maquininha | Sischef | Extrato do banco |
| 10 | Área do contador e SPED | Sischef; Saipos envia o XML à contabilidade | A nota fiscal da v2 |
| 11 | Vários estoques, produção de receitas e pedido de compra | Sischef | Só trabalho nosso |
| 12 | Busca automática das notas dos fornecedores | Sischef | Certificado digital |
| 13 | Crédito pré-pago e limite de crédito do cliente | Sischef | Só trabalho nosso |
| 14 | Perguntar ao sistema "como foi setembro?" | Sischef | Uma IA escolhida pelo dono |
| 15 | Mapa de calor e auditoria de cancelamentos | Sischef | Só trabalho nosso |
| 16 | Acesso aos dados por outros programas (API documentada) | Sischef | Só trabalho nosso |

Suporte por telefone e treinamento também fazem parte do que os três vendem. Um kit aberto não oferece isso: quem usa precisa de alguém que cuide da instalação.

## Câmera: o que já decidimos

- Ela **avisa, nunca age**: não abre mesa nem fecha conta.
- O programa que acompanha o salão não grava nem envia a imagem. Só manda "mesa, quantas pessoas, mão levantada". O comando `foto`, usado uma vez para marcar as mesas, grava uma foto que você apaga depois.
- Não reconhece rosto e não distingue equipe de cliente.
- A casa precisa avisar com uma placa que há câmera e para que ela serve. Confirme as regras com quem cuida da parte jurídica.
- Detector previsto: MediaPipe Pose, do Google, que marca pontos do corpo e roda na própria máquina. Ainda não foi ligado a este projeto.
- A primeira coisa a medir: quantas vezes o detector perde uma pessoa sentada, por mesa e por horário.
