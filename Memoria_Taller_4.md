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
| Resultado | Pendiente |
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
