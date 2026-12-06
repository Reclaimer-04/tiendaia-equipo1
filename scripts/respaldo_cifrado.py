import base64
import hashlib
import json
import os
import sys
from datetime import datetime

import boto3
import requests
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

MAESTRA = AESGCM(base64.b64decode(os.environ["CLAVE_MAESTRA"]))

BUCKET = os.getenv("S3_BUCKET_RESPALDOS", "tiendaia-respaldos")

s3 = boto3.client(
    "s3",
    endpoint_url=os.getenv("S3_ENDPOINT"),
    aws_access_key_id=os.getenv("S3_ACCESS_KEY"),
    aws_secret_access_key=os.getenv("S3_SECRET_KEY"),
    region_name=os.getenv("S3_REGION", "us-east-1"),
)


def respaldar():
    gw = os.getenv("GATEWAY_URL", "https://localhost")

    resp = requests.get(
        f"{gw}/api/ventas",
        timeout=30,
        headers={"Authorization": f"Bearer {os.environ['TOKEN']}"}
    )

    resp.raise_for_status()

    ventas = resp.json()
    claro = json.dumps(ventas).encode()

    llave_datos = AESGCM.generate_key(bit_length=256)

    n1 = os.urandom(12)
    n2 = os.urandom(12)

    sobre = {
        "llave_cifrada": base64.b64encode(
            n1 + MAESTRA.encrypt(n1, llave_datos, None)
        ).decode(),

        "datos": base64.b64encode(
            n2 + AESGCM(llave_datos).encrypt(n2, claro, None)
        ).decode(),

        "sha256_claro": hashlib.sha256(claro).hexdigest(),
    }

    clave = f"ventas/{datetime.now():%Y%m%d-%H%M%S}.json.enc"

    s3.put_object(
        Bucket=BUCKET,
        Key=clave,
        Body=json.dumps(sobre).encode()
    )

    print(
        f"respaldo {clave}: "
        f"{len(ventas)} ventas, {len(claro)} bytes en claro"
    )


def restaurar(clave):
    objeto = s3.get_object(Bucket=BUCKET, Key=clave)

    sobre = json.loads(
        objeto["Body"].read()
    )

    k = base64.b64decode(sobre["llave_cifrada"])

    llave_datos = MAESTRA.decrypt(
        k[:12],
        k[12:],
        None
    )

    d = base64.b64decode(sobre["datos"])

    claro = AESGCM(llave_datos).decrypt(
        d[:12],
        d[12:],
        None
    )

    ok = (
        hashlib.sha256(claro).hexdigest()
        == sobre["sha256_claro"]
    )

    print(
        f"restauradas {len(json.loads(claro))} ventas; "
        f"integridad {'OK' if ok else 'FALLÓ'}"
    )


if __name__ == "__main__":
    if sys.argv[1] == "respaldar":
        respaldar()
    else:
        restaurar(sys.argv[2])