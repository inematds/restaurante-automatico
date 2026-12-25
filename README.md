# Restaurante automático

**🇧🇷 [Português](README.md) · 🇺🇸 [English](README.en.md) · 🇪🇸 [Español](README.es.md)**

[![Restaurante automático](guia/assets/banner.jpg)](https://inematds.github.io/restaurante-automatico/guia/)

## O que é

Um sistema gratuito para o seu restaurante em que o cliente pede pelo celular e o pedido chega sozinho à cozinha, à conta e ao estoque. Ele cuida da entrada e da fila, do pedido na mesa, do caixa com Pix, das compras por fornecedor e das contas a pagar. Serve para o dono de uma casa pequena ou média que quer testar esse jeito de trabalhar ou ter um sistema próprio. Precisa de um computador ligado na casa e de alguém que cuide da instalação. Ainda não emite nota fiscal e ainda não foi usado num restaurante de verdade.

## 📖 Guia de uso

Guia completo: **https://inematds.github.io/restaurante-automatico/guia/**

Construir do zero: **[PLAYBOOK.md](PLAYBOOK.md)** · Versões 1, 2 e 3: **[docs/VERSOES.md](docs/VERSOES.md)** · Sistemas prontos do mercado: **[docs/MERCADO.md](docs/MERCADO.md)** · O plano e os 10%: **[docs/PLANO.md](docs/PLANO.md)**

## Para começar com a sua IA

Cole no Claude Code ou no Codex:

```text
Leia o repositório https://github.com/inematds/restaurante-automatico (README, docs/PLANO.md, docs/VERSOES.md e docs/CONFIGURAR.md). Explique em linguagem simples o que ele faz, o que não faz e se serve para o meu restaurante. Não instale nem mude nada antes do meu sim. Com o meu sim, baixe numa pasta minha, rode os testes, ligue a demonstração e me mostre cada tela. Depois me pergunte as mesas, os pratos, as receitas e os fornecedores e preencha a configuração comigo.
```

## Quanto custa

O guia e o kit são gratuitos, e o sistema não cobra por pedido. Para instalar, você usa o Claude Code ou o Codex, que podem exigir assinatura. Precisa também de um computador ligado. Abrir para os clientes pode ter custo de servidor e endereço: confira o preço no site oficial.

- **🧠 IA:** Explica o kit, ajuda a instalar e preenche mesas, pratos e receitas com você. Isso gasta o limite do seu plano. Depois de pronto, o sistema não usa IA.
- **⚙️ Programa, sem IA:** Fila, pedidos, cozinha, conta, código Pix, estoque e cópia dos dados rodam no seu computador com Python, sem gastar IA.
- **🔌 Serviço externo:** Nenhuma é obrigatória. Aviso de Pix do banco e ligação com o sistema de reservas são opcionais. Veja com o banco se ele cobra pelo aviso.

## O que vem no kit

Este kit serve para o pedido feito no celular do cliente chegar sozinho à cozinha, à conta e ao estoque do seu restaurante, sem ninguém digitar de novo. Para isso, você recebe:

**O sistema do restaurante**

- **[Entrada e fila](web/entrada.js)**: recebe o cliente pelo QR da porta, indica a mesa livre ou guarda a vez na fila e avisa na página aberta.
- **[Pedido e conta no celular](web/mesa.js)**: mostra o cardápio, manda o pedido à cozinha, divide a conta e gera o código Pix para pagar.
- **[Tela da cozinha](web/cozinha.js)**: mostra os pedidos por mesa, com observações e minutos de espera, e marca os atrasados.
- **[Tela do salão](web/salao.js)**: mostra o que levar, quem chamou, a fila e as mesas a limpar; também lança pedido de quem não usa celular.
- **[Tela do caixa](web/caixa.js)**: lista contas abertas e Pix a conferir no banco, registra cartão e dinheiro e lembra as notas a emitir por fora.
- **[Painel do gerente](web/painel.js)**: mostra os pedidos por etapa, os atrasos, as mesas e os avisos, com som enquanto a página está aberta.
- **[Gestão do dono](web/gestao.js)**: mostra a sobra do dia, o estoque, as compras por fornecedor, as contas a pagar e o custo de cada prato.
- **[Programa que liga tudo](restaurante)**: liga o sistema, abre uma demonstração com movimento inventado e copia os dados quando você manda.

**O que vem junto**

- **[Ficha da casa de exemplo](exemplos/restaurante.json)**: traz mesas, pratos, receitas, estoque e fornecedores inventados, para você trocar pelos seus.
- **[Playbook](PLAYBOOK.md)**: ensina a construir o sistema do zero, passo a passo, com pedidos prontos para a sua IA e como conferir.
- **[Textos de apoio](docs)**: explicam os ajustes, a conta dos 10% de desconto, os sistemas do mercado e o plano das versões 2 e 3.
- **[Testes e câmera simulada](tests)**: conferem as regras do sistema e mostram os avisos de mesa com uma câmera de mentira; a real é plano.

---

## Instalação técnica

Precisa de Python 3.10 ou mais novo. Não instala nenhum pacote. Testado em Linux com Python 3.12.

```sh
git clone https://github.com/inematds/restaurante-automatico
cd restaurante-automatico
./restaurante demo
```

Abra `http://127.0.0.1:8090/painel`, com a senha `TROQUE-gestao`. O movimento é inventado e fica numa pasta temporária.

Para usar com os seus dados:

```sh
./restaurante iniciar --dados dados      # cria dados/restaurante.json com senhas novas
# edite o arquivo: nome, Pix, mesas, pratos, receitas e fornecedores
./restaurante servir --dados dados
./restaurante backup --dados dados --saida copias/hoje
```

Campos e variáveis: [docs/CONFIGURAR.md](docs/CONFIGURAR.md).

As senhas estão em `dados/restaurante.json`: `token_equipe` abre Porta, Cozinha, Salão e Caixa; `token_gestao` abre tudo.

| Tela | Endereço | Quem usa |
|---|---|---|
| Porta | `/porta` | Um tablet na entrada mostra o QR, que muda a cada 10 minutos |
| Cozinha | `/cozinha` | Quem prepara |
| Salão | `/salao` | Quem leva o prato, atende chamado e libera a mesa |
| Caixa | `/caixa` | Quem confere o Pix, recebe e registra a nota |
| Painel | `/painel` | Gerente: pedidos por etapa, atrasos, mesas e avisos |
| Gestão | `/gestao` | Dono: sobra do dia, compras, notas, contas e custo dos pratos |
| QR das mesas | `/qrcodes` | Para imprimir |

## O processo, do início ao fim

| # | Passo | Quem faz | Comando ou tela |
|---|---|---|---|
| 1 | Preencher mesas, pratos, receitas e fornecedores | 🧠 você com a IA | `./restaurante iniciar --dados dados` |
| 2 | Ligar o sistema | ⚙️ programa | `./restaurante servir --dados dados --publico https://…` |
| 3 | Imprimir o QR das mesas | 🧠 você | `/qrcodes` |
| 4 | O cliente entra, recebe a mesa ou a vez na fila | ⚙️ programa | QR da `/porta` |
| 5 | O cliente pede; a cozinha, a conta e o estoque recebem | ⚙️ programa | QR da mesa |
| 6 | Preparar e levar | 🧠 equipe | `/cozinha` e `/salao` |
| 7 | Acompanhar pedidos e avisos | 🧠 gerente | `/painel` |
| 8 | Conferir o Pix no banco, receber e emitir a nota por fora | 🧠 caixa | `/caixa` |
| 9 | Limpar e liberar a mesa; a fila anda sozinha | 🧠 equipe, ⚙️ programa | `/salao` |
| 10 | Comprar, dar entrada na nota do fornecedor e pagar | 🧠 dono | `/gestao` |
| 11 | Copiar os dados todo dia | ⚙️ agendador do computador | `./restaurante backup …` |

Nenhum passo usa IA paga ou serviço pago. A IA só ajuda a instalar e a preencher.

## Testes

```sh
python3 -m unittest                      # 52 testes
```

Cobrem entrada, fila, código da mesa, pedido, estoque que acaba, dois celulares no último prato, Pix repetido e a mais, cupom, nota do fornecedor, fechamento do dia, permissões, painel e avisos da câmera. A leitura do QR e o recorte da imagem só rodam se houver OpenCV; sem ele, são pulados.

Dois percursos no navegador usam o [Playwright](https://playwright.dev). Se ele não estiver nesta pasta, aponte com `PLAYWRIGHT=/caminho/node_modules/playwright`:

```sh
node tests/navegador.mjs http://127.0.0.1:8090 TROQUE-gestao pasta-dos-prints
node tests/painel.mjs    http://127.0.0.1:8090 TROQUE-gestao TROQUE-camera pasta-dos-prints
```

Rode cada um numa demonstração recém-ligada. O segundo usa os prints do primeiro e precisa de tempos de câmera curtos: copie `exemplos/restaurante.json` para uma pasta, mude `chegou_seg` para 3, `vazia_min` para 0.08 e `mao_seg` para 1, e ligue com `./restaurante demo --dados <pasta>`.

## O que a versão 1 não faz

- **Não emite nota fiscal.** O caixa lista as notas a emitir; a emissão é por fora. Planejado para a v2.
- **Não confirma o Pix sozinho** sem um banco que avise. Até lá, o caixa confere no aplicativo do banco.
- **Não recebe cartão pela tela**, não recebe pedido do iFood e não cuida de entrega.
- **A câmera ainda não vê.** As regras e os avisos existem e foram testados com uma câmera simulada. Falta ligar o detector de pessoas.
- **Os avisos do Painel tocam só com a página aberta.**
- A ligação com o [reserva-restaurante](https://github.com/inematds/reserva-restaurante) foi testada só com um servidor simulado.
- As telas estão só em português, e o pagamento é o Pix, do Brasil.
- Não foi testado em Windows nem usado num restaurante de verdade.

## Segurança

Escuta só na própria máquina. Para os celulares, veja [Abrir para os celulares](docs/CONFIGURAR.md#abrir-para-os-celulares). Há uma senha para a equipe e outra para a gestão; a câmera tem uma chave que só serve para ela. O cliente não recebe custo nem estoque; o cardápio informa só quantas porções ainda dá para pedir, até 50.

## Licença

[MIT](LICENSE). Grátis e aberto, no [INEMA.CLUB](https://inema.club).
