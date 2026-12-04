import base64
import hashlib
import hmac
import os
from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


def _clave(nombre: str) -> bytes:
    ruta = os.getenv(f"{nombre}_FILE")
    valor = open(ruta).read().strip() if ruta else os.environ[nombre]
    return base64.b64decode(valor)


_aes = AESGCM(_clave("CLAVE_DATOS"))
_k_indice = _clave("CLAVE_INDICE")


class DatoAlterado(Exception):
    pass


def cifrar(texto: str, contexto: bytes = b"tiendaia") -> str:
    nonce = os.urandom(12)
    return base64.b64encode(nonce + _aes.encrypt(nonce, texto.encode(), contexto)).decode()


def descifrar(token: str, contexto: bytes = b"tiendaia") -> str:
    crudo = base64.b64decode(token)
    try:
        return _aes.decrypt(crudo[:12], crudo[12:], contexto).decode()
    except InvalidTag:
        raise DatoAlterado("El dato cifrado fue modificado o la clave es incorrecta")


def indice(texto: str) -> str:
    return hmac.new(_k_indice, texto.strip().lower().encode(), hashlib.sha256).hexdigest()