"""Comprueba en Windows, con Modiffica ya instalado, que sale en «Abrir con» con su nombre y que se puede elegir como predeterminado.

Uso:  "%LOCALAPPDATA%\\Programs\\Modiffica\\python\\python.exe" -s herramientas/probar_abrir_con.py "%LOCALAPPDATA%\\Programs\\Modiffica"
"""
import ctypes, sys, winreg
from ctypes import POINTER, byref, c_int, c_uint32, c_void_p, c_wchar_p

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, sys.argv[1])
from modiffica import predeterminado as P  # noqa: E402


def check(ok, what, detail=""):
    print(("OK   " if ok else "FALLO") + " " + what + ("" if ok else f"\n     {detail}"))
    if not ok:
        sys.exit(1)


def metodo(obj, i, *tipos):
    """El método número i de un objeto COM."""
    tabla = ctypes.cast(obj, POINTER(POINTER(c_void_p)))[0]
    return lambda *a: ctypes.WINFUNCTYPE(ctypes.c_long, c_void_p, *tipos)(tabla[i])(obj, *a)


def abrir_con(ext):
    """Lo que Windows enseña en «Abrir con»: (nombre, icono, recomendado)."""
    ctypes.windll.ole32.CoInitialize(None)
    lista, out = c_void_p(), []
    if ctypes.windll.shell32.SHAssocEnumHandlers(c_wchar_p(ext), 0, byref(lista)) != 0:
        return out
    while True:
        h, n = c_void_p(), c_uint32()
        if metodo(lista, 3, c_uint32, c_void_p, c_void_p)(1, byref(h), byref(n)) != 0 or not n.value:
            return out
        nombre, icono, i = c_wchar_p(), c_wchar_p(), c_int()
        metodo(h, 4, c_void_p)(byref(nombre))
        metodo(h, 5, c_void_p, c_void_p)(byref(icono), byref(i))
        out.append((nombre.value, icono.value, metodo(h, 6)() == 0))


faltan = [(c, n, v, P.leer(c, n)) for c, n, v in P.claves() if P.leer(c, n) != v]
check(not faltan, "el instalador escribe lo mismo que predeterminado.py", faltan)
lista = abrir_con(".pdf")
print("     «Abrir con»:", lista)
mios = [x for x in lista if x[0] == "Modiffica"]
check(len(mios) == 1 and mios[0][2], "Modiffica sale en «Abrir con» con su nombre, entre los recomendados")
check((mios[0][1] or "").lower().endswith("modiffica.ico"), "y con su icono", mios)
check(P.posible() and not P.paquete(), "se puede ofrecer como predeterminado")
print("     ¿ya es el predeterminado?", P.es_predeterminado())
# Quien viene de una versión anterior solo tiene lo antiguo: al abrir Modiffica se completa.
winreg.DeleteKey(winreg.HKEY_CURRENT_USER, P.CAPACIDADES + r"\FileAssociations")
check(not P.registrado(), "se nota si falta algo")
P.registrar()
check(P.registrado(), "al abrir Modiffica se completa lo que falta")
