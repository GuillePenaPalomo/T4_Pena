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
| Resultado | Cumple en las cinco. RT3 de 28,7 a 38,8 ms |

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

**Las cinco repeticiones cumplen el criterio de aceptación.**

| Repetición | Pasa a FALLO con la alarma | RT3 | Reconocer con la avería | Reparar sin reconocer | Reparar y reconocer | Posición y fuerza real al final |
| --- | --- | --- | --- | --- | --- | --- |
| 1 | Sí | 38,8 ms | Sigue en FALLO, alarma encendida | Sigue en FALLO | ESPERA, alarma apagada | 37,68 mm, 4,64 N |
| 2 | Sí | 38,7 ms | Igual | Igual | Igual | 37,73 mm, 4,55 N |
| 3 | Sí | 28,7 ms | Igual | Igual | Igual | 37,76 mm, 4,47 N |
| 4 | Sí | 28,7 ms | Igual | Igual | Igual | 37,69 mm, 4,62 N |
| 5 | Sí | 28,7 ms | Igual | Igual | Igual | 37,68 mm, 4,64 N |

**Evidencias.** La consola del control está en
[`P3_congelar_rep1_control.txt`](docs/evidencias/P3_congelar_rep1_control.txt) a
`rep5`, y la de la pinza, en
[`P3_congelar_rep1_pinza.txt`](docs/evidencias/P3_congelar_rep1_pinza.txt) a `rep5`.
En las cinco no se miró el LED. Se hizo después otra ejecución para comprobarlo a
simple vista: se encendió con la avería y se apagó al reconocer, ya reparada
([`P3_led_alarma_control.txt`](docs/evidencias/P3_led_alarma_control.txt)).

**Esperado y observado, punto por punto:**

| | Esperado | Observado |
| --- | --- | --- |
| 1. Qué se detecta | El contador del actuador deja de avanzar, sin errores en el bus | Igual. No hay ningún mensaje de error del I2C, y `ctrl medidas` cuenta de 108 a 113 ciclos con el actuador sin responder |
| 2. Qué hace el sistema | Alarma y paso a FALLO | Igual. La telemetría muestra el cambio de APRETANDO a FALLO entre dos líneas seguidas |
| 3. En cuánto tiempo | RT3 entre 20 y 40 ms, con dos valores separados 10 ms: unos 29,5 y 39,5 ms | 28,7 ms tres veces y 38,7 o 38,8 ms dos veces. Son dos valores separados 10 ms, pero los dos salen 0,8 ms por debajo de lo previsto |
| 4. Cómo se sale | Solo con la avería reparada y después la orden de reconocer | Igual. La orden de cerrar, en FALLO, no se atendió |
| 5. Qué pasa con el objeto | No se suelta. Unos 37,7 mm y 4,5 N | No se suelta. De 37,68 a 37,76 mm y de 4,47 a 4,64 N |

La diferencia del punto 3 está en el dato de partida. Los 29,5 ms salieron en otro
arranque, y lo que se fija al arrancar es el desfase entre las dos tareas y el
bus. Lo que la ficha deducía, los 10 ms entre los dos valores, sí se cumple.

**Quién lo detecta y con qué dato.** Lo detectan dos tareas en cadena. `apriete` ve
que el contador de la medida I2C es el mismo que en la lectura anterior y da la
lectura por fallida. `vigilante` cuenta esas lecturas, y con tres seguidas enciende
la alarma y ordena el FALLO. Entre la primera lectura fallida y la alarma pasan
como mucho 38,8 ms, con un límite de 50. RT3 empieza a contar en esa lectura y no
cuando el actuador se atasca. El atasco puede ser hasta un ciclo anterior, 10 ms.

**Qué no puede detectar.** El contador solo dice que el controlador del actuador
sigue trabajando. Estas averías no pasan por él:

- Un actuador bloqueado mecánicamente con su controlador en marcha. El contador
  avanza, la posición no cambia, y nadie compara la posición con la consigna.
- Un sensor de fuerza averiado que dé valores creíbles, por ejemplo fijo en 5 N. El
  lazo creería que ya aprieta bien.
- Una lectura I2C corrupta que termina sin error. Esto no es una suposición: pasó
  durante las pruebas, como se explica a continuación.

### Un hallazgo no previsto: lecturas corruptas que se dan por buenas

En la repetición 1 se contaron tres ciclos con sobrefuerza que nadie había
provocado, con la fuerza en unos 5 N. En P1 habían salido otros cinco. Para buscar
la causa se hizo un diagnóstico sin tocar las placas
([`P3_sobrefuerzas_diagnostico.txt`](docs/evidencias/P3_sobrefuerzas_diagnostico.txt)):
60 s con la pinza abierta, diez cierres y aperturas, y 60 s apretando. No salió
ninguna.

El rastro apareció en una de las series de P2
([`P2_RT4_desfavorable_fallo_serie1.txt`](docs/evidencias/P2_RT4_desfavorable_fallo_serie1.txt)):

```
T 185141 ms | APRETANDO | F  5.04 N (obj  5.0) | pos 654.49 mm | cons 80.00 mm | I 65535 mA
```

La fuerza es correcta. La posición y la corriente son imposibles: la corriente
tiene sus 16 bits a 1 y la posición, casi todos. La transacción acabó sin error y
el contador había cambiado, así que el lazo dio la lectura por buena. Los
65 535 mA pasan del máximo de 450 y activan la protección de sobrefuerza, que
lleva la consigna a la posición medida más 0,5 mm, con el tope de la apertura
máxima, 80 mm. **Con una sola lectura corrupta, la pinza abre y puede soltar el
objeto.** En P1 se ve también el efecto: entre los 273 841 y los 273 941 ms, con la
pinza apretando y sin orden de abrir, la consigna saltó de 37,21 a 78,44 mm y la
pinza soltó el objeto y volvió a cerrar
([`P1_sesion_completa.txt`](docs/evidencias/P1_sesion_completa.txt)).

**Cuándo pasa.** La primera sospecha fue un mal contacto del cableado al usar el
pulsador. Era falsa. Se midió sin tocar las placas, cambiando solo lo que hace el
control ([`P3_errores_segun_la_carga.txt`](docs/evidencias/P3_errores_segun_la_carga.txt)):

| Situación | Duración | Errores declarados por el I2C | Ciclos con sobrefuerza | Lecturas fallidas |
| --- | --- | --- | --- | --- |
| Quieta, sin escribir en la consola | 45 s | 0 | 0 | 0 |
| Quieta, con telemetría | 45 s | 0 | 0 | 0 |
| Quieta, con telemetría y la consola escribiendo sin parar | 60 s | 2 | 14 | 4 |
| Cerrando y abriendo, sin escribir | 45 s | 0 | 0 | 0 |
| Cerrando y abriendo, con telemetría y la consola escribiendo sin parar | 60 s | 1 | 7 | 2 |

Los errores dependen de la carga de la consola, y no de que la pinza se mueva ni
del pulsador. Es la misma carga que la condición desfavorable de P2, donde además
llevaron la pinza a FALLO varias veces.

**Lo que no se sabe.** No se ha averiguado por qué la consola estropea las
lecturas. Una hipótesis, sin comprobar, es que sus interrupciones retrasen la
atención del I2C en el ESP32 clásico. Tampoco está demostrado que los tres ciclos de
la repetición 1 tengan la misma causa: la telemetría solo muestra uno de cada diez
ciclos y no dejaron rastro. El README describe un caso parecido, 0xFF en todos los
bytes sin error, cuando el esclavo deja de transmitir a mitad de una lectura.

La corrección sería que `actuador_leer()` rechazara una posición mayor que la
apertura máxima y que la lectura contara como fallida. No se ha hecho, para no
cambiar el sistema entre unas medidas y otras. Una suma de comprobación en la
trama cubriría también los valores corruptos que caen dentro del rango.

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
