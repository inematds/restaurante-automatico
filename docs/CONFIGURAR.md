# Configurar

Tudo fica em `dados/restaurante.json`, criado pelo `./restaurante iniciar`. Dinheiro é em centavos; estoque, em gramas (`g`), mililitros (`ml`) ou unidades (`un`).

| Campo | Para que serve |
|---|---|
| `nome`, `pix` | Nome da casa, chave Pix, nome e cidade do recebedor |
| `token_equipe` | Senha das telas Porta, Cozinha, Salão e Caixa |
| `token_gestao` | Senha do Painel e da Gestão. Abre também as telas da equipe |
| `atendimento.taxa_servico_pct` | Taxa de serviço. Padrão 0; o cliente pode tirar |
| `atendimento.desconto_qr_pct` | Desconto para quem pede pelo celular. Padrão 0; a ideia original é 10 |
| `atendimento.cupom_volta_pct`, `cupom_validade_dias` | Cupom para a próxima visita. Padrão 5% por 30 dias |
| `entrada.porta_gira_min` | De quantos em quantos minutos o QR da porta muda |
| `entrada.espera_chamada_min` | Quanto a mesa espera por quem foi chamado na fila |
| `mesas`, `fornecedores`, `insumos`, `pratos` | O cadastro. Em `pratos`, `ficha` é a receita: quanto cada prato gasta de cada insumo |
| `camera` | **Versão 2, em preparo.** Apague o bloco se não for usar |

O cadastro é lido ao ligar: preço e receita mudam, mas o estoque guardado nunca é sobrescrito.

## Variáveis de ambiente (opcionais)

| Variável | Para que serve |
|---|---|
| `RESERVAS_URL`, `RESERVAS_TOKEN` | Liga ao projeto [reserva-restaurante](https://github.com/inematds/reserva-restaurante): reconhece quem reservou e guarda a mesa. Testado só com um servidor simulado |
| `PIX_SEGREDO` | Aceita o aviso de pagamento do banco em `POST /api/pix/aviso`, com o cabeçalho `X-Segredo` e o corpo `{"txid": "...", "valor": 1400}` |

## Abrir para os celulares

O sistema escuta só na própria máquina. Para os celulares abrirem, ponha um servidor com HTTPS na frente e diga o endereço:

```sh
./restaurante servir --dados dados --publico https://pedidos.suacasa.com.br
```

Depois abra `/qrcodes`, imprima e cole um cartão em cada mesa.

## Câmera (versão 2, em preparo)

Para ver os avisos sem câmera, com a demonstração ligada:

```sh
CAMERA_TOKEN=TROQUE-camera python3 camera/simular.py http://127.0.0.1:8090 m2:2 m5:4:mao --segundos 20
```

Abra o Painel: a mesa 2 aparece com gente sem entrada, e a mesa 5 chamando. `camera/olho.py` é o programa que vai ler a câmera real. Ele ainda não foi testado com imagem de verdade.

| Campo de `camera` | Padrão |
|---|---|
| `chegou_seg` | 15 segundos com gente para avisar que chegaram |
| `vazia_min` | 5 minutos vazia para avisar que todos saíram |
| `mao_seg` | 2 segundos de mão levantada para virar chamado |
| `sem_sinal_seg` | 30 segundos sem leitura para mostrar "câmera sem sinal" |
