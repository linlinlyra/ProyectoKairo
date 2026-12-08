"""Muestra los resultados guardados del Avance 3 en una consola de Windows."""

import ctypes
import json
from ctypes import wintypes
from pathlib import Path


def preparar_consola():
    class Fuente(ctypes.Structure):
        _fields_ = [
            ("tam", wintypes.ULONG), ("indice", wintypes.DWORD),
            ("ancho", ctypes.c_short), ("alto", ctypes.c_short),
            ("familia", wintypes.UINT), ("peso", wintypes.UINT),
            ("nombre", wintypes.WCHAR * 32),
        ]

    kernel = ctypes.windll.kernel32
    kernel.GetStdHandle.restype = wintypes.HANDLE
    consola = wintypes.HANDLE(kernel.GetStdHandle(-11))
    ventana = kernel.GetConsoleWindow()
    user = ctypes.windll.user32
    dpi = user.GetDpiForWindow(ventana) or 96
    fuente = Fuente()
    fuente.tam = ctypes.sizeof(fuente)
    if kernel.GetCurrentConsoleFontEx(consola, False, ctypes.byref(fuente)):
        fuente.ancho = 0
        fuente.alto = round(16 * dpi / 72)
        fuente.nombre = "Consolas"
        kernel.SetCurrentConsoleFontEx(consola, False, ctypes.byref(fuente))
    user.ShowWindow(ventana, 3)
    kernel.SetConsoleTitleW("Kairo | Avance 3 | Resultados de evaluacion")


def mostrar():
    ruta = Path(__file__).resolve().parents[1] / "resultados/avance3/resumen.json"
    datos = json.loads(ruta.read_text(encoding="utf-8"))
    nombres = {
        "astar_perfecto": "A* mapa perfecto",
        "astar_desactualizado": "A* mapa desactualizado",
        "difuso_continuo": "Difuso continuo",
        "difuso_discreto": "Difuso discreto",
        "dqn": "DQN",
    }
    print(f" KAIRO   |   AVANCE 3   |   Semilla {datos['semilla']}\n")
    print(" Evaluación en Gazebo\n")
    print(f" {'Método':<23} {'Epis.':>5} {'Metas':>6} {'Choques':>8} {'Agotados':>9} {'Éxito':>7}")
    print(" " + "-" * 63)
    for caso in datos["metodos"]:
        print(f" {nombres[caso['metodo']]:<23} {caso['episodios_validos']:>5}"
              f" {caso['exitos']:>6} {caso['colisiones']:>8}"
              f" {caso['tiempos_agotados']:>9} {caso['tasa_exito']:>7.0%}")
    brecha = datos["brecha_dqn"]
    n = brecha["episodios_pareados"]
    print(f"\n DQN | Mismos pesos y mismos {n} escenarios\n")
    for nombre, clave in [("Gymnasium (entorno rápido)", "exitos_gym"), ("Gazebo", "exitos_gazebo")]:
        metas = brecha[clave]
        print(f" {nombre:<27} {metas}/{n} metas   {metas/n:.0%}")
    print(f"\n Brecha (Gymnasium menos Gazebo): {brecha['gym_menos_gazebo_pp']:+g} puntos porcentuales.")
    print("\n Fuente: resultados/avance3/resumen.json")


if __name__ == "__main__":
    preparar_consola()
    mostrar()
