# Automatic Restaurant

**🇧🇷 [Português](README.md) · 🇺🇸 [English](README.en.md) · 🇪🇸 [Español](README.es.md)**

[![Automatic Restaurant](guia/assets/banner-en.jpg)](https://inematds.github.io/restaurante-automatico/guia/en/)

## What it is

A free system for your restaurant. Customers order on their phones, and the system automatically sends each order to the kitchen, adds it to the bill, and updates inventory. It handles check-in, the waitlist, tableside ordering, Pix payments at checkout, purchasing by supplier, and accounts payable. It’s for owners of small or midsize restaurants who want to try this workflow or run their own system. You’ll need a computer that stays on at the restaurant and someone to set it up. It doesn’t yet issue tax receipts and hasn’t been used in an actual restaurant.

## 📖 User guide

Full guide: **https://inematds.github.io/restaurante-automatico/guia/en/**

Build from scratch: **[PLAYBOOK.en.md](PLAYBOOK.en.md)** · Versions 1, 2, and 3: **[docs/VERSOES.md](docs/VERSOES.md)** (in Portuguese) · Commercial alternatives: **[docs/MERCADO.md](docs/MERCADO.md)** (in Portuguese) · The plan and the 10%: **[docs/PLANO.md](docs/PLANO.md)** (in Portuguese)

## Get started with your AI assistant

Paste this into Claude Code or Codex:

```text
Read the repository at https://github.com/inematds/restaurante-automatico (README, docs/PLANO.md, docs/VERSOES.md, and docs/CONFIGURAR.md). Explain in plain language what it does, what it doesn't do, and whether it's a good fit for my restaurant. Don't install or change anything until I say yes. Once I approve, download it to a folder on my computer, run the tests, start the demo, and walk me through each screen. Then ask me about my tables, menu items, recipes, and suppliers, and fill out the configuration with me.
```

## How much it costs

The guide and the kit are free, and the system doesn’t charge per order. To install it, you use Claude Code or Codex, which may require a subscription. You also need a computer you can leave running. Opening it to customers may come with hosting and web address costs: check the price on the official website.

- **🧠 AI:** Explains the kit, helps you install it, and fills in tables, dishes, and recipes with you. This uses up your plan’s limit. Once it’s set up, the system doesn’t use AI.
- **⚙️ Software, no AI:** The waitlist, orders, kitchen, check, Pix code, inventory, and data backup run on your computer with Python, without using AI.
- **🔌 External service:** None are required. Pix notifications from the bank and a connection to the reservation system are optional. Check with your bank to see if it charges for the notification.

## What’s in the kit

This kit helps you get orders placed on customers’ phones straight to the kitchen, the check, and your restaurant’s inventory, without anyone typing them in again. Here’s what you get:

**The restaurant system**

- **[Check-in and waitlist](web/entrada.js)**: welcomes customers through the QR code at the door, shows them an available table or holds their place on the waitlist, and alerts them on the open page.
- **[Ordering and check on the phone](web/mesa.js)**: shows the menu, sends the order to the kitchen, splits the check, and generates the Pix code for payment.
- **[Kitchen screen](web/cozinha.js)**: shows orders by table, with special requests and minutes waiting, and flags late orders.
- **[Dining room screen](web/salao.js)**: shows what to bring out, who called a server, the waitlist, and the tables to clean; it also enters orders for customers who don’t use a phone.
- **[Checkout screen](web/caixa.js)**: lists open checks and Pix payments to confirm with your bank, records card and cash payments, and reminds you which tax receipts to issue separately.
- **[Manager’s dashboard](web/painel.js)**: shows orders by stage, late orders, tables, and alerts, with sound while the page is open.
- **[Owner’s management](web/gestao.js)**: shows how much money is left at the end of the day, inventory, purchasing by supplier, bills to pay, and the cost of each dish.
- **[The program that ties it all together](restaurante)**: starts the system, opens a demo with made-up activity, and backs up your data when you tell it to.

**What comes with it**

- **[Example restaurant profile](exemplos/restaurante.json)**: includes made-up tables, dishes, recipes, inventory, and suppliers for you to replace with your own.
- **[Playbook](PLAYBOOK.en.md)**: teaches you how to build the system from scratch, step by step, with ready-made prompts for your AI and ways to check the results.
- **[Supporting texts](docs)**: explain the settings, the math behind the 10% discount, the systems on the market, and the plan for versions 2 and 3.
- **[Tests and simulated camera](tests)**: check the system’s rules and show table alerts using a fake camera; the real one is still planned.

---

## Technical setup

Requires Python 3.10 or later. No packages to install. Tested on Linux with Python 3.12.

```sh
git clone https://github.com/inematds/restaurante-automatico
cd restaurante-automatico
./restaurante demo
```

Open `http://127.0.0.1:8090/painel` and enter the password `TROQUE-gestao`. The demo uses sample data stored in a temporary folder.

To use your own data:

```sh
./restaurante iniciar --dados dados      # creates dados/restaurante.json with new passwords
# edit the file: name, Pix, tables, menu items, recipes, and suppliers
./restaurante servir --dados dados
./restaurante backup --dados dados --saida copias/hoje
```

Fields and variables: [docs/CONFIGURAR.md](docs/CONFIGURAR.md) (in Portuguese).

The passwords are in `dados/restaurante.json`. `token_equipe` opens “Porta,” “Cozinha,” “Salão,” and “Caixa.” `token_gestao` opens every screen.

| Screen | Address | Who uses it |
|---|---|---|
| “Porta” (door) | `/porta` | A tablet at the entrance displays a QR code that changes every 10 minutes |
| “Cozinha” (kitchen) | `/cozinha` | Kitchen staff |
| “Salão” (dining room) | `/salao` | Staff who serve food, respond to requests, and free up tables |
| “Caixa” (checkout) | `/caixa` | The cashier checks Pix payments, collects payment, and records the tax receipt |
| “Painel” (dashboard) | `/painel` | The manager tracks orders by stage, delays, tables, and alerts |
| “Gestão” (management) | `/gestao` | The owner reviews what’s left at the end of the day, purchases, invoices, bills, and menu item costs |
| “QR das mesas” (table QR codes) | `/qrcodes` | Staff print the table QR codes |

## The process from start to finish

| # | Step | Who does it | Command or screen |
|---|---|---|---|
| 1 | Enter tables, menu items, recipes, and suppliers | 🧠 You with AI | `./restaurante iniciar --dados dados` |
| 2 | Start the system | ⚙️ System | `./restaurante servir --dados dados --publico https://…` |
| 3 | Print the table QR codes | 🧠 You | `/qrcodes` |
| 4 | The customer checks in and gets a table or a spot on the waitlist | ⚙️ System | QR code from `/porta` |
| 5 | The customer orders. The kitchen gets the order, and the system updates the bill and inventory | ⚙️ System | Table QR code |
| 6 | Prepare and serve the food | 🧠 Staff | `/cozinha` and `/salao` |
| 7 | Track orders and alerts | 🧠 Manager | `/painel` |
| 8 | Verify Pix in the banking app, collect payment, and issue the tax receipt separately | 🧠 Cashier | `/caixa` |
| 9 | Clean and free up the table. The waitlist advances automatically | 🧠 Staff, ⚙️ System | `/salao` |
| 10 | Make purchases, record supplier invoices, and pay bills | 🧠 Owner | `/gestao` |
| 11 | Back up the data daily | ⚙️ Computer’s task scheduler | `./restaurante backup …` |

No step uses paid AI or paid services. AI only helps with installation and setup.

## Tests

```sh
python3 -m unittest                      # 52 tests
```

The tests cover check-in, the waitlist, table codes, orders, items going out of stock, two phones ordering the last portion, duplicate Pix payments and overpayments, coupons, supplier invoices, end-of-day closing, permissions, the dashboard, and camera alerts. QR code scanning and image cropping require OpenCV. Those tests are skipped when it’s unavailable.

Two browser walkthroughs use [Playwright](https://playwright.dev). If Playwright is outside this folder, set `PLAYWRIGHT=/caminho/node_modules/playwright`:

```sh
node tests/navegador.mjs http://127.0.0.1:8090 TROQUE-gestao pasta-dos-prints
node tests/painel.mjs    http://127.0.0.1:8090 TROQUE-gestao TROQUE-camera pasta-dos-prints
```

Run each one on a fresh demo instance. The second uses the screenshots from the first and needs short camera timings. Copy `exemplos/restaurante.json` to a folder, set `chegou_seg` to 3, `vazia_min` to 0.08, and `mao_seg` to 1, then start the demo with `./restaurante demo --dados <pasta>`.

## What version 1 doesn’t do

- **It doesn’t issue tax receipts.** The checkout screen lists which receipts need to be issued. You issue them separately. This is planned for v2.
- **It can’t confirm Pix payments automatically** without notifications from a bank. For now, the cashier checks the banking app.
- **It doesn’t take card payments on screen**, accept iFood orders, or handle delivery.
- **The camera can’t detect people yet.** The rules and alerts are in place and were tested with a simulated camera. The person detector still needs to be connected.
- **Alerts on “Painel” only sound while the page is open.**
- The integration with [reserva-restaurante](https://github.com/inematds/reserva-restaurante) was tested only with a simulated server.
- The screens are available only in Portuguese, and payments use Brazil’s Pix system.
- It hasn’t been tested on Windows or used in an actual restaurant.

## Security

The server listens only on the computer running it. For phone access, see [Enable access from phones](docs/CONFIGURAR.md#abrir-para-os-celulares) (in Portuguese). Staff and management have separate passwords. The camera has its own dedicated key. Customers can only see how many portions they can still order, up to 50. Costs and stock levels remain private.

## License

[MIT](LICENSE). Free and open source, on [INEMA.CLUB](https://inema.club).