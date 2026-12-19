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

Pendiente.

## P3 · Prueba de robustez

### Ficha de la prueba

Escrita y subida antes de ejecutar.

| Campo | Contenido |
| --- | --- |
| Identificador | PR-CONGELAR |
| Requisitos | RF4: si el actuador no responde, la pinza pasa a FALLO, enciende la alarma y solo sale con la orden de reconocer. RT3, firme: la alarma se enciende antes de 50 ms desde la primera de las lecturas fallidas seguidas |
| Aspecto | Robustez y temporal |
| Avería | El actuador se atasca con un objeto agarrado: `pinza congelar on` |
| Procedimiento | Con la pinza apretando el objeto por omisión a 5 N: `ctrl medidas borrar`, telemetría activada y `pinza congelar on`. Se mira el modo y RT3. Después se reconoce con la avería presente, se pide cerrar, se repara con `pinza congelar off`, se comprueba que nada cambia solo, y se reconoce |
| Condiciones | Dos placas, sin la compilación de prueba |
| Qué se mide y cómo | El modo y la alarma, con la telemetría y `ctrl estado`. RT3, con `ctrl medidas`: lo anota el vigilante al encender la alarma |
| Criterio de aceptación | En todas las repeticiones: FALLO y alarma encendida, RT3 ≤ 50 ms (`RT3_MAX_US`), la alarma no se apaga mientras dura la avería, y ESPERA con la alarma apagada al reconocer ya reparada |
| Repeticiones | Cinco |
| Evidencia | `docs/evidencias/P3_congelar_rep1_control.txt` y `_pinza.txt`, hasta `rep5` |
| Resultado | Pendiente |

### Lo esperado

1. **Qué se detecta.** El bus sigue funcionando y las transacciones I2C terminan
   sin error. Lo que delata la avería es el contador del actuador, que deja de
   avanzar: `apriete` lo compara con el de la lectura anterior y, si es el mismo,
   da la lectura por fallida.
2. **Qué hace el sistema.** Desde la primera lectura fallida, el lazo deja de
   enviar consignas. Con tres seguidas, el vigilante enciende la alarma en su
   siguiente comprobación y pone la orden de FALLO en cabeza de la cola. El lazo
   entra en FALLO en su ciclo siguiente.
3. **En cuánto tiempo.** La tercera lectura fallida llega 20 ms después de la
   primera, y el vigilante mira cada 20 ms: RT3 queda entre 20 y 40 ms, por debajo
   de los 50. Las dos tareas se activan con el mismo tick y con un desfase que se
   fija al arrancar, así que dentro de un mismo arranque solo deberían salir dos
   valores, separados 10 ms, según si el lazo falla en un ciclo par o impar del
   vigilante. En la puesta en marcha, antes de esta ficha, salió un RT3 de 29,5 ms.
   El otro valor sería entonces unos 39,5 ms.
4. **Cómo se sale.** Reconocer con la avería presente no sirve: la alarma no se
   apaga y el vigilante devuelve la pinza a FALLO. En FALLO, la orden de cerrar no
   se atiende. Reparar el actuador tampoco basta: la pinza sigue en FALLO hasta
   que se reconoce. Entonces pasa a ESPERA y la alarma se apaga.
5. **Qué pasa con el objeto.** Al entrar en FALLO la consigna pasa a ser la
   posición medida, unos 37,5 mm, y no los 37,25 mm con los que apretaba. Cuando
   el actuador vuelve, la pinza no suelta el objeto, pero aprieta algo menos: con
   las rigideces del modelo, 20 y 2 N/mm, la posición de equilibrio es
   (2·40 + 20·37,5)/22 = 37,7 mm, que son unos 4,5 N en lugar de 5.

### Resultados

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
