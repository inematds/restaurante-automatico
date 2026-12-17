# Playbook: construir o restaurante automático do zero

## 1. O que você vai construir

Um sistema em que o pedido feito no celular chega sozinho à cozinha, à conta e ao estoque. Ele roda num computador da casa, em Python, sem instalar pacotes, e abre no navegador.

```text
 QR da porta ─► entrada ─► mesa livre? ─ sim ─► mesa aberta + código de 4 números
                               └─ não ─► fila ─► chama quando a mesa é liberada
 QR da mesa ─► pedido ─┬─► cozinha ─► salão (levar) ─► entregue
                       ├─► conta ─► Pix / caixa ─► cupom ─► mesa para limpar ─► livre
                       └─► estoque ─► lista de compras ─► nota do fornecedor ─► contas a pagar
 tudo isso ─► painel do gerente (etapas, atrasos, avisos)
```

## 2. O que você precisa

| Item | Para quê | Custo |
|---|---|---|
| Linux ou macOS com Python 3.10+ e git | Rodar o sistema | grátis |
| Claude Code ou Codex | Escrever as partes com você | a sua assinatura |
| Node e Playwright | Só para o teste no navegador | grátis |
| OpenCV (`opencv-python`) | Só para dois testes e para a câmera da v2 | grátis |

Testado em Linux, Python 3.12. No Windows não foi testado.

## 3. A árvore final

```text
restaurante              comando: iniciar, servir, demo, backup
src/base.py              regras: entrada, mesa, pedido, conta, cozinha, caixa, estoque
src/salao_ao_vivo.py     painel do gerente e avisos da câmera
src/servidor.py          endereços, senhas e telas
src/qr.py                desenha o QR
src/pix.py               monta o Pix copia e cola
src/reservas.py          ligação opcional com o reserva-restaurante
src/demo.py              movimento inventado
web/                     uma tela por arquivo (.html + .js) e app.css
camera/                  versão 2: regras, simulador e leitura da câmera
exemplos/restaurante.json   casa de exemplo
tests/                   52 testes e 2 percursos no navegador
```

## 4. Os passos

A ideia é esta: **os testes são o contrato**. Você copia os testes e o exemplo, e a IA escreve o código até eles passarem. Se preferir não usar IA, copie o arquivo pronto da pasta `modelo`.

### Passo 1. Pasta, contrato e modelo

Objetivo: começar com o alvo definido. Quem faz: 🧠 você.

```sh
git clone https://github.com/inematds/restaurante-automatico modelo
mkdir meu-restaurante && cd meu-restaurante && git init
mkdir src web camera
cp -r ../modelo/tests ../modelo/exemplos ../modelo/VERSION ../modelo/.gitignore .
touch src/__init__.py
```

Conferência: `ls` → `VERSION  camera  exemplos  src  tests  web`

### Passo 2. O Pix copia e cola e o QR

Objetivo: duas peças pequenas, fáceis de conferir. Quem faz: 🤖 IA.

```text
Escreva src/pix.py e src/qr.py em Python, só com a biblioteca padrão.
pix.py: copia_e_cola(chave, nome, cidade, centavos, txid) no formato BR Code estático, com crc16 (CCITT, início FFFF).
qr.py: svg(texto) que devolve um QR em SVG, modo byte, correção M, versões 1 a 10; texto longo demais dá ValueError.
```

BR Code é o formato do texto do Pix, e crc16 é o código de conferência no fim dele. Correção M é quanto do QR pode estar sujo e ainda ser lido.

Arquivos prontos: `cp ../modelo/src/pix.py ../modelo/src/qr.py src/`

Conferência: `python3 -c "from src import pix; print(pix.crc16('123456789'))"` → `29B1`

### Passo 3. As regras

Objetivo: toda a lógica, sem tela. Quem faz: 🤖 IA.

```text
Leia tests/apoio.py, tests/test_cliente.py, tests/test_bastidores.py, tests/test_camera.py e exemplos/restaurante.json.
Escreva src/base.py com a classe Restaurante e o erro Erro(status, codigo, **extra); src/reservas.py; e src/salao_ao_vivo.py,
que a classe Restaurante herda. Use sqlite3 e só a biblioteca padrão.
Regras: dinheiro em centavos inteiros; estoque na unidade base; toda mudança dentro de uma transação, e erro desfaz tudo;
a hora vem de um relógio passado por fora, para os testes andarem no tempo; a câmera só avisa, nunca muda mesa nem conta.
Não altere os testes. Rode os testes até passar.
```

Arquivos prontos: `cp ../modelo/src/base.py ../modelo/src/reservas.py ../modelo/src/salao_ao_vivo.py src/`

O trecho que mais importa é a transação, que grava tudo ou não grava nada:

```python
self.db.execute('BEGIN IMMEDIATE')
try:
    yield
except BaseException:
    self.db.execute('ROLLBACK')
    raise
self.db.execute('COMMIT')
```

Conferência: `python3 -m unittest tests.test_cliente tests.test_bastidores` → `Ran 27 tests` e `OK`

### Passo 4. O servidor e as telas

Objetivo: abrir no navegador, com senha por papel. Quem faz: 🤖 IA.

```text
Leia tests/test_servidor.py. Escreva src/servidor.py com http.server (criar(casa, host, porta, publico, segredo_pix)) e as
telas em web/, uma por arquivo .html + .js, em JavaScript puro.
Regras: todo texto do cliente entra na página por textContent; senha da equipe e senha da gestão separadas; custo e estoque
nunca vão para o cliente; botão trava enquanto envia; a tela não se redesenha enquanto alguém digita.
Não altere os testes. Rode os testes até passar.
```

`textContent` escreve texto puro na página, para ninguém injetar código pelo nome ou pela observação.

Arquivos prontos: `cp ../modelo/src/servidor.py src/ && cp ../modelo/web/* web/`

Conferência: `python3 -m unittest tests.test_servidor` → `Ran 9 tests` e `OK`

### Passo 5. A câmera simulada (preparo da versão 2)

Objetivo: os avisos funcionando antes de ligar uma câmera. Quem faz: 🤖 IA.

```text
Leia tests/test_camera.py. Escreva camera/regras.py (quais pessoas são de cada mesa e quem levantou a mão), camera/olho.py
(lê a câmera e manda só mesa, pessoas e mão) e camera/simular.py. Nenhuma imagem é gravada nem enviada no acompanhamento.
Não baixe nem carregue modelo: o detector entra por fora.
```

Arquivos prontos: `cp ../modelo/camera/*.py camera/`

Conferência: `python3 -m unittest` → `Ran 52 tests` e `OK` (com `skipped=2` se não houver OpenCV)

### Passo 6. O comando e a demonstração

Objetivo: ligar com uma linha. Quem faz: 🤖 IA.

```text
Escreva o executável "restaurante" com os comandos iniciar, servir, demo e backup, e src/demo.py, que cria um dia de movimento
usando as mesmas regras. iniciar gera senhas novas e não sobrescreve; servir recusa as senhas de exemplo.
```

Arquivos prontos: `cp ../modelo/restaurante . && cp ../modelo/src/demo.py src/`

Conferência 1: `./restaurante demo` → `Cantina Exemplo no ar em http://127.0.0.1:8090`. Abra `/painel` nesse endereço, com a senha `TROQUE-gestao`, e veja três pedidos em aberto. Pare com Ctrl+C.

Conferência 2: `./restaurante iniciar --dados dados` → `Criado dados/restaurante.json. …`

### Passo 7. Os seus dados

Objetivo: a sua casa no lugar da Cantina Exemplo. Quem faz: 🧠 você com a IA.

```text
Leia exemplos/restaurante.json e me pergunte, uma coisa por vez: as mesas e os lugares, os pratos e preços, a receita de cada
prato em gramas, os fornecedores e a chave Pix. Escreva em dados/restaurante.json. Não invente nenhum valor.
```

Troque tudo **antes** de ligar pela primeira vez. As quantidades e os custos do estoque só são lidos nessa primeira vez.

Conferência: `./restaurante servir --dados dados` → `<nome da sua casa> no ar em http://127.0.0.1:8090`. Se aparecer "Cantina Exemplo", o arquivo não foi trocado.

As telas pedem senha. Ela está em `dados/restaurante.json`:

| Senha | Telas |
|---|---|
| `token_equipe` | `/porta`, `/cozinha`, `/salao`, `/caixa` |
| `token_gestao` | as mesmas, mais `/painel`, `/gestao` e `/qrcodes` |

### Passo 8. O celular enxergar o sistema

Objetivo: abrir no celular, pelo Wi-Fi da casa. Quem faz: 🧠 você.

```sh
hostname -I          # mostra o endereço do computador, por exemplo 192.168.0.10
./restaurante servir --dados dados --host 0.0.0.0 --publico http://192.168.0.10:8090
```

Antes, pare com Ctrl+C o sistema ligado no passo 7. Se aparecerem vários endereços, use o primeiro que comece com `192.168.` ou `10.`; no macOS, o comando é `ipconfig getifaddr en0`. Troque `192.168.0.10` pelo seu. Serve só para ensaiar: sem HTTPS (o cadeado do navegador), a conversa não é cifrada. Para receber clientes, leia [Abrir para os celulares](docs/CONFIGURAR.md#abrir-para-os-celulares).

Conferência: no celular, no mesmo Wi-Fi, `http://192.168.0.10:8090` mostra o nome da sua casa. Não abriu? O computador pode ter um bloqueio de rede (firewall) na porta 8090.

### Passo 9. Uma noite de ensaio

Objetivo: achar o que não serve antes do cliente. Quem faz: 🧠 você e a equipe. Entre pelo QR da porta com dois celulares, peça, cozinhe, leve, pague e libere a mesa. Anote onde alguém travou.

Conferência: a Gestão mostra a conta do ensaio, e o estoque baixou.

## 5. Agendar e acompanhar

Cópia diária às 4 h, pelo `crontab -e`:

```text
0 4 * * * cd $HOME/meu-restaurante && ./restaurante backup --dados dados --saida copias/$(date +\%F) >> copias.log 2>&1
```

Rodou? `tail -1 copias.log` mostra `Cópia em copias/…`. Para parar, apague a linha do `crontab`. Para restaurar, desligue o sistema e copie os dois arquivos da cópia (`restaurante.json` e `restaurante.sqlite3`) para uma pasta nova, usada no lugar de `dados`. Faça a primeira cópia só depois de ligar o sistema uma vez.

Para o sistema ligar junto com o computador, peça à sua IA um serviço do systemd, o programa do Linux que liga outros sozinho, com o comando do passo 7. Este repositório não traz esse serviço pronto.

## 6. Quando der errado

| Sinal | Causa | Correção |
|---|---|---|
| "Este código venceu" na entrada | Foto antiga do QR da porta | Leia o QR que está na tela agora |
| A palavra `null` na tela | Pedaço opcional escrito como texto | Use a função `trocar` de `web/app.js` |
| Alarme de mesa ocupada na limpeza | A câmera não distingue equipe de cliente | Gente em mesa a limpar não gera aviso |
| `Troque token_equipe…` ao servir | Senhas de exemplo | Use `./restaurante iniciar` |
| Celular não abre o endereço | O sistema escuta só na própria máquina | Passo 8 |
| `Address already in use` | Outro programa usa a porta 8090 | Ligue com `--porta 8091` |
| Mesa ou prato antigo continua na tela | Foi apagado do cadastro com mesa aberta | Feche as mesas e religue |

Lista completa: [FALHAS.md](FALHAS.md).

## 7. Próximos passos

O que vem na v2 e na v3 está em [docs/VERSOES.md](docs/VERSOES.md). Para cada item, escreva primeiro o teste e só depois o código. As mesmas regras servem, com outro cadastro, para lanchonete, cafeteria e praça de alimentação.
