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
que contestan y avisa con un pitido cuando hay que pulsar. Las pulsaciones se
dan a mano.

## P1 · Tiempo de cómputo y pila

Pendiente.

## P2 · RT4 desde el flanco

### Ficha de la prueba

Escrita y subida antes de medir.

| Campo | Contenido |
| --- | --- |
| Identificador | PT-RT4 |
| Requisito | RT4, suave: la orden del pulsador se atiende antes de 50 ms desde el flanco con el que empieza la pulsación |
| Aspecto | Temporal: latencia desde el estímulo |
| Procedimiento | `ctrl medidas borrar`. Diez pulsaciones a mano, cada una con la pinza ya quieta. Al acabar la serie, `ctrl medidas` |
| Condiciones | Dos placas, sin la compilación de prueba. **Reposo**: la pinza en ESPERA o apretando, sin telemetría y sin usar la consola hasta que la orden se ha atendido. **Desfavorable**: telemetría activada y la consola escribiendo sin parar, `ctrl help` y `ctrl medidas` alternados, cada uno en cuanto termina el anterior |
| Qué se mide y cómo | La rutina de interrupción guarda el instante del flanco con `esp_timer_get_time()`, y viaja con la notificación y con la orden. El lazo toma el segundo instante al sacar la orden de la cola y anota la diferencia. `ctrl medidas` da la última, la peor y el número de medidas |
| Criterio de aceptación | El peor valor de todas las series ≤ 50 ms, `RT4_MAX_US` en `requisitos.h` |
| Repeticiones | Tres series de diez pulsaciones en cada condición |
| Evidencia | `docs/evidencias/P2_RT4_reposo_serie1.txt` a `serie3`, y `P2_RT4_desfavorable_serie1.txt` a `serie3` |
| Esperado en reposo | Entre 30 y 42 ms, con un valor típico de unos 36 ms |
| Esperado en la desfavorable | Entre 30 y 46 ms |
| Resultado | Cumple. Peor caso observado: 39,1 ms en reposo y 41,9 ms en la desfavorable, contando las series descartadas |
| Comparación con el análisis | En P4 |

**De dónde sale lo esperado en reposo.** RT4 es la suma de tres partes:

1. El antirrebote, `vTaskDelay()` de 30 ticks: entre 29 y 30 ms, según en qué
   punto del tick llega el flanco.
2. La espera en la cola. El pulsador se despierta en un tick, y el lazo también,
   uno de cada diez. Si coinciden, el lazo va primero por prioridad, pero mientras
   espera al bus I2C deja el procesador, el pulsador envía su orden y el lazo la
   recoge en ese mismo ciclo. El peor caso es despertarse un tick después que el
   lazo: 9 ms de espera. Como el flanco llega en cualquier momento, todos los
   valores de 0 a 9 ms son igual de probables.
3. Lo que tarda el lazo en llegar a la cola desde que se activa: lee antes el ADC
   y los 8 bytes de la medida por I2C, entre 1 y 2 ms.

El mínimo es 29 + 0 + 1 = 30 ms y el máximo, 30 + 9 + 2 = 41 ms, que se deja en 42
por las expulsiones del vigilante.

**Justificación de la condición desfavorable.** El pulsador es la tarea de menos
prioridad de las que tienen plazo, así que se elige lo que puede retrasarlo. Por
arriba, la telemetría le quita el procesador cuando escribe una línea. Por abajo,
la consola: si la telemetría espera el cerrojo de `stdout` que retiene la consola,
esta hereda su prioridad y pasa por delante del pulsador. Además, la consola toma
el mutex del estado que también usa el lazo. El pulsador se puede retrasar así
unos 4 ms más, y si por ese retraso pierde el ciclo del lazo, espera al siguiente:
de ahí los 46 ms.

### Resultados

**RT4 se cumple en todas las medidas.** El peor valor, contando también las series
descartadas, es de 41,9 ms, con un límite de 50.

| Condición | Serie | Valores, en ms | Mediana | Peor |
| --- | --- | --- | --- | --- |
| Reposo | 1 | 36,5 · 38,8 · 37,7 · 29,3 · 29,5 · 33,9 · 35,1 · 35,8 · 36,9 · 35,5 | 35,7 | 38,8 |
| Reposo | 2 | 37,4 · 30,4 · 34,3 · 38,6 · 31,3 · 38,6 · 30,0 · 31,4 · 29,7 · 33,0 | 32,2 | 38,6 |
| Reposo | 3 | 31,7 · 39,1 · 31,9 · 37,8 · 33,0 · 31,5 · 29,3 · 38,9 · 37,6 · 30,8 | 32,5 | 39,1 |
| Desfavorable | 1 | 34,3 · 33,3 · 39,7 · 35,6 · 35,5 · 37,9 · 33,6 · 32,6 · 40,4 · 31,3 | 34,9 | 40,4 |
| Desfavorable | 2 | 32,8 · 39,9 · 34,3 · 39,6 · 35,9 · 37,0 · 37,7 · 30,4 · 36,4 · 36,1 | 36,3 | 39,9 |
| Desfavorable | 3 | 37,4 · 31,5 · 37,2 · 39,8 · 31,8 · 35,2 · 31,6 · 31,1 · 31,0 · 34,3 | 33,1 | 39,8 |

| Condición | Pulsaciones | Valor típico (mediana) | Mínimo | Peor caso observado | Esperado en la ficha |
| --- | --- | --- | --- | --- | --- |
| Reposo | 30 | 34,1 ms | 29,3 ms | 39,1 ms | De 30 a 42 ms, típico 36 |
| Desfavorable | 30 | 35,4 ms | 30,4 ms | 40,4 ms | De 30 a 46 ms |
| Desfavorable, series descartadas | 26 | 35,2 ms | 29,3 ms | **41,9 ms** | De 30 a 46 ms |

**Evidencias.** Reposo:
[serie 1](docs/evidencias/P2_RT4_reposo_serie1.txt),
[serie 2](docs/evidencias/P2_RT4_reposo_serie2.txt) y
[serie 3](docs/evidencias/P2_RT4_reposo_serie3.txt). Desfavorable:
[serie 1](docs/evidencias/P2_RT4_desfavorable_serie1.txt),
[serie 2](docs/evidencias/P2_RT4_desfavorable_serie2.txt) y
[serie 3](docs/evidencias/P2_RT4_desfavorable_serie3.txt).

### Comparación con lo esperado

**Los máximos** quedan dentro de lo previsto en las dos condiciones.

**Cuatro valores en reposo y uno de las series descartadas quedan por debajo de
30 ms**, el mínimo de la ficha: 29,3, 29,5, 29,7 y 29,3 ms, y 29,3 ms. La medida no
falla: estaba mal el razonamiento. La ficha sumaba el antirrebote más corto, 29 ms,
y 1 ms como mínimo que el lazo tarda en llegar a la cola desde que se activa. Pero
el lazo puede haberse activado antes que el pulsador. Si se despertó un tick antes,
lleva ya 1 ms esperando al bus cuando llega la orden, y la recoge unas décimas
después. El mínimo correcto es entonces de 29 ms y algo.

El mismo descuido desplaza lo demás. El pulsador no pierde el ciclo por llegar un
tick tarde, sino por llegar después de que el lazo haya leído la cola. El valor
típico baja hacia la mitad entre 29 y 40, que es lo que se observa, en lugar de los
36 ms previstos. La ficha no se ha cambiado.

**La carga apenas se nota en RT4.** Sube la mediana 1,3 ms y el peor caso entre 1 y
3 ms. Lo que domina es el antirrebote, 30 ms fijos, y después la espera al ciclo del
lazo, de 0 a 10 ms, que no dependen de la carga. Otros requisitos sí la notan: RT5
no se cumplió en ninguna de las tres series, con peores valores de 21,2, 11,6 y
11,8 ms para un límite de 10. Es lo que anuncia el README cuando la consola escribe
a la vez que la telemetría.

**Treinta pulsaciones no dan una cota.** El peor caso exige que coincidan el peor
punto del tick, el peor desfase con el lazo y la peor expulsión. La prueba está en
los propios datos: el peor valor, 41,9 ms, salió en una serie descartada y no en
las treinta válidas. La comparación con la cota está en P4.

### Series descartadas

Están todas en `docs/evidencias/`:

- **`P2_RT4_reposo_pitidos_serie1` a `serie3`.** El aviso para pulsar era un pitido
  que no se oía bien, y hubo varias pulsaciones por aviso. `ctrl medidas` solo
  guarda la última y la peor, así que se perdieron valores sueltos. Los peores,
  39,0, 38,9 y 38,7 ms, concuerdan con las series válidas.
- **`P2_RT4_desfavorable_fallo_serie1` a `serie3`.** Con esta carga el bus I2C falla
  a veces y la pinza entra en FALLO (se explica en P3). La primera serie entró al
  final, y las otras dos se hicieron enteras en ese modo. La latencia sigue el mismo
  camino, pero en FALLO la orden de abrir se saca de la cola y se descarta, y no
  representa el uso normal. El peor valor fue de 39,9 ms.
- **`P2_RT4_desfavorable_descartada_rep1` a `rep6`.** Se repitieron descartando la
  serie entera al primer FALLO. Así se hicieron las series 1 y 2 válidas, pero el
  método estaba mal: el fallo del bus forma parte de esta condición, y descartarlo
  quita valores. Por eso sus 26 pulsaciones están en la tabla. La serie 3 se hizo
  reconociendo el FALLO al momento y siguiendo.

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
