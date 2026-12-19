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

Las condiciones son las de U5-S3, que recoge el documento de apoyo del taller. El
resultado, en una frase: **la cota de RT4 es de 62,5 ms y no garantiza los 50, aunque
el peor valor observado sea de 41,9.**

### Cómo se miden las esperas

`ctrl tiempos` no ve las esperas. Se ha añadido `ctrl esperas`
(`componentes/pinza_control/esperas.c`), que toma una marca de tiempo antes y otra
después de las transacciones I2C de cada ciclo y del `printf()` de cada línea de
telemetría. Esa duración incluye también la CPU que gasta el controlador del
periférico y las expulsiones, así que es mayor que la espera pura.

| Operación | Uso normal, media y máximo | Con la carga de P2, media y máximo |
| --- | --- | --- |
| Las dos transacciones I2C de un ciclo | 1536,8 y 1673 µs | 1587,2 y 24 008 µs |
| El `printf()` de una línea | 2340,2 y 2419 µs | 8826,1 y 30 284 µs |

Evidencias: [`P4_esperas_normal.txt`](docs/evidencias/P4_esperas_normal.txt) y
[`P4_esperas_carga.txt`](docs/evidencias/P4_esperas_carga.txt), con sus sesiones
completas en
[`P4_esperas_normal_sesion.txt`](docs/evidencias/P4_esperas_normal_sesion.txt) y
[`P4_esperas_carga_sesion.txt`](docs/evidencias/P4_esperas_carga_sesion.txt).

### Los datos

En milisegundos. El análisis es el del uso normal, sin errores del I2C y sin que la
consola escriba a la vez.

| Dato | Medido | Con margen | De dónde sale |
| --- | --- | --- | --- |
| C_V | 0,104 | 0,125 | Mayor máximo de todas las pruebas, en P4 con carga |
| C_A | 0,867 | 1,040 | Máximo de P1 |
| C_T | 2,500 | 3,000 | Mayor máximo de todas las pruebas, en `P1_errores_i2c_con_mensajes.txt` |
| C_P | 0,111 | 0,133 | El mismo fichero |
| S_A | 1,673 | 2,008 | Máximo de `ctrl esperas` en uso normal |

| Dato | Valor | Estimado a partir de |
| --- | --- | --- |
| S_T | 0,1 | El `printf()` dura como mucho 2,42 ms y la tarea gasta hasta 2,50 ms de CPU: no se aprecia espera. La línea cabe en la FIFO de la UART si nadie más escribe |
| b, igual para todas | 0,1 | Dentro del mutex del estado solo se copian o actualizan unas decenas de bytes, y en las secciones críticas, menos. Son unos microsegundos |

**Justificación de los estimados y del margen.** A los datos medidos se les suma un
20 %, porque un máximo observado no es una cota. Es un criterio propio y no una
garantía. S_T y b no se han medido: se toman 0,1 ms, muy por encima de los pocos
microsegundos que sugiere el código. Como S_A incluye CPU que ya está en C_A, esa
parte se cuenta dos veces, siempre hacia el lado seguro.

### Los tiempos de respuesta

Con margen, en milisegundos:

| Condición | Cálculo | Resultado | Plazo | |
| --- | --- | --- | --- | --- |
| R_V = C_V + b | 0,125 + 0,1 | 0,22 | 10 | Cumple |
| R_A = C_A + S_A + 3b + C_V | 1,040 + 2,008 + 0,3 + 0,125 | 3,47 | 10 | Cumple |
| R_T = C_T + S_T + 2b + C_V + C_A + S_A | 3,0 + 0,1 + 0,2 + 0,125 + 1,040 + 2,008 | 6,47 | 10 | Cumple |
| R_P, primera vuelta: 2, 4 y 1 activaciones | 30 + 0,133 + 0,2 + 2·0,125 + 4·3,048 + 3,1 | 45,88 | – | Pasa de 40: hay que iterar |
| R_P, segunda vuelta: 3, 5 y 1 | 30 + 0,133 + 0,2 + 3·0,125 + 5·3,048 + 3,1 | 49,05 | – | Los recuentos ya no cambian |
| **RT4 = R_P + 10 + R_A** | 49,05 + 10 + 3,47 | **62,5** | 50 | **No garantizado** |

Con los valores medidos sin ningún margen, la misma cuenta da R_P = 45,8 y
RT4 = 58,8 ms. Tampoco llega, así que el margen no es la causa.

### Comparación con P2

| | Peor caso observado | Cota | Diferencia |
| --- | --- | --- | --- |
| Reposo | 39,1 ms | 62,5 ms | 23,4 ms |
| Desfavorable | 41,9 ms | 62,5 ms | 20,6 ms, solo orientativa: esa carga queda fuera de los datos del análisis |

**Qué término pesa más.** El mayor son los 30 ms del antirrebote, que son parte del
diseño y ocurren de verdad. Después van las cinco activaciones de `apriete`, 15,2 ms,
y ahí está casi todo el pesimismo. La fórmula trata la espera del antirrebote como
si fuera trabajo, y suma todo lo que se ejecuta mientras tanto. Pero el pulsador
está dormido esos 30 ms: que el lazo se ejecute entonces no lo retrasa. Además, dos
tercios de cada activación son S_A, y durante esa espera el procesador está libre.
El resto de la diferencia viene de sumar los peores casos como si coincidieran: el
ciclo entero de espera en la cola, la respuesta más larga del lazo y una línea de
telemetría.

**Qué dice y qué no dice el resultado.** Que lo observado quede por debajo de la
cota es coherente con el análisis, pero no demuestra que RT4 se cumpla siempre. Que
la cota pase de 50 tampoco demuestra que se incumpla. Con estos datos, RT4 se cumple
en todo lo medido y no está garantizado. Para garantizarlo habría que analizar el
antirrebote como una espera y no como cómputo, o acortarlo.

### Utilización

La suma de C máximo entre periodo de las tres tareas periódicas, con los datos
medidos, es 0,104/20 + 0,867/10 + 2,5/100 = 11,7 %. `ctrl tiempos` dio un 11,65 % en
P1 y un 11,30 % en la prueba normal de P4. Coinciden porque parten de los mismos
máximos. Con el margen del 20 % sube al 14,0 %. El procesador está muy descargado:
lo que aprieta los plazos son las esperas, no la CPU.

### Lo que el análisis no cubre

**Con la consola escribiendo sin parar, RT1 se incumple.** Llegó a 16,0 ms con un
límite de 10, y es el único requisito estricto. Las transacciones I2C de un ciclo
duraron hasta 24,0 ms y el lazo gastó hasta 9,4 ms de CPU, lejos de los datos de las
tablas. Coincide con los errores del bus descritos en P3: hubo seis en esta prueba.
Lo más probable es que el tiempo se vaya en escribir los mensajes de error desde el
propio lazo, que espera entonces a la UART. Las 37 sobrefuerzas de esta prueba
fueron lecturas falsas, porque la fuerza no pasó de 5,3 N, pero una verdadera se
habría atendido igual de tarde. El plazo de 4 ms por transacción no basta para
proteger RT1. Mejoras posibles, sin hacer: quitar esos mensajes en la compilación
definitiva, dar un buffer de transmisión a la UART y rechazar las lecturas
imposibles.

**En uso normal, RT2 se incumplió una vez de doce**, con 310 ms y el objeto y la
fuerza del requisito. La sesión muestra un contacto falso a unos 77 mm, sin nada
delante: la pinza pasó a APRETANDO antes de tiempo y siguió cerrando hasta el
objeto. La telemetría no recogió el ciclo que lo causó. Puede ser otra lectura I2C
corrupta o un valor suelto del ADC, y no se ha determinado.

## Fuentes y herramientas

- Código y documentación de la pinza, en su etiqueta `V01-00`.
- ESP-IDF v6.1: `esp_adc/esp32/adc_cali_line_fitting.c`, para la calibración del
  ADC del ESP32 clásico y su ordenada en el origen;
  `soc/esp32/include/soc/adc_channel.h`, para los pines del ADC1; el `i2c_ll.h`
  del ESP32, para la retención del reloj; y la página de GPIO del ESP32 de la
  guía de programación, para los pines descartados.
- Herramienta de asistencia: Claude Code (Anthropic).
