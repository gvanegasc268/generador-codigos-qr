# Generador de códigos únicos con QR

![pruebas](https://github.com/gvanegasc268/generador-codigos-qr/actions/workflows/pruebas.yml/badge.svg)

Genera un código irrepetible y su imagen QR para cada persona de una lista (CSV o Excel), y valida cualquier código al instante gracias a un dígito de control.

**Demo en vivo:** https://gvanegasc268.github.io/generador-codigos-qr/

![Generación de códigos en la página](docs/img/qr-generar.png)

## Para qué sirve

Entradas a eventos, cupones, certificados, invitaciones, inventario: cualquier caso donde cada persona u objeto necesita un identificador propio que se pueda imprimir, enviar y verificar.

## Qué resuelve

| Problema habitual | Cómo lo resuelve |
|---|---|
| Códigos repetidos al generar en varias tandas | Cada código nuevo se compara contra el registro de los ya emitidos |
| Volver a correr la lista le cambia el código a quien ya lo tenía | La generación es idempotente: la persona conserva su código |
| Códigos mal digitados que solo se detectan al consultar la base | Dígito de control Luhn mod 32: detecta cualquier carácter errado y casi todas las transposiciones |
| Confusión entre `0` y `O`, o entre `1`, `I` y `L` | Alfabeto Crockford Base32: esas letras no se usan y, si alguien las escribe, se corrigen al validar |
| Filas repetidas o vacías en el Excel de origen | Se detectan, se omiten y se informan con su número de fila |
| QR que no se puede leer bien impreso | Corrección de errores nivel Q (resiste ~25 % de daño) y el código impreso debajo |

## Formato del código

```
EVT-7K3M9-QXAZR
│   └───┬───┘ └── dígito de control (Luhn mod 32)
│       └──────── 9 caracteres aleatorios (32^9 ≈ 3,5 × 10^13 combinaciones)
└──────────────── prefijo de la campaña (2 a 6 caracteres)
```

Los caracteres aleatorios salen de `secrets` (Python) y `crypto.getRandomValues` (navegador), no de un generador predecible.

## Uso por línea de comandos

```bash
pip install -r requirements.txt

# Genera códigos y QR a partir de la lista
python -m codigos_qr generar --entrada datos/asistentes_ejemplo.csv --prefijo EVT \
    --url-base https://gvanegasc268.github.io/generador-codigos-qr/

# Valida un código (formato, dígito de control y registro de emitidos)
python -m codigos_qr validar EVT-8QZVA-9DYEE --registro salida/registro_codigos.csv
```

Salida de la corrida sobre la lista de ejemplo, que trae a propósito una fila repetida y una sin correo:

```
Filas leídas:            8
Códigos nuevos:          6
Códigos ya emitidos:     0
Filas sin clave (omitidas): 9
Filas repetidas (omitidas): 8
```

Y al validar:

```
VÁLIDO · EVT-8QZVA-9DYEE emitido el 2026-12-12T01:19:13Z para laura.gomez@example.com
NO VÁLIDO · El dígito de control no coincide: hay un carácter mal escrito.
```

Resultados en `salida/`:

| Archivo | Contenido |
|---|---|
| `codigos.csv` | La lista original con las columnas `codigo` y `archivo_qr` |
| `qr/<codigo>.png` | El QR de cada persona con el código impreso debajo |
| `registro_codigos.csv` | Registro de todo lo emitido. Es lo que garantiza que no haya repetidos entre corridas |

Con `--url-base`, el QR abre la página de validación con el código ya cargado:

<img src="docs/img/qr-ejemplo.png" width="220" alt="QR de ejemplo">

## Página web

`docs/` es una página estática publicada con GitHub Pages: genera y valida en el navegador, sin servidor ni datos enviados a ningún lado. Usa exactamente la misma regla que la versión en Python, y las dos se prueban contra los mismos casos (`tests/vectores.json`).

![Validación de un código](docs/img/qr-validar.png)

## Estructura

```
codigos_qr/
  codigo.py   generación y validación (alfabeto, dígito de control, unicidad)
  lista.py    lectura de CSV/Excel y registro de emitidos (escritura atómica)
  qr.py       imagen PNG del QR con el código impreso
  cli.py      comandos generar y validar
docs/         página web (GitHub Pages)
tests/        pytest + node:test con vectores compartidos
```

## Pruebas

```bash
pip install -r requirements-dev.txt
python -m pytest -q tests     # 55 pruebas
node --test tests/codigo.test.mjs  # versión web
```

Incluyen: 20.000 códigos generados sin repetidos, detección de cualquier error en un carácter en cada posición, corrección de lecturas equivocadas, idempotencia entre corridas, lectura de Excel y la compatibilidad entre Python y JavaScript.

## Proyectos relacionados

Los códigos y QR de este proyecto son la entrada de:

- [envio-correos-automatizado](https://github.com/gvanegasc268/envio-correos-automatizado): envío masivo de correos personalizados con el QR de cada persona.
- [envio-whatsapp-automatizado](https://github.com/gvanegasc268/envio-whatsapp-automatizado): el mismo envío por la API oficial de WhatsApp.

---

Gonzalo Vanegas · [gvanegasc268.github.io](https://gvanegasc268.github.io)
