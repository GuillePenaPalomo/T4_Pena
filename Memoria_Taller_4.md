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

Pendiente.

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
