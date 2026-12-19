# Memoria del Taller 4: integración y clínica de proyecto

SEyTR · Máster Universitario en Robótica y Automática · UCLM · Curso 2026-27

**Integrante**: Guillermo De La Peña Palomo. Trabajo individual.

Esta memoria recoge las medidas hechas sobre la pinza con control de fuerza. El
funcionamiento de la pinza está en su [README](README.md), que no se ha
modificado: aquí se remite a sus apartados cuando hace falta.

## Configuración usada

**Hardware en el lazo, con dos placas de distinto chip:**

| Placa | Chip | Proyecto | Papel |
| --- | --- | --- | --- |
| 1 | ESP32-WROOM-32 (ESP32 clásico) | `controlador/` | El control, que es lo que se mide |
| 2 | ESP32-S3 | `simulador/` | La pinza simulada |

El reparto no es arbitrario. La pinza simulada es un esclavo I2C que retiene la
línea de reloj mientras prepara la medida (apartado 6 del README). El ESP32-S3
puede hacerlo y el ESP32 clásico no: en su `i2c_ll.h`, ESP-IDF marca la retención
del esclavo como no disponible.

### Tabla de pines

| Señal | Placa 1, `controlador/main/pines.h` | Placa 2, `simulador/main/pines.h` | Conexión |
| --- | --- | --- | --- |
| `PIN_SDA` | GPIO21 | GPIO7 | Directa |
| `PIN_SCL` | GPIO22 | GPIO6 | Directa |
| `PIN_FUERZA` | GPIO34 (ADC1, canal 6) | GPIO8 (PWM) | Resistencia de 10 kΩ entre los dos, y 100 nF del GPIO34 a masa |
| `PIN_PULSADOR` | GPIO27 | – | Pulsador a masa, con la pull-up interna |
| `PIN_ALARMA` | GPIO26 | – | LED con su resistencia a masa |
| GND | GND | GND | Masa común |

En el ESP32 clásico quedan descartados los GPIO 6 a 11 (memoria flash), 0, 2, 5,
12 y 15 (arranque) y 1 y 3 (consola). La entrada de fuerza tiene que ser del
ADC1, que en este chip va del GPIO32 al GPIO39. El pulsador no puede ir del
GPIO34 al GPIO39, porque esos pines no tienen pull-up interna.

### Cambios para el ESP32 clásico

La pinza está escrita para el ESP32-S3. Para usar el WROOM-32 como placa del
control ha hecho falta cambiar tres cosas, ninguna en las tareas que se miden:

1. **Calibración del ADC** (`sensor_fuerza.c`). El ESP32 clásico no tiene la
   calibración por ajuste de curva, solo por ajuste de una recta. Se elige una u
   otra al compilar, según el chip.
2. **Umbral de contacto** (`controlador/sdkconfig.defaults`), de 0,5 N a 1,5 N.
   La recta de calibración tiene una ordenada en el origen de unos 142 mV, así
   que la fuerza leída no baja de 142/125 ≈ 1,14 N aunque la pinza no toque nada.
   En placa se lee justo eso con la pinza abierta, 1,14 N.
   Con 0,5 N, la pinza detectaría un contacto falso al empezar a cerrar.
3. **Destino de compilación** del controlador, `esp32`, y un juego de pines por
   chip en `controlador/main/pines.h`.

Consecuencias para las medidas: los tiempos de cómputo son los del ESP32 clásico
y no se comparan directamente con los del apartado 9 del README, que son de un
ESP32-S3. RT2 se cuenta desde un contacto que se detecta con más fuerza que en el
original.

### Cómo se capturan las evidencias

Las evidencias de `docs/evidencias/` son los bytes que salen por la UART de cada
placa, sin retocar. Los comandos los teclea un guion,
[`captura.py`](docs/evidencias/captura.py), que abre las dos consolas, guarda lo
que contestan y abre una ventana que dice cuándo pulsar. Las pulsaciones se
dan a mano.

## P1 · Tiempo de cómputo y pila

### Situaciones desfavorables

Escritas antes de medir, a partir de lo que hace cada tarea en su código:

| Tarea | Qué la hace trabajar más | Cómo se provoca |
| --- | --- | --- |
| `vigilante` | La comprobación en la que descubre un fallo: enciende la alarma, anota RT3 con el mutex y envía la orden de FALLO. Las demás solo leen variables atómicas | `pinza congelar on`, tres veces |
| `apriete` | Un ciclo en APRETANDO con sobrefuerza, que calcula el lazo de fuerza y además anota RT1, o uno que atiende una orden del pulsador y anota RT4 | El objeto se ensancha de 40 a 42 mm con la pinza apretando; cierres y aperturas con el pulsador y con la consola; cambios de objeto y de fuerza |
| `telemetria` | Las activaciones en las que escribe una línea, una de cada una con `ctrl telemetria on`. Dar formato a los números cuesta mucho más que mirar si está activa | Telemetría activada durante toda la prueba |
| `pulsador` | La activación que confirma una pulsación, reconstruye el instante del flanco y envía la orden. En los rebotes y al soltar termina antes | 12 pulsaciones a mano |
| `consola` | Los comandos que dan formato a números reales, como `ctrl medidas`. Solo interesa su pila: no está en `ctrl tiempos` | `ctrl medidas`, `ctrl estado`, `ctrl help`, `ctrl pila` y un comando desconocido largo |

**Justificación.** Cada tarea tiene un camino corto, que es el habitual, y otro
largo que solo recorre cuando ocurre algo. El máximo solo sirve si se ha
recorrido el largo, y por eso se provocan a propósito la sobrefuerza, el fallo
del actuador y las pulsaciones, además de la telemetría.

Aparte, y en otra evidencia, se reinicia la pinza simulada con el control en
marcha: las transacciones I2C fallan de verdad y el controlador de ESP-IDF puede
escribir mensajes de error desde `apriete`. Es una avería y no el funcionamiento
que se analiza en P4, pero también consume tiempo y pila.

### Resultados

**Configuración.** Dos placas, sin los comandos de prueba. El control se ejecuta
en el ESP32-WROOM-32 y todas sus tareas van en el núcleo 1. Compilación con las
opciones de `controlador/sdkconfig.defaults`.

Es la tabla de tareas del apartado 6 del README, con dos columnas más:

| Tarea | Se activa | Plazo | Prioridad | Pila | C máximo medido | Pila usada como mucho |
| --- | --- | --- | --- | --- | --- | --- |
| `vigilante` | Periódica, 20 ms | 10 ms, por RT3 | 9 | 3072 | 99 µs | 420 bytes |
| `apriete` | Periódica, 10 ms | 10 ms, por RT1 | 8 | 4096 | 867 µs | 1092 bytes |
| `telemetria` | Periódica, 100 ms | 10 ms, por RT5 | 7 | 4096 | 2486 µs | 1184 bytes |
| `pulsador` | Por evento: los flancos del pulsador, separación mínima de unos 29 ms | 40 ms desde el flanco, menos el tiempo de respuesta del lazo, por RT4 | 6 | 3072 | 97 µs | 564 bytes |
| `consola` | Por evento: llega un carácter. También cada 100 ms, sin trabajo, al vencer su espera | Sin plazo | 2 | 4096 | No la mide `ctrl tiempos` | 1416 bytes |

El medio, el máximo y el margen de pila, de `ctrl tiempos` y `ctrl pila`:

| Tarea | Activaciones | C medio | C máximo | Máximo / periodo | Pila mínima libre | Margen de pila |
| --- | --- | --- | --- | --- | --- | --- |
| `vigilante` | 14 631 | 27,0 µs | 99 µs | 0,49 % | 2652 | 86,3 % |
| `apriete` | 29 262 | 585,0 µs | 867 µs | 8,67 % | 3004 | 73,3 % |
| `telemetria` | 2926 | 2057,3 µs | 2486 µs | 2,49 % | 2912 | 71,1 % |
| `pulsador` | 54 | 69,1 µs | 97 µs | Por evento | 2508 | 81,6 % |
| `consola` | – | – | – | – | 2680 | 65,4 % |

Las tres tareas periódicas suman un 11,65 % del procesador con sus máximos.

**Evidencias.** [`P1_tiempos_y_pila.txt`](docs/evidencias/P1_tiempos_y_pila.txt)
tiene las salidas de las dos tablas y
[`P1_sesion_completa.txt`](docs/evidencias/P1_sesion_completa.txt), los casi cinco
minutos de prueba de los que salen. Las averías del bus van
aparte, porque no son el funcionamiento que se analiza en P4:

| Ejecución | C máximo de `apriete` | Pila de `apriete` |
| --- | --- | --- |
| Normal, la de las tablas | 867 µs | 1092 bytes |
| Pinza reiniciada tres veces en marcha: las transacciones fallan ([`P1_errores_i2c.txt`](docs/evidencias/P1_errores_i2c.txt)) | 778 µs | 1092 bytes |
| Además, el controlador I2C de ESP-IDF escribe sus mensajes de error ([`P1_errores_i2c_con_mensajes.txt`](docs/evidencias/P1_errores_i2c_con_mensajes.txt)) | 9453 µs | 1972 bytes |

La última no estaba prevista. Salió al repetir P2 con carga, donde el bus falla de
verdad (se explica en P3). Escribir los mensajes multiplica por once el máximo del
lazo y lo deja en el 94,5 % de su periodo. No se usa en P4, pero enseña que el
máximo de la primera fila no es una cota.

**El margen de pila.** La consola es la más justa y aun así le sobra el 65 %.
Con los mensajes de error del I2C la más justa es `apriete`, y le queda el 51,9 %.
Ninguna pila se queda corta, y se podrían recortar si faltara
memoria. No se ha hecho: el máximo medido no cubre todos los caminos del código,
como se ve más abajo.

**Cuándo el medio no representa a la tarea.** El medio solo describe bien a una
tarea que hace casi lo mismo en cada activación, como `apriete`: 585 µs de medio
frente a 867 de máximo. Hay dos que no son así:

- `telemetria` tiene dos comportamientos. Al escribir una línea cuesta unos 2 ms, y
  sin nada que escribir, 28 µs de medio y 32 de máximo
  (`P1_errores_i2c.txt`, con la telemetría apagada). Los 2057 µs de medio solo
  valen porque estuvo activada en casi toda la prueba. En una sesión con la mitad
  del tiempo apagada, el medio rondaría 1 ms, un valor que la tarea no tarda nunca.
- `pulsador` se activó 54 veces para 23 pulsaciones. El resto son flancos de
  rebote y de soltar, que acaban en el primer `continue` o en el segundo. El medio,
  69 µs, mezcla las activaciones que envían una orden con las que no.

**El máximo es el peor caso observado, no el peor caso.** Es el mayor de los
valores que salieron en esta prueba. Nada garantiza que el código haya pasado a la
vez por sus caminos más largos, ni que las interrupciones y los fallos de la caché
de la flash hayan coincidido con ellos. Faltan por provocar, al menos:

- Un ciclo de `apriete` con todo a la vez: varias órdenes en la cola, una de ellas
  del pulsador, sobrefuerza, RT2 recién alcanzado y las interrupciones de la UART y
  del pulsador en medio.
- Varios errores del I2C seguidos en un mismo ciclo, con más mensajes que los que
  han salido.
- Esperas al mutex del estado que lleguen a su plazo de 2 ms: los vencidos se
  quedaron en 0.

**Lo que no salió como estaba previsto.** Estaban previstas 12 pulsaciones y se
registraron 23. El aviso para pulsar era entonces un pitido que no se oía bien, y
el pulsador se accionó más veces. Para P1 no es un problema, porque da más
activaciones de las que interesan. También hubo cinco ciclos de sobrefuerza que
nadie provocó, mientras se usaba el pulsador; se explican en P3. RT2 llegó a
310 ms, por encima de sus 300, con fuerzas y objetos distintos de los que fija el
requisito.

## P2 · RT4 desde el flanco

Pendiente.

## P3 · Prueba de robustez

Pendiente.

## P4 · Contraste con el análisis

Pendiente.

## Autoevaluación

Pendiente.

## Fuentes y herramientas

- Código y documentación de la pinza, en su etiqueta `V01-00`.
- ESP-IDF v6.1: `esp_adc/esp32/adc_cali_line_fitting.c`, para la calibración del
  ADC del ESP32 clásico y su ordenada en el origen;
  `soc/esp32/include/soc/adc_channel.h`, para los pines del ADC1; el `i2c_ll.h`
  del ESP32, para la retención del reloj; y la página de GPIO del ESP32 de la
  guía de programación, para los pines descartados.
- Herramienta de asistencia: Claude Code (Anthropic).
