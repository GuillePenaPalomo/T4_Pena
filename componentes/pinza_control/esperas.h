/* esperas.h - cuánto duran las esperas que ctrl tiempos no ve (P4 del Taller 4).
 *
 * El análisis de la U5 necesita S_A, la espera del lazo por el bus I2C, y S_T,
 * la de la telemetría por la UART. No son tiempo de CPU, así que no salen en las
 * estadísticas de FreeRTOS. Aquí se mide, con una marca antes y otra después, lo
 * que dura la operación que espera. Esa duración incluye también la CPU que gasta
 * el controlador del periférico y las expulsiones de tareas más prioritarias, de
 * modo que es mayor que la espera.
 */
#pragma once

#include <stdint.h>

typedef enum {
    ESPERA_I2C,         /* las dos transacciones de un ciclo del lazo */
    ESPERA_UART,        /* el printf de una línea de telemetría       */
    N_ESPERAS,
} espera_t;

typedef struct {
    uint32_t n;
    uint32_t max_us;
    uint64_t suma_us;
} espera_medida_t;

void esperas_anotar(espera_t e, uint32_t us);
void esperas_copiar(espera_medida_t copia[N_ESPERAS]);
void esperas_borrar(void);
