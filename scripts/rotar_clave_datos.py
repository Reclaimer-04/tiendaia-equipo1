import base64, os, time
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from sqlalchemy import create_engine, text

vieja = AESGCM(base64.b64decode(os.environ["CLAVE_ANTERIOR"]))
nueva = AESGCM(base64.b64decode(os.environ["CLAVE_NUEVA"]))
CONTEXTO = b"tiendaia"

engine = create_engine(os.environ["DATABASE_URL"])
inicio = time.perf_counter()

with engine.begin() as c:
    filas = c.execute(text("SELECT id, correo_cif FROM clientes")).all()
    for id_, token in filas:
        crudo = base64.b64decode(token)
        claro = vieja.decrypt(crudo[:12], crudo[12:], CONTEXTO)
        nonce = os.urandom(12)
        nuevo_token = base64.b64encode(nonce + nueva.encrypt(nonce, claro, CONTEXTO)).decode()
        c.execute(text("UPDATE clientes SET correo_cif = :c WHERE id = :i"), {"c": nuevo_token, "i": id_})

print(f"{len(filas)} clientes recifrados en {time.perf_counter() - inicio:.1f} s")
