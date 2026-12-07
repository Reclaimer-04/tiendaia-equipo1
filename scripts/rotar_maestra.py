"""Parte F, Paso 3: re-envuelve llave_cifrada de todos los respaldos en S3 con una llave maestra nueva
sin tocar el campo 'datos'.
Uso:
  CLAVE_MAESTRA_ANTERIOR=<b64> CLAVE_MAESTRA_NUEVA=<b64> python scripts/rotar_maestra.py
"""
import base64
import json
import os
import time

import boto3
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

vieja = AESGCM(base64.b64decode(os.environ["CLAVE_MAESTRA_ANTERIOR"]))
nueva = AESGCM(base64.b64decode(os.environ["CLAVE_MAESTRA_NUEVA"]))
BUCKET = os.getenv("S3_BUCKET_RESPALDOS", "tiendaia-respaldos")

s3 = boto3.client(
    "s3",
    endpoint_url=os.getenv("S3_ENDPOINT"),
    aws_access_key_id=os.getenv("S3_ACCESS_KEY"),
    aws_secret_access_key=os.getenv("S3_SECRET_KEY"),
    region_name=os.getenv("S3_REGION", "us-east-1"),
)

inicio = time.perf_counter()
paginator = s3.get_paginator("list_objects_v2")
total = 0

for page in paginator.paginate(Bucket=BUCKET, Prefix="ventas/"):
    for obj in page.get("Contents", []):
        clave = obj["Key"]
        if not clave.endswith(".json.enc"):
            continue
        sobre = json.loads(s3.get_object(Bucket=BUCKET, Key=clave)["Body"].read())
        k = base64.b64decode(sobre["llave_cifrada"])
        llave_datos = vieja.decrypt(k[:12], k[12:], None)
        n1 = os.urandom(12)
        sobre["llave_cifrada"] = base64.b64encode(n1 + nueva.encrypt(n1, llave_datos, None)).decode()
        s3.put_object(Bucket=BUCKET, Key=clave, Body=json.dumps(sobre).encode())
        total += 1

print(f"{total} respaldos re-envueltos en {(time.perf_counter() - inicio) * 1000:.1f} ms")
