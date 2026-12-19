/* esperas.c - la duración de las esperas. Ver esperas.h.
 *
 * Como en tiempos.c, una sección crítica: cada tarea suma unos números y la
 * consola los copia juntos. El resultado se escribe desde un comando, fuera del
 * camino que se mide. */
#include "esperas.h"

#include <string.h>

#include "freertos/FreeRTOS.h"

static portMUX_TYPE cerrojo = portMUX_INITIALIZER_UNLOCKED;
static espera_medida_t medidas[N_ESPERAS];

void esperas_anotar(espera_t e, uint32_t us)
{
    taskENTER_CRITICAL(&cerrojo);
    medidas[e].n++;
    medidas[e].suma_us += us;
    if (us > medidas[e].max_us) {
        medidas[e].max_us = us;
    }
    taskEXIT_CRITICAL(&cerrojo);
}

void esperas_copiar(espera_medida_t copia[N_ESPERAS])
{
    taskENTER_CRITICAL(&cerrojo);
    memcpy(copia, medidas, sizeof medidas);
    taskEXIT_CRITICAL(&cerrojo);
}

void esperas_borrar(void)
{
    taskENTER_CRITICAL(&cerrojo);
    memset(medidas, 0, sizeof medidas);
    taskEXIT_CRITICAL(&cerrojo);
}
