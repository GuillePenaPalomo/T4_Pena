"""Captura de las evidencias del Taller 4.

Abre las consolas de las dos placas, teclea los comandos de cada prueba y guarda
en docs/evidencias/ los bytes recibidos, sin retocar. Las pulsaciones las da una
persona: un pitido agudo pide la siguiente y uno grave confirma la que ha llegado.

    python captura.py <puerto control> <puerto pinza> p1 p2 p3 ...

Hay que cerrar antes los monitores, porque un puerto serie solo admite un programa.
"""
import pathlib
import re
import sys
import threading
import time

import serial

try:
    import winsound
    def pitar(hz, ms):
        winsound.Beep(hz, ms)
except ImportError:
    def pitar(hz, ms):
        print("\a", end="", flush=True)

AQUI = pathlib.Path(__file__).resolve().parent
PLAZO_PULSACION_S = 120

RE_RT4 = re.compile(rb"RT4 pulsacion -> orden atendida\s+(\d+) medidas, ultima\s+([\d.]+) ms,"
                    rb" peor\s+([\d.]+) ms, limite\s+[\d.]+ ms: (?:NO CUMPLE|cumple)")
RE_RT3 = re.compile(rb"RT3 fallo -> alarma\s+(\d+) medidas, ultima\s+([\d.]+) ms")
RE_PANEL = re.compile(rb"SIM \| pos\s+([\d.]+) mm \| cons\s+([\d.]+) mm")


def decir(texto):
    print(f"[{time.strftime('%H:%M:%S')}] {texto}", flush=True)


class Placa:
    """Una consola serie. Un hilo guarda todo lo que llega."""

    def __init__(self, puerto):
        self.s = serial.Serial()
        self.s.port, self.s.baudrate, self.s.timeout = puerto, 115200, 0.02
        self.s.dtr = self.s.rts = False     # para no reiniciar la placa al abrir
        self.s.open()
        self.buf = bytearray()
        self.fallo = None
        threading.Thread(target=self._leer, daemon=True).start()

    def _leer(self):
        try:
            while True:
                self.buf += self.s.read(4096)
        except Exception as e:              # la placa se ha desconectado
            self.fallo = e

    def marca(self):
        return len(self.buf)

    def desde(self, marca):
        return bytes(self.buf[marca:])

    def reiniciar(self, listo, plazo=10):
        m = self.marca()
        self.s.rts = True
        time.sleep(0.1)
        self.s.rts = False
        self.esperar(m, listo, plazo)

    def esperar(self, marca, texto, plazo):
        fin = time.monotonic() + plazo
        while texto not in self.desde(marca):
            if self.fallo:
                raise RuntimeError(f"{self.s.port}: {self.fallo}")
            if time.monotonic() > fin:
                raise TimeoutError(f"{self.s.port}: no llega {texto!r}. Ultimo recibido: "
                                   f"{self.desde(marca)[-300:]!r}")
            time.sleep(0.005)

    def orden(self, texto, plazo=5):
        """Teclea un comando y espera al siguiente prompt. Devuelve lo recibido."""
        m = self.marca()
        self.s.write(texto.encode() + b"\r")
        self.esperar(m, b"\n> ", plazo)
        return self.desde(m)


class Banco:
    def __init__(self, control, pinza):
        self.ctrl, self.pinza = Placa(control), Placa(pinza)

    def arrancar(self):
        """Primero la pinza, para que el control la encuentre al arrancar."""
        self.pinza.reiniciar(b"Pinza simulada en marcha")
        self.ctrl.reiniciar(b"Control de la pinza en marcha")
        time.sleep(1)
        self.ctrl.orden("ctrl reconocer")
        self.pinza.orden("pinza panel on")

    def guardar(self, nombre, placa, marca):
        (AQUI / nombre).write_bytes(placa.desde(marca))
        decir(f"guardado {nombre}")

    def panel(self):
        filas = RE_PANEL.findall(self.pinza.desde(max(0, self.pinza.marca() - 1200)))
        return [(float(p), float(c)) for p, c in filas]

    def quieta(self, plazo=15):
        """Espera a que la pinza lleve tres lineas del panel sin moverse."""
        fin = time.monotonic() + plazo
        m = self.pinza.marca()
        while time.monotonic() < fin:
            time.sleep(0.1)
            filas = RE_PANEL.findall(self.pinza.desde(m))[-3:]
            if len(filas) == 3:
                for i in (0, 1):
                    v = [float(f[i]) for f in filas]
                    if max(v) - min(v) > 0.2:
                        break
                else:
                    return float(filas[-1][1])
        raise TimeoutError("la pinza no se queda quieta")

    def pulsacion(self):
        """Pide una pulsacion y espera a ver su efecto en la otra placa, para no
        usar la consola del control mientras se mide."""
        reposo = self.quieta()
        pitar(1800, 150)
        fin = time.monotonic() + PLAZO_PULSACION_S
        while abs(self.panel()[-1][1] - reposo) < 1.0:
            if time.monotonic() > fin:
                raise TimeoutError("no llega ninguna pulsacion: revisar el pulsador")
            time.sleep(0.05)
        pitar(600, 100)

    def rt4(self, salida):
        r = RE_RT4.findall(salida)
        return (int(r[-1][0]), float(r[-1][1]), float(r[-1][2])) if r else (0, None, None)


def p1(b):
    """Las situaciones desfavorables de P1, y despues los tiempos y la pila."""
    c, s = b.ctrl, b.pinza
    b.arrancar()
    m = c.marca()
    c.orden("ctrl tiempos borrar")
    c.orden("ctrl telemetria on")
    decir("P1: ordenes por la consola, objetos y fuerzas")
    for objeto, fuerza in (("40 2", "5"), ("40 10", "12"), ("70 1", "0.5"), ("0", "5")):
        s.orden(f"pinza objeto {objeto}")
        c.orden(f"ctrl fuerza {fuerza}")
        c.orden("ctrl cerrar")
        b.quieta()
        c.orden("ctrl estado")
        c.orden("ctrl abrir")
        b.quieta()
    c.orden("ctrl fuerza 5")
    decir("P1: sobrefuerza, sensor con ruido y actuador congelado")
    for _ in range(3):
        s.orden("pinza objeto 40 10")
        c.orden("ctrl cerrar")
        b.quieta()
        s.orden("pinza objeto 42 10")
        time.sleep(1)
        s.orden("pinza sensor ruido")
        time.sleep(1)
        s.orden("pinza sensor normal")
        s.orden("pinza congelar on")
        time.sleep(0.5)
        c.orden("ctrl estado")
        s.orden("pinza congelar off")
        c.orden("ctrl reconocer")
        c.orden("ctrl abrir")
        b.quieta()
    s.orden("pinza objeto 40 2")
    c.orden("ctrl help")
    c.orden("ctrl medidas")
    c.orden("ctrl " + "x" * 50)
    decir("P1: 12 pulsaciones. Pulsar una vez despues de cada pitido agudo")
    for i in range(12):
        b.pulsacion()
        decir(f"P1: pulsacion {i + 1} de 12")
    b.quieta()
    c.orden("ctrl telemetria off")
    c.orden("ctrl medidas")
    time.sleep(0.5)
    t = c.marca()
    c.orden("ctrl tiempos")
    c.orden("ctrl pila")
    c.orden("ctrl pila")    # la segunda incluye lo que la consola uso en la primera
    b.guardar("P1_tiempos_y_pila.txt", c, t)
    b.guardar("P1_sesion_completa.txt", c, m)
    print(c.desde(t).decode("utf-8", "replace"))

    decir("P1: la pinza se reinicia en marcha, errores de I2C")
    t = c.marca()
    c.orden("ctrl tiempos borrar")
    c.orden("ctrl cerrar")
    for _ in range(3):
        s.reiniciar(b"Pinza simulada en marcha")
        time.sleep(1)
        c.orden("ctrl estado")
        c.orden("ctrl reconocer")
        c.orden("ctrl cerrar")
        time.sleep(1)
    c.orden("ctrl abrir")
    time.sleep(2)
    c.orden("ctrl tiempos")
    c.orden("ctrl pila")
    b.guardar("P1_errores_i2c.txt", c, t)
    print(c.desde(t).decode("utf-8", "replace")[-2500:])


def p2_reposo(b, series=3, n=10):
    c = b.ctrl
    c.orden("ctrl telemetria off")
    for k in range(1, series + 1):
        decir(f"P2 en reposo, serie {k}: {n} pulsaciones, una tras cada pitido agudo")
        m = c.marca()
        c.orden("ctrl medidas borrar")
        valores, total = [], 0
        while total < n:
            b.pulsacion()
            b.quieta()
            nuevo, ultima, peor = b.rt4(c.orden("ctrl medidas"))
            if nuevo != total + 1:
                decir(f"aviso: la cuenta pasa de {total} a {nuevo}")
            total = nuevo
            valores.append(ultima)
            decir(f"  {total}: {ultima} ms")
        b.guardar(f"P2_RT4_reposo_serie{k}.txt", c, m)
        decir(f"serie {k}: valores {valores}, peor {peor}")


def p2_desfavorable(b, series=3, n=10):
    """Telemetria activada y la consola escribiendo sin parar: ctrl help y ctrl
    medidas alternados, cada uno en cuanto termina el anterior."""
    c = b.ctrl
    c.orden("ctrl telemetria on")
    for k in range(1, series + 1):
        b.quieta()
        decir(f"P2 desfavorable, serie {k}: {n} pulsaciones, una tras cada pitido agudo")
        m = c.marca()
        c.orden("ctrl medidas borrar")
        valores, total = [], 0
        pedir = time.monotonic() + 1
        fin = None
        while total < n:
            c.orden("ctrl help")
            nuevo, ultima, peor = b.rt4(c.orden("ctrl medidas"))
            ahora = time.monotonic()
            if nuevo > total:
                if nuevo != total + 1:
                    decir(f"aviso: la cuenta pasa de {total} a {nuevo}")
                total = nuevo
                valores.append(ultima)
                decir(f"  {total}: {ultima} ms")
                threading.Thread(target=pitar, args=(600, 100), daemon=True).start()
                pedir, fin = ahora + 3, None
            elif pedir and ahora > pedir:
                threading.Thread(target=pitar, args=(1800, 150), daemon=True).start()
                pedir, fin = None, ahora + PLAZO_PULSACION_S
            elif fin and ahora > fin:
                raise TimeoutError("no llega ninguna pulsacion")
        c.orden("ctrl medidas")
        b.guardar(f"P2_RT4_desfavorable_serie{k}.txt", c, m)
        decir(f"serie {k}: valores {valores}, peor {peor}")
    c.orden("ctrl telemetria off")


def p2(b):
    b.arrancar()
    p2_reposo(b)
    p2_desfavorable(b)


def p3(b, repeticiones=5):
    """El actuador se congela con la pinza apretando."""
    c, s = b.ctrl, b.pinza
    b.arrancar()
    s.orden("pinza objeto 40 2")
    c.orden("ctrl fuerza 5")
    for k in range(1, repeticiones + 1):
        c.orden("ctrl abrir")
        b.quieta()
        c.orden("ctrl cerrar")
        b.quieta()
        s.orden("pinza panel off")
        mc, ms = c.marca(), s.marca()
        c.orden("ctrl medidas borrar")
        c.orden("ctrl telemetria on")
        s.orden("pinza estado")
        time.sleep(0.5 + 0.0137 * k)    # para no repetir siempre la misma fase
        s.orden("pinza congelar on")
        time.sleep(1)
        c.orden("ctrl telemetria off")
        c.orden("ctrl estado")
        c.orden("ctrl medidas")
        c.orden("ctrl reconocer")       # con la averia presente
        time.sleep(0.5)
        c.orden("ctrl estado")
        c.orden("ctrl cerrar")          # en FALLO no se atiende
        time.sleep(0.5)
        c.orden("ctrl estado")
        s.orden("pinza congelar off")
        time.sleep(0.5)
        c.orden("ctrl estado")          # reparada, pero sin reconocer
        c.orden("ctrl reconocer")
        time.sleep(0.5)
        c.orden("ctrl estado")
        s.orden("pinza estado")
        b.guardar(f"P3_congelar_rep{k}_control.txt", c, mc)
        b.guardar(f"P3_congelar_rep{k}_pinza.txt", s, ms)
        s.orden("pinza panel on")
        r = RE_RT3.findall(c.desde(mc))
        decir(f"P3 repeticion {k}: RT3 {r[0][1].decode() if r else 'sin medida'} ms")


PRUEBAS = {"p1": p1, "p2": p2, "p3": p3}

if __name__ == "__main__":
    if len(sys.argv) < 4 or any(p not in PRUEBAS for p in sys.argv[3:]):
        sys.exit(__doc__)
    banco = Banco(sys.argv[1], sys.argv[2])
    for prueba in sys.argv[3:]:
        PRUEBAS[prueba](banco)
    decir("terminado")
    pitar(1200, 600)
