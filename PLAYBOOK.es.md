# Playbook: construye el restaurante automático desde cero

## 1. Qué vas a construir

Un sistema que envía automáticamente los pedidos hechos desde el celular a la cocina, a la cuenta y al inventario. Funciona en una computadora del restaurante con Python, sin instalar paquetes. Se abre en el navegador.

```text
 QR de la entrada ─► entrada ─► ¿mesa libre? ─ sí ─► mesa abierta + código de 4 dígitos
                                 └─ no ─► fila ─► avisa cuando se libera la mesa
 QR de la mesa ─► pedido ─┬─► cocina ─► salón (llevar) ─► entregado
                          ├─► cuenta ─► Pix / caja ─► cupón ─► mesa por limpiar ─► libre
                          └─► inventario ─► lista de compras ─► factura del proveedor ─► cuentas por pagar
 todo esto ─► panel del gerente (etapas, retrasos, avisos)
```

## 2. Qué necesitas

| Elemento | Para qué | Costo |
|---|---|---|
| Linux o macOS con Python 3.10+ y git | Ejecutar el sistema | Gratis |
| Claude Code o Codex | Escribir el código contigo | Tu suscripción |
| Node y Playwright | Solo para la prueba en el navegador | Gratis |
| OpenCV (`opencv-python`) | Solo para dos pruebas y para la cámara de la v2 | Gratis |

Se probó en Linux con Python 3.12. No se probó en Windows.

## 3. La estructura final

```text
restaurante              comando: iniciar, servir, demo, backup
src/base.py              reglas: entrada, mesa, pedido, cuenta, cocina, caja, inventario
src/salao_ao_vivo.py     panel del gerente y avisos de la cámara
src/servidor.py          direcciones, contraseñas y pantallas
src/qr.py                dibuja el QR
src/pix.py               genera el Pix para copiar y pegar
src/reservas.py          conexión opcional con reserva-restaurante
src/demo.py              actividad simulada
web/                     una pantalla por archivo (.html + .js) y app.css
camera/                  versión 2: reglas, simulador y lectura de la cámara
exemplos/restaurante.json   restaurante de ejemplo
tests/                   52 pruebas y 2 recorridos en el navegador
```

## 4. Los pasos

**Las pruebas son el contrato**. Copia las pruebas y el ejemplo. La IA escribe el código hasta que todas las pruebas pasen. Si prefieres trabajar sin IA, copia el archivo listo de la carpeta `modelo`.

### Paso 1. Carpeta, contrato y modelo

Empieza con un objetivo claro. Lo haces tú 🧠.

```sh
git clone https://github.com/inematds/restaurante-automatico modelo
mkdir meu-restaurante && cd meu-restaurante && git init
mkdir src web camera
cp -r ../modelo/tests ../modelo/exemplos ../modelo/VERSION ../modelo/.gitignore .
touch src/__init__.py
```

Verifica que `ls` muestre «`VERSION  camera  exemplos  src  tests  web`».

### Paso 2. El Pix para copiar y pegar y el QR

Crea dos piezas pequeñas y fáciles de verificar. Lo hace la IA 🤖.

```text
Escribe src/pix.py y src/qr.py en Python, solo con la biblioteca estándar.
pix.py: copia_e_cola(chave, nome, cidade, centavos, txid) en formato BR Code estático, con crc16 (CCITT, inicio FFFF).
qr.py: svg(texto) devuelve un QR en SVG, en modo byte, con corrección M y versiones 1 a 10. Si el texto es demasiado largo, lanza ValueError.
```

BR Code es el formato del texto de Pix. crc16 es el código de verificación que va al final. La corrección M indica cuánto puede ensuciarse el QR y seguir siendo legible.

Para copiar los archivos listos, ejecuta `cp ../modelo/src/pix.py ../modelo/src/qr.py src/`.

Verifica que `python3 -c "from src import pix; print(pix.crc16('123456789'))"` muestre «`29B1`».

### Paso 3. Las reglas

Implementa toda la lógica, sin pantallas. Lo hace la IA 🤖.

```text
Lee tests/apoio.py, tests/test_cliente.py, tests/test_bastidores.py, tests/test_camera.py y exemplos/restaurante.json.
Escribe src/base.py con la clase Restaurante y el error Erro(status, codigo, **extra). Escribe también src/reservas.py y src/salao_ao_vivo.py.
La clase Restaurante hereda de la clase definida en src/salao_ao_vivo.py. Usa sqlite3 y solo la biblioteca estándar.
Registra el dinero como un número entero de centavos y el inventario en su unidad base. Haz todos los cambios dentro de una transacción.
Si hay un error, revierte todos los cambios. Pasa el reloj desde afuera para que las pruebas puedan avanzar en el tiempo.
La cámara solo avisa. Nunca cambia una mesa ni una cuenta.
No modifiques las pruebas. Ejecútalas hasta que pasen.
```

Para copiar los archivos listos, ejecuta `cp ../modelo/src/base.py ../modelo/src/reservas.py ../modelo/src/salao_ao_vivo.py src/`.

La transacción guarda todos los cambios juntos. Si hay un error, los revierte.

```python
self.db.execute('BEGIN IMMEDIATE')
try:
    yield
except BaseException:
    self.db.execute('ROLLBACK')
    raise
self.db.execute('COMMIT')
```

Verifica que `python3 -m unittest tests.test_cliente tests.test_bastidores` muestre «`Ran 27 tests`» y «`OK`».

### Paso 4. El servidor y las pantallas

Abre el sistema en el navegador con una contraseña por rol. Lo hace la IA 🤖.

```text
Lee tests/test_servidor.py. Escribe src/servidor.py con http.server (criar(casa, host, porta, publico, segredo_pix)).
Crea las pantallas en web/, con un archivo .html y uno .js por pantalla, en JavaScript puro.
Inserta todo el texto del cliente en la página con textContent. Usa contraseñas separadas para el equipo y la administración.
Nunca muestres al cliente los costos ni el inventario. Deshabilita el botón durante el envío.
Evita que la pantalla vuelva a renderizarse mientras alguien escribe.
No modifiques las pruebas. Ejecútalas hasta que pasen.
```

`textContent` inserta texto sin formato en la página e impide que alguien inyecte código en el nombre o en una nota.

Para copiar los archivos listos, ejecuta `cp ../modelo/src/servidor.py src/ && cp ../modelo/web/* web/`.

Verifica que `python3 -m unittest tests.test_servidor` muestre «`Ran 9 tests`» y «`OK`».

### Paso 5. La cámara simulada (preparación para la versión 2)

Prueba los avisos antes de conectar una cámara. Lo hace la IA 🤖.

```text
Lee tests/test_camera.py. Escribe camera/regras.py (determina qué personas están en cada mesa y quién levantó la mano),
camera/olho.py (lee la cámara y solo envía la mesa, las personas y el aviso de mano levantada) y camera/simular.py.
Durante el monitoreo, no guardes ni envíes imágenes.
No descargues ni cargues ningún modelo. El detector se proporciona por separado.
```

Para copiar los archivos listos, ejecuta `cp ../modelo/camera/*.py camera/`.

Verifica que `python3 -m unittest` muestre «`Ran 52 tests`» y «`OK`» (con «`skipped=2`» si no tienes OpenCV).

### Paso 6. El comando y la demostración

Inicia el sistema con una línea. Lo hace la IA 🤖.

```text
Escribe el ejecutable "restaurante" con los comandos iniciar, servir, demo y backup. Escribe src/demo.py para simular un día de actividad
con las mismas reglas. iniciar genera contraseñas nuevas y evita sobrescribir los datos. servir rechaza las contraseñas de ejemplo.
```

Para copiar los archivos listos, ejecuta `cp ../modelo/restaurante . && cp ../modelo/src/demo.py src/`.

En la verificación 1, ejecuta `./restaurante demo`. Debe mostrar «`Cantina Exemplo no ar em http://127.0.0.1:8090`». Abre `/painel` en esa dirección con la contraseña `TROQUE-gestao`. Verás tres pedidos abiertos. Detén el sistema con Ctrl+C.

En la verificación 2, ejecuta `./restaurante iniciar --dados dados`. Debe mostrar «`Criado dados/restaurante.json. …`».

### Paso 7. Tus datos

Configura tu restaurante en lugar de «Cantina Exemplo». Lo haces tú con la IA 🧠.

```text
Lee exemplos/restaurante.json y pregúntame una cosa a la vez. Pídeme las mesas y sus cupos, los platos y sus precios,
la receta de cada plato en gramos, los proveedores y la clave Pix. Guarda los datos en dados/restaurante.json. No inventes ningún valor.
```

Cambia todos los datos **antes** de iniciar el sistema por primera vez. El sistema solo lee las cantidades y los costos del inventario la primera vez que se inicia.

Verifica que `./restaurante servir --dados dados` muestre «`<nome da sua casa> no ar em http://127.0.0.1:8090`». Si aparece «Cantina Exemplo», el archivo sigue con los datos de ejemplo.

Las pantallas piden una contraseña. La encontrarás en `dados/restaurante.json`.

| Contraseña | Pantallas |
|---|---|
| `token_equipe` | `/porta`, `/cozinha`, `/salao`, `/caixa` |
| `token_gestao` | Las mismas, más `/painel`, `/gestao` y `/qrcodes` |

### Paso 8. Acceso desde el celular

Abre el sistema en el celular mediante el Wi-Fi del restaurante. Lo haces tú 🧠.

```sh
hostname -I          # muestra la dirección de la computadora, por ejemplo 192.168.0.10
./restaurante servir --dados dados --host 0.0.0.0 --publico http://192.168.0.10:8090
```

Antes, detén con Ctrl+C el sistema del paso 7. Si aparecen varias direcciones, usa la primera que empiece con `192.168.` o `10.`; en macOS, usa `ipconfig getifaddr en0`. Reemplaza `192.168.0.10` por tu dirección. Usa esta configuración solo para pruebas. Sin HTTPS (el candado del navegador), la comunicación viaja sin cifrar. Para atender a clientes, lee [Habilitar el acceso desde celulares](docs/CONFIGURAR.md#abrir-para-os-celulares) (en portugués).

Para verificarlo, conecta el celular al mismo Wi-Fi y abre `http://192.168.0.10:8090`. Debe aparecer el nombre de tu restaurante. ¿No abrió? El firewall de la computadora podría estar bloqueando el puerto 8090.

### Paso 9. Una noche de prueba

Detecta problemas antes de atender a los clientes. Lo hacen tú y tu equipo 🧠. Escaneen el QR de la entrada con dos celulares. Hagan un pedido, cocínenlo, llévenlo a la mesa, paguen y liberen la mesa. Anoten en qué paso alguien se quedó atascado.

Verifica que «Gestão» muestre la cuenta de la prueba y que el inventario haya bajado.

## 5. Programar y supervisar

Programa una copia diaria a las 4 h con `crontab -e`.

```text
0 4 * * * cd $HOME/meu-restaurante && ./restaurante backup --dados dados --saida copias/$(date +\%F) >> copias.log 2>&1
```

¿Se ejecutó? `tail -1 copias.log` muestra «`Cópia em copias/…`». Para dejar de hacer copias, borra la línea del `crontab`. Para restaurar una copia, apaga el sistema. Luego copia los dos archivos del respaldo (`restaurante.json` y `restaurante.sqlite3`) a una carpeta nueva. Usa esa carpeta en lugar de `dados`. Haz la primera copia después de haber iniciado el sistema una vez.

Para que el sistema arranque al encender la computadora, pídele a la IA que cree un servicio de systemd con el comando del paso 7. systemd es el programa de Linux que inicia servicios automáticamente. El repositorio no incluye ese servicio.

## 6. Si algo sale mal

| Señal | Causa | Solución |
|---|---|---|
| «Este código venceu» en la entrada | Foto antigua del QR de la entrada | Escanea el QR que aparece ahora en la pantalla |
| La palabra «`null`» en la pantalla | Un valor opcional aparece como texto | Usa la función `trocar` de `web/app.js` |
| Alerta de mesa ocupada durante la limpieza | La cámara no distingue al personal de los clientes | Evita generar avisos si hay gente en una mesa pendiente de limpieza |
| «`Troque token_equipe…`» al ejecutar `servir` | Contraseñas de ejemplo | Usa `./restaurante iniciar` |
| El celular no abre la dirección | El sistema solo acepta conexiones desde la propia computadora | Paso 8 |
| «`Address already in use`» | Otro programa usa el puerto 8090 | Inicia el sistema con `--porta 8091` |
| Una mesa o un plato antiguo sigue en pantalla | Se eliminó del registro con una mesa abierta | Cierra las mesas y reinicia el sistema |

Consulta la lista completa en [FALHAS.md](FALHAS.md) (en portugués).

## 7. Próximos pasos

Consulta qué viene en la v2 y la v3 en [docs/VERSOES.md](docs/VERSOES.md) (en portugués). Para cada función, escribe primero la prueba y luego el código. Con otros datos, las mismas reglas sirven para un local de comida rápida, una cafetería o un patio de comidas.