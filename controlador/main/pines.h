/* pines.h - los pines de la placa del control, en un solo sitio.
 *
 * Cada número de pin se escribe aquí y en ningún otro fichero de código. Los
 * componentes los reciben al iniciarse, y la tabla de pines del README tiene
 * que decir lo mismo que este fichero.
 *
 * GPIO_NUM_NC significa «sin conectar»: el repositorio llega así a propósito,
 * porque elegir los pines es parte del trabajo. Mientras falte alguno, la
 * pinza no arranca y lo indica en el monitor.
 *
 * Para elegirlos hacen falta el esquema de la placa y la tabla de pines de la
 * hoja de características del ESP32-S3. Quedan descartados los de la memoria
 * externa, los de arranque, los del USB y la consola y los que ya usa la placa.
 */
#pragma once

#include "driver/gpio.h"
#include "sdkconfig.h"

/* ---- El control de la pinza --------------------------------------------- */

/* Los números de pin no valen de un chip a otro: en el ESP32 clásico, el 1 es
 * la consola y el 8 y el 9 son de la memoria flash. Por eso hay un juego por
 * chip. */
#if CONFIG_IDF_TARGET_ESP32

/* ESP32-WROOM-32, la placa del control en el hardware en el lazo. Descartados:
 * 6 a 11 (flash), 0, 2, 5, 12 y 15 (arranque), 1 y 3 (consola). */
#define PIN_SDA         GPIO_NUM_21
#define PIN_SCL         GPIO_NUM_22

/* ADC1: del GPIO32 al GPIO39. El ADC2 lo rechaza sensor_fuerza.c. El 34 es
 * solo de entrada, que es lo que hace falta aquí. */
#define PIN_FUERZA      GPIO_NUM_34

/* Necesita pull-up interna, que del GPIO34 al GPIO39 no existe. */
#define PIN_PULSADOR    GPIO_NUM_27

/* El LED de alarma, con su resistencia, entre el pin y masa. */
#define PIN_ALARMA      GPIO_NUM_26

#else

/* El bus I2C hacia el controlador del actuador. */
#define PIN_SDA         GPIO_NUM_2
#define PIN_SCL         GPIO_NUM_1

/* La entrada analógica del sensor de fuerza. Tiene que ser un pin del ADC1:
 * en el ESP32-S3, del GPIO1 al GPIO10. */
#define PIN_FUERZA      GPIO_NUM_8

/* El pulsador que abre y cierra la pinza, entre el pin y masa. El programa
 * activa la resistencia de pull-up interna: suelto se lee 1 y pulsado, 0. */
#define PIN_PULSADOR    GPIO_NUM_5

/* El LED de alarma, con su resistencia, entre el pin y masa. */
#define PIN_ALARMA      GPIO_NUM_9

#endif

/* ---- La pinza simulada en esta placa ------------------------------------ */

/* Solo se usan con la opción «Simular la pinza en esta placa». El bus del
 * simulador se une con dos puentes al del control (SIM_SDA con PIN_SDA y
 * SIM_SCL con PIN_SCL), y su salida PWM va al filtro RC y de ahí a
 * PIN_FUERZA. */
#define PIN_SIM_SDA     GPIO_NUM_NC
#define PIN_SIM_SCL     GPIO_NUM_NC
#define PIN_SIM_FUERZA  GPIO_NUM_NC
