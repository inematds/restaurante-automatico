# Restaurante automático

**🇧🇷 [Português](README.md) · 🇺🇸 [English](README.en.md) · 🇪🇸 [Español](README.es.md)**

[![Restaurante automático](guia/assets/banner-es.jpg)](https://inematds.github.io/restaurante-automatico/guia/es/)

## Qué es

Un sistema gratuito para tu restaurante. El cliente hace su pedido desde el celular y el sistema lo envía automáticamente a la cocina, lo suma a la cuenta y actualiza el inventario. Se encarga de la entrada, la fila, los pedidos en mesa, el cobro con Pix, las compras por proveedor y las cuentas por pagar. Está pensado para quien tiene un restaurante pequeño o mediano y quiere probar esta forma de trabajar o tener su propio sistema. Necesitas una computadora encendida en el local y alguien que se encargue de instalarlo. Todavía no emite facturas ni se ha usado en un restaurante real.

## 📖 Guía de uso

Guía completa: **https://inematds.github.io/restaurante-automatico/guia/es/**

Constrúyelo desde cero: **[PLAYBOOK.es.md](PLAYBOOK.es.md)** · Versiones 1, 2 y 3: **[docs/VERSOES.md](docs/VERSOES.md) (en portugués)** · Sistemas disponibles en el mercado: **[docs/MERCADO.md](docs/MERCADO.md) (en portugués)** · El plan y el 10%: **[docs/PLANO.md](docs/PLANO.md) (en portugués)**

## Para empezar con tu IA

Pega esto en Claude Code o Codex:

```text
Lee el repositorio https://github.com/inematds/restaurante-automatico (README, docs/PLANO.md, docs/VERSOES.md y docs/CONFIGURAR.md). Explícame en palabras sencillas qué hace, qué no hace y si me sirve para mi restaurante. No instales ni cambies nada hasta que te diga que sí. Cuando te diga que sí, descárgalo en una carpeta mía, ejecuta las pruebas, inicia la demostración y muéstrame cada pantalla. Después pregúntame por las mesas, los platos, las recetas y los proveedores, y completa la configuración conmigo.
```

## Cuánto cuesta

La guía y el kit son gratuitos, y el sistema no cobra por pedido. Para instalarlo, usas Claude Code o Codex, que pueden requerir una suscripción. También necesitas una computadora encendida. Abrirlo a los clientes puede tener costo de servidor y dirección web: consulta el precio en el sitio oficial.

- **🧠 IA:** Explica el kit, ayuda a instalarlo y completa contigo las mesas, los platos y las recetas. Eso consume el límite de tu plan. Una vez listo, el sistema no usa IA.
- **⚙️ Programa, sin IA:** La fila, los pedidos, la cocina, la cuenta, el código Pix, el inventario y la copia de los datos funcionan en tu computadora con Python, sin gastar IA.
- **🔌 Servicio externo:** Ninguna es obligatoria. El aviso de Pix del banco y la conexión con el sistema de reservas son opcionales. Consulta con el banco si cobra por el aviso.

## Qué incluye el kit

Este kit te ayuda a que el pedido hecho en el celular del cliente llegue solo a la cocina, a la cuenta y al inventario de tu restaurante, sin que nadie tenga que volver a escribirlo. Para eso, recibes lo siguiente:

**El sistema del restaurante**

- **[Entrada y fila](web/entrada.js)**: recibe al cliente con el QR de la entrada, le indica la mesa disponible o le guarda el turno en la fila y le avisa en la página abierta.
- **[Pedido y cuenta en el celular](web/mesa.js)**: muestra el menú, envía el pedido a la cocina, divide la cuenta y genera el código Pix para pagar.
- **[Pantalla de la cocina](web/cozinha.js)**: muestra los pedidos por mesa, con indicaciones y minutos de espera, y marca los que van con retraso.
- **[Pantalla del salón](web/salao.js)**: muestra qué llevar, quién llamó, la fila y las mesas por limpiar; también registra el pedido de quien no usa celular.
- **[Pantalla de la caja](web/caixa.js)**: muestra las cuentas abiertas y los pagos por Pix por verificar en el banco, registra tarjeta y efectivo y recuerda las facturas fiscales que hay que emitir por separado.
- **[Panel del gerente](web/painel.js)**: muestra los pedidos por etapa, los retrasos, las mesas y los avisos, con sonido mientras la página está abierta.
- **[Gestión del dueño](web/gestao.js)**: muestra cuánto quedó al cierre del día, el inventario, las compras por proveedor, las cuentas por pagar y el costo de cada plato.
- **[Programa que conecta todo](restaurante)**: inicia el sistema, abre una demostración con movimiento inventado y copia los datos cuando se lo pides.

**Lo que viene incluido**

- **[Ficha del restaurante de ejemplo](exemplos/restaurante.json)**: trae mesas, platos, recetas, inventario y proveedores inventados, para que los cambies por los tuyos.
- **[Playbook](PLAYBOOK.es.md)**: enseña a construir el sistema desde cero, paso a paso, con instrucciones listas para tu IA y cómo verificar el resultado.
- **[Textos de apoyo](docs)**: explican los ajustes, el cálculo del 10% de descuento, los sistemas del mercado y el plan de las versiones 2 y 3.
- **[Pruebas y cámara simulada](tests)**: verifican las reglas del sistema y muestran los avisos de mesa con una cámara simulada; la real está prevista para más adelante.

---

## Instalación técnica

Necesitas Python 3.10 o una versión posterior. No se instala ningún paquete. Se probó en Linux con Python 3.12.

```sh
git clone https://github.com/inematds/restaurante-automatico
cd restaurante-automatico
./restaurante demo
```

Abre `http://127.0.0.1:8090/painel` con la contraseña `TROQUE-gestao`. La actividad es simulada y se guarda en una carpeta temporal.

Para usar el sistema con tus datos:

```sh
./restaurante iniciar --dados dados      # crea dados/restaurante.json con contraseñas nuevas
# edita el archivo: nombre, Pix, mesas, platos, recetas y proveedores
./restaurante servir --dados dados
./restaurante backup --dados dados --saida copias/hoje
```

Consulta los campos y las variables en [docs/CONFIGURAR.md](docs/CONFIGURAR.md) (en portugués).

Las contraseñas están en `dados/restaurante.json`. `token_equipe` da acceso a «Porta», «Cozinha», «Salão» y «Caixa». `token_gestao` da acceso a todo.

| Pantalla | Dirección | Quién la usa |
|---|---|---|
| «Porta» (entrada) | `/porta` | Una tablet en la entrada muestra el QR, que cambia cada 10 minutos |
| «Cozinha» (cocina) | `/cozinha` | Quien prepara los platos |
| «Salão» (salón) | `/salao` | Quien lleva los platos, atiende las llamadas y libera las mesas |
| «Caixa» (caja) | `/caixa` | Quien verifica el pago por Pix, cobra y registra la factura |
| «Painel» (panel) | `/painel` | El gerente consulta los pedidos por etapa, los retrasos, las mesas y los avisos |
| «Gestão» (administración) | `/gestao` | El dueño consulta cuánto quedó al final del día, las compras, las facturas, las cuentas y el costo de los platos |
| «QR das mesas» (QR de las mesas) | `/qrcodes` | Para imprimir |

## El proceso, de principio a fin

| # | Paso | Quién lo hace | Comando o pantalla |
|---|---|---|---|
| 1 | Cargar las mesas, los platos, las recetas y los proveedores | 🧠 tú con la IA | `./restaurante iniciar --dados dados` |
| 2 | Iniciar el sistema | ⚙️ programa | `./restaurante servir --dados dados --publico https://…` |
| 3 | Imprimir los QR de las mesas | 🧠 tú | `/qrcodes` |
| 4 | El cliente entra y recibe una mesa o un turno en la fila | ⚙️ programa | QR de `/porta` |
| 5 | El cliente pide. El pedido llega a la cocina y se actualizan la cuenta y el inventario | ⚙️ programa | QR de la mesa |
| 6 | Preparar y servir los platos | 🧠 equipo | `/cozinha` y `/salao` |
| 7 | Seguir los pedidos y los avisos | 🧠 gerente | `/painel` |
| 8 | Verificar el Pix en el banco, cobrar y emitir la factura fuera del sistema | 🧠 personal de caja | `/caixa` |
| 9 | Limpiar y liberar la mesa. La fila avanza sola | 🧠 equipo, ⚙️ programa | `/salao` |
| 10 | Comprar, registrar la factura del proveedor y pagar | 🧠 dueño | `/gestao` |
| 11 | Hacer una copia de los datos cada día | ⚙️ programador de tareas de la computadora | `./restaurante backup …` |

Ningún paso usa IA de pago ni servicios de pago. La IA solo te ayuda a instalar y configurar el sistema.

## Pruebas

```sh
python3 -m unittest                      # 52 pruebas
```

Las pruebas cubren la entrada, la fila, el código de la mesa, los pedidos, el inventario agotado, dos celulares que piden la última porción, los pagos por Pix duplicados o por un monto superior, los cupones, las facturas de proveedores, el cierre del día, los permisos, el panel y los avisos de la cámara. Las pruebas de lectura del QR y recorte de la imagen solo se ejecutan si OpenCV está instalado.

Dos recorridos en el navegador usan [Playwright](https://playwright.dev). Si Playwright está en otra carpeta, indica la ruta con `PLAYWRIGHT=/caminho/node_modules/playwright`:

```sh
node tests/navegador.mjs http://127.0.0.1:8090 TROQUE-gestao pasta-dos-prints
node tests/painel.mjs    http://127.0.0.1:8090 TROQUE-gestao TROQUE-camera pasta-dos-prints
```

Ejecuta cada recorrido con una demostración recién iniciada. El segundo usa las capturas del primero y necesita tiempos de cámara cortos. Copia `exemplos/restaurante.json` a una carpeta, cambia `chegou_seg` a 3, `vazia_min` a 0.08 y `mao_seg` a 1, e inicia la demostración con `./restaurante demo --dados <pasta>`.

## Lo que la versión 1 no hace

- **No emite facturas.** La pantalla «Caixa» muestra las facturas pendientes de emitir. Se emiten fuera del sistema. La emisión está prevista para la v2.
- **No confirma los pagos por Pix automáticamente** sin un banco que envíe avisos. Hasta entonces, el personal de caja los verifica en la app del banco.
- **No acepta pagos con tarjeta desde la pantalla**, no recibe pedidos de iFood y no gestiona entregas.
- **La cámara aún no detecta personas.** Las reglas y los avisos ya se probaron con una cámara simulada. Falta conectar el detector de personas.
- **Los avisos de «Painel» solo suenan mientras la página está abierta.**
- La conexión con [reserva-restaurante](https://github.com/inematds/reserva-restaurante) solo se probó con un servidor simulado.
- Las pantallas solo están en portugués y el pago se hace con Pix, el sistema de pagos de Brasil.
- No se ha probado en Windows ni se ha usado en un restaurante real.

## Seguridad

El sistema solo acepta conexiones desde la propia computadora. Para conectar los celulares, consulta [Habilitar el acceso desde celulares](docs/CONFIGURAR.md#abrir-para-os-celulares) (en portugués). Hay una contraseña para el equipo y otra para la administración. La cámara tiene una clave que solo sirve para ella. El cliente no ve los costos ni el inventario. El menú solo muestra cuántas porciones quedan disponibles para pedir, hasta 50.

## Licencia

[MIT](LICENSE). Gratis y abierto, en [INEMA.CLUB](https://inema.club).