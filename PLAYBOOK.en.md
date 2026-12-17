# Playbook: Build the Automatic Restaurant from scratch

## 1. What you’ll build

Orders placed on a phone go straight to the kitchen, the bill, and inventory. The system runs on a computer at the restaurant using Python. It opens in a browser and requires no extra packages.

```text
 door QR code ─► check-in ─► table free? ─ yes ─► table opened + 4-digit code
                              └─ no ──► waitlist ─► called when a table is freed
 table QR code ─► order ─┬─► kitchen ─► dining room (bring) ─► delivered
                         ├─► check ─► Pix / checkout ─► coupon ─► table to clean ─► free
                         └─► inventory ─► shopping list ─► supplier invoice ─► bills to pay
 all of it ─► manager dashboard (stages, delays, alerts)
```

## 2. What you need

| Item | Purpose | Cost |
|---|---|---|
| Linux or macOS with Python 3.10+ and git | Run the system | Free |
| Claude Code or Codex | Write the components with you | Your subscription |
| Node and Playwright | Browser testing only | Free |
| OpenCV (`opencv-python`) | Two tests and the v2 camera only | Free |

Tested on Linux with Python 3.12. Windows has yet to be tested.

## 3. Final directory tree

```text
restaurante              command: iniciar, servir, demo, backup
src/base.py              rules: check-in, table, order, check, kitchen, checkout, inventory
src/salao_ao_vivo.py     manager dashboard and camera alerts
src/servidor.py          addresses, passwords and screens
src/qr.py                draws the QR code
src/pix.py               builds the Pix copy-and-paste code
src/reservas.py          optional link to reserva-restaurante
src/demo.py              made-up activity
web/                     one screen per file (.html + .js) and app.css
camera/                  version 2: rules, simulator and camera reading
exemplos/restaurante.json   sample restaurant
tests/                   52 tests and 2 browser walkthroughs
```

## 4. Steps

**The tests are the contract.** Copy the tests and the sample configuration. Have the AI write the code until the tests pass. You can also copy the finished files from the `modelo` directory.

### Step 1. Set up the directory, tests, and reference repo

Start with a clear target. 🧠 You do this.

```sh
git clone https://github.com/inematds/restaurante-automatico modelo
mkdir meu-restaurante && cd meu-restaurante && git init
mkdir src web camera
cp -r ../modelo/tests ../modelo/exemplos ../modelo/VERSION ../modelo/.gitignore .
touch src/__init__.py
```

Check that `ls` prints “`VERSION  camera  exemplos  src  tests  web`”.

### Step 2. Add copy-and-paste Pix payments and QR codes

Build two small pieces that are easy to verify. 🤖 The AI does this.

```text
Write src/pix.py and src/qr.py in Python using only the standard library.
pix.py: Implement copia_e_cola(chave, nome, cidade, centavos, txid) in static BR Code format with crc16 (CCITT, initial value FFFF).
qr.py: Implement svg(texto) to return a QR code as SVG. Use byte mode, error correction level M, and versions 1 to 10. Raise ValueError if the text is too long.
```

BR Code is the Pix text format. crc16 is the checksum at the end. Error correction level M determines how much of a QR code can be obscured while it remains readable.

Copy the finished files with `cp ../modelo/src/pix.py ../modelo/src/qr.py src/`.

Check that `python3 -c "from src import pix; print(pix.crc16('123456789'))"` prints “`29B1`”.

### Step 3. Implement the rules

Build the logic that powers the screens. 🤖 The AI does this.

```text
Read tests/apoio.py, tests/test_cliente.py, tests/test_bastidores.py, tests/test_camera.py, and exemplos/restaurante.json.
Write src/base.py with the Restaurante class and the Erro(status, codigo, **extra) exception. Also write src/reservas.py and
src/salao_ao_vivo.py, which provides the class that Restaurante inherits from. Use sqlite3 and only the standard library.
Rules: store money as whole cents and inventory in base units. Make every change inside a transaction and roll back everything
on error. Accept a clock so tests can advance time. The camera only sends alerts. It never changes a table or bill.
Keep the tests unchanged. Run them until they pass.
```

Copy the finished files with `cp ../modelo/src/base.py ../modelo/src/reservas.py ../modelo/src/salao_ao_vivo.py src/`.

The transaction commits all changes together and rolls them back on error.

```python
self.db.execute('BEGIN IMMEDIATE')
try:
    yield
except BaseException:
    self.db.execute('ROLLBACK')
    raise
self.db.execute('COMMIT')
```

Check that `python3 -m unittest tests.test_cliente tests.test_bastidores` reports “`Ran 27 tests`” and “`OK`”.

### Step 4. Build the server and screens

Open the system in a browser and give each role its own password. 🤖 The AI does this.

```text
Read tests/test_servidor.py. Write src/servidor.py using http.server (criar(casa, host, porta, publico, segredo_pix)).
Build the screens in web/ with one .html and .js pair per screen. Use plain JavaScript.
Rules: insert all customer input into the page with textContent. Use separate passwords for staff and management. Keep costs
and inventory hidden from customers. Disable the button while it submits. Keep the screen from redrawing while someone types.
Keep the tests unchanged. Run them until they pass.
```

`textContent` inserts plain text into the page, preventing code injection through names or order notes.

Copy the finished files with `cp ../modelo/src/servidor.py src/ && cp ../modelo/web/* web/`.

Check that `python3 -m unittest tests.test_servidor` reports “`Ran 9 tests`” and “`OK`”.

### Step 5. Simulate the camera for version 2

Get alerts working before connecting a camera. 🤖 The AI does this.

```text
Read tests/test_camera.py. Write camera/regras.py to identify who's at each table and who raised a hand, camera/olho.py
to read the camera and send only table, people, and raised-hand data, and camera/simular.py. Monitoring never saves or sends images.
Do not download or load a model. Accept the detector as a dependency.
```

Copy the finished files with `cp ../modelo/camera/*.py camera/`.

Check that `python3 -m unittest` reports “`Ran 52 tests`” and “`OK`”. It also reports “`skipped=2`” if OpenCV is unavailable.

### Step 6. Add the command and demo

Start the system with one command. 🤖 The AI does this.

```text
Write the "restaurante" executable with the iniciar, servir, demo, and backup commands. Write src/demo.py to simulate a day
at the restaurant using the same rules. Have iniciar generate new passwords without overwriting existing files. Have servir
reject the sample passwords.
```

Copy the finished files with `cp ../modelo/restaurante . && cp ../modelo/src/demo.py src/`.

Check 1. `./restaurante demo` prints “`Cantina Exemplo no ar em http://127.0.0.1:8090`”. Open `/painel` at that address and enter `TROQUE-gestao`. You should see three open orders. Press Ctrl+C to stop.

Check 2. `./restaurante iniciar --dados dados` prints “`Criado dados/restaurante.json. …`”.

### Step 7. Enter your own data

Replace “Cantina Exemplo” with your restaurant. 🧠 You do this with the AI.

```text
Read exemplos/restaurante.json and ask me for one thing at a time: tables and seating, dishes and prices, each recipe in grams,
suppliers, and the Pix key. Write the answers to dados/restaurante.json. Do not make up any values.
```

Replace all the sample data **before** the first launch. The system reads initial inventory quantities and costs only on that first launch.

Check that `./restaurante servir --dados dados` prints “`<nome da sua casa> no ar em http://127.0.0.1:8090`”. If it says “Cantina Exemplo”, the file still contains the sample data.

The screens ask for a password. Both passwords are in `dados/restaurante.json`.

| Password | Screens |
|---|---|
| `token_equipe` | `/porta`, `/cozinha`, `/salao`, `/caixa` |
| `token_gestao` | All of the above, plus `/painel`, `/gestao`, and `/qrcodes` |

### Step 8. Open the system on a phone

Connect from a phone over the restaurant’s Wi-Fi. 🧠 You do this.

```sh
hostname -I          # shows the computer's address, for example 192.168.0.10
./restaurante servir --dados dados --host 0.0.0.0 --publico http://192.168.0.10:8090
```

First, press Ctrl+C to stop the system from Step 7. If several addresses appear, use the first one that starts with `192.168.` or `10.`; on macOS, use `ipconfig getifaddr en0`. Replace `192.168.0.10` with your address. Use this setup for rehearsals only. Without HTTPS, indicated by the browser’s padlock, network traffic is unencrypted. Before serving customers, read [Allow access from phones](docs/CONFIGURAR.md#abrir-para-os-celulares) (in Portuguese).

On a phone connected to the same Wi-Fi, check that `http://192.168.0.10:8090` shows your restaurant’s name. If the page fails to load, the computer’s firewall may be blocking port 8090.

### Step 9. Do a practice run

Find problems before customers arrive. 🧠 You and your team do this. Scan the entrance QR code with two phones. Place an order, cook it, bring it to the table, pay, and free up the table. Write down where anyone gets stuck.

Check that “Gestão” shows the practice bill and that inventory levels went down.

## 5. Schedule backups and startup

Use `crontab -e` to schedule a daily backup at 4 a.m.

```text
0 4 * * * cd $HOME/meu-restaurante && ./restaurante backup --dados dados --saida copias/$(date +\%F) >> copias.log 2>&1
```

Check that `tail -1 copias.log` shows “`Cópia em copias/…`”. To stop daily backups, delete the line from the `crontab`. To restore a backup, stop the system and copy the two backup files (`restaurante.json` and `restaurante.sqlite3`) into a new directory. Use that directory in place of `dados`. Run the system once before making the first backup.

To start the system when the computer boots, ask your AI to write a systemd service using the command from Step 7. systemd is the Linux program that starts services automatically. This repository doesn’t include a ready-made service.

## 6. Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| “Este código venceu” at check-in | An old photo of the entrance QR code | Scan the QR code currently on the screen |
| “`null`” on the screen | An optional value was rendered as text | Use the `trocar` function in `web/app.js` |
| Occupied-table alert during cleanup | The camera can’t tell staff from customers | Ignore occupancy when a table is marked for cleaning |
| “`Troque token_equipe…`” when running `servir` | Sample passwords | Use `./restaurante iniciar` |
| The phone can’t open the address | The system only listens on the host computer | Follow Step 8 |
| “`Address already in use`” | Another program is using port 8090 | Start with `--porta 8091` |
| An old table or dish still appears on screen | It was removed from the configuration while a table was open | Close the tables and restart the system |

See the full list in [FALHAS.md](FALHAS.md) (in Portuguese).

## 7. Next steps

See what’s planned for v2 and v3 in [docs/VERSOES.md](docs/VERSOES.md) (in Portuguese). For each item, write the test first, then write the code. With different configuration data, the same rules work for snack bars, coffee shops, and food courts.