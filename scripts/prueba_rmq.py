"""Lab. 6, Parte F: prueba un permiso de RabbitMQ con el usuario del contenedor.

Uso:
docker compose exec -T worker python - publicar tienda.eventos < scripts/prueba_rmq.py
"""

import os
import sys

import pika
from pika.exceptions import ChannelClosedByBroker

accion = sys.argv[1]
destino = sys.argv[2]

conexion = pika.BlockingConnection(
    pika.URLParameters(os.environ["RABBITMQ_HOST"])
)

canal = conexion.channel()

try:
    if accion == "publicar":
        canal.confirm_delivery()
        canal.basic_publish(
            exchange=destino,
            routing_key="prueba",
            body=b"falso",
        )
    else:
        canal.basic_get(queue=destino)

    print("PERMITIDO")

except ChannelClosedByBroker as e:
    print("RECHAZADO:", e.reply_code, e.reply_text)

conexion.close()