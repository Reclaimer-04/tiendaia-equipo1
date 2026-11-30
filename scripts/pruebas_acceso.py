"""Matriz de pruebas de acceso de TiendaIA (Laboratorio 6).

Uso:
python scripts/pruebas_acceso.py http://localhost:8081

Lee ADMIN_PASSWORD y JWT_SECRET del archivo .env.
"""

import base64
import json
import subprocess
import sys
import time

import jwt
import requests

GW = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8081"

ENV = dict(
    l.strip().split("=", 1)
    for l in open(".env", encoding="utf-8")
    if "=" in l and not l.startswith("#")
)

CLAVES = {
    "admin": ENV["ADMIN_PASSWORD"],
    "vendedor": "vende-2026-seguro",
    "analista": "anali-2026-seguro",
}

resultados = []


def login(usuario):
    """Devuelve el JWT del usuario."""
    r = requests.post(
        f"{GW}/api/auth/login",
        timeout=10,
        json={
            "usuario": usuario,
            "contrasena": CLAVES[usuario]
        }
    )
    r.raise_for_status()
    return r.json()["access_token"]


def alterar(token):
    """Modifica el payload sin volver a firmar."""

    cab, carga, firma = token.split(".")

    datos = json.loads(
        base64.urlsafe_b64decode(
            carga + "=" * (-len(carga) % 4)
        )
    )

    datos["roles"] = ["admin"]

    nueva = base64.urlsafe_b64encode(
        json.dumps(datos).encode()
    ).decode()

    return f"{cab}.{nueva.rstrip('=')}.{firma}"


def probar(nombre, esperado, metodo, ruta, token=None, cuerpo=None):
    cab = {"Authorization": f"Bearer {token}"} if token else {}

    r = requests.request(
        metodo,
        f"{GW}{ruta}",
        json=cuerpo,
        headers=cab,
        timeout=30,
    )

    resultados.append(
        (nombre, esperado, r.status_code)
    )

    time.sleep(0.15)


def directo(nombre, esperado, clave=""):
    codigo = (
        "import requests; "
        "print(requests.get("
        "'http://clientes:8000/clientes', "
        f"headers={{'x-api-key':'{clave}'}}"
        ").status_code)"
    )

    salida = subprocess.run(
        [
            "docker",
            "compose",
            "exec",
            "-T",
            "ventas",
            "python",
            "-c",
            codigo,
        ],
        capture_output=True,
        text=True,
    )

    resultados.append(
        (
            nombre,
            esperado,
            int(salida.stdout.strip() or 0),
        )
    )


T = {u: login(u) for u in CLAVES}

expirado = jwt.encode(
    {
        "sub": "admin",
        "roles": ["admin"],
        "exp": int(time.time()) - 60,
    },
    ENV["JWT_SECRET"],
    algorithm="HS256",
)

probar(
    "login con contraseña incorrecta",
    401,
    "POST",
    "/api/auth/login",
    cuerpo={
        "usuario": "admin",
        "contrasena": "incorrecta",
    },
)

probar(
    "GET clientes sin token",
    401,
    "GET",
    "/api/clientes",
)

probar(
    "GET clientes con token alterado",
    401,
    "GET",
    "/api/clientes",
    alterar(T["vendedor"]),
)

probar(
    "GET clientes con token expirado",
    401,
    "GET",
    "/api/clientes",
    expirado,
)

probar(
    "GET productos sin token",
    200,
    "GET",
    "/api/productos",
)

probar(
    "vendedor: POST productos",
    403,
    "POST",
    "/api/productos",
    T["vendedor"],
    {"nombre": "Prueba", "precio": 1.0},
)

probar(
    "analista: GET ventas",
    200,
    "GET",
    "/api/ventas",
    T["analista"],
)

directo(
    "Clientes directo sin clave",
    401,
)

directo(
    "Clientes directo con clave falsa",
    403,
    "tia_falsa",
)

# vendedor puede crear clientes
probar(
    "vendedor: POST clientes",
    201,
    "POST",
    "/api/clientes",
    T["vendedor"],
    {
        "nombre": "Cliente Prueba",
        "correo": f"prueba{int(time.time())}@ejemplo.com"
    }
)

# vendedor puede registrar ventas
probar(
    "vendedor: POST ventas",
    201,
    "POST",
    "/api/ventas",
    T["vendedor"],
    {
        "cliente_id": 1,
        "producto_id": 1,
        "cantidad": 1
    }
)

# analista no puede registrar ventas
probar(
    "analista: POST ventas",
    403,
    "POST",
    "/api/ventas",
    T["analista"],
    {
        "cliente_id": 1,
        "producto_id": 1,
        "cantidad": 1
    }
)

# analista no puede entrenar
probar(
    "analista: POST ia/train",
    403,
    "POST",
    "/api/ia/train",
    T["analista"]
)

# admin sí puede entrenar
probar(
    "admin: POST ia/train",
    200,
    "POST",
    "/api/ia/train",
    T["admin"]
)

# vendedor no puede borrar clientes
probar(
    "vendedor: DELETE clientes",
    403,
    "DELETE",
    "/api/clientes/1",
    T["vendedor"]
)

def prueba_rmq(nombre, esperado, servicio, accion, destino):
    codigo = open("scripts/prueba_rmq.py", encoding="utf-8").read()

    salida = subprocess.run(
        [
            "docker",
            "compose",
            "exec",
            "-T",
            servicio,
            "python",
            "-",
            accion,
            destino,
        ],
        input=codigo,
        capture_output=True,
        text=True,
    )

    obtenido = "PERMITIDO"

    if "RECHAZADO" in salida.stdout:
        obtenido = "RECHAZADO"

    resultados.append(
        (
            nombre,
            esperado,
            obtenido
        )
    )


prueba_rmq(
    "worker publica en tienda.eventos",
    "RECHAZADO",
    "worker",
    "publicar",
    "tienda.eventos"
)

prueba_rmq(
    "ventas lee inferencias",
    "RECHAZADO",
    "ventas",
    "leer",
    "inferencias"
)

prueba_rmq(
    "ia lee notificaciones",
    "RECHAZADO",
    "ia",
    "leer",
    "notificaciones"
)

prueba_rmq(
    "worker lee inferencias",
    "PERMITIDO",
    "worker",
    "leer",
    "inferencias"
)


# --- Pruebas de gestión y revocación de API keys (Lab. 7 - Paso 5) ---
probar(
    "vendedor: DELETE auth/servicios",
    403,
    "DELETE",
    "/api/auth/servicios/notificaciones",
    T["vendedor"],
)

# Asegurar una clave activa en notificaciones para probar su revocación (204)
probar(
    "admin: POST auth/servicios",
    201,
    "POST",
    "/api/auth/servicios",
    T["admin"],
    {"servicio": "notificaciones"},
)

probar(
    "admin: DELETE auth/servicios",
    204,
    "DELETE",
    "/api/auth/servicios/notificaciones",
    T["admin"],
)

probar(
    "admin: DELETE servicio inexistente",
    404,
    "DELETE",
    "/api/auth/servicios/inexistente",
    T["admin"],
)

# --- Prueba de línea de auditoría JSON de un DELETE (Lab. 7 - Paso 5) ---
def prueba_auditoria_delete():
    salida = subprocess.run(
        ["docker", "compose", "logs", "--no-log-prefix", "--tail", "60", "gateway"],
        capture_output=True,
        text=True,
    )
    campos_requeridos = {"timestamp", "usuario", "metodo", "ruta", "estado"}
    encontrado = False
    for linea in salida.stdout.splitlines():
        linea = linea.strip()
        if linea.startswith("{") and linea.endswith("}"):
            try:
                data = json.loads(linea)
                if campos_requeridos.issubset(data.keys()) and data.get("metodo") == "DELETE":
                    encontrado = True
                    break
            except json.JSONDecodeError:
                pass
    obtenido = "OK_DELETE" if encontrado else "SIN_LOG_DELETE"
    resultados.append(("gateway: auditoria JSON de DELETE", "OK_DELETE", obtenido))

prueba_auditoria_delete()

print(f"{'Prueba':45} {'Esperado':>12} {'Obtenido':>12}")

for nombre, esperado, obtenido in resultados:
    marca = "OK" if esperado == obtenido else "FALLA"
    print(
        f"{nombre:45} "
        f"{str(esperado):>12} "
        f"{str(obtenido):>12} "
        f"{marca}"
    )



