# Inventario de Secretos – Laboratorio 7 (Cómputo en la Nube)

## Tabla de Inventario

| Secreto | Dónde se guarda | Quién lo usa | ¿Visible en `docker inspect`? | Cómo se rotaría |
| :--- | :--- | :--- | :--- | :--- |
| **`MYSQL_ROOT_PASSWORD`** | `.env` | Contenedor `mysql` (administración de BD) | **Sí** (en `Config.Env` de `mysql`) | Ejecutar `ALTER USER 'root'@'%' IDENTIFIED BY ...` en MySQL, actualizar `.env` y recrear `mysql`. |
| **`MYSQL_PASSWORD`** | `.env` | Contenedor `mysql` y microservicios que conectan a la BD relacional | **Sí** (en `Config.Env` de `mysql` y servicios consumidores) | Cambiar contraseña del usuario de aplicación en MySQL, actualizar `.env` y recrear `mysql` y los servicios afectados. |
| **`SUPABASE_KEY`** | `.env` | Microservicios que consultan la base de datos en Supabase (`clientes`, `productos`, `ventas`, etc.) | **Sí** (en `Config.Env` de los microservicios consumidores) | Rotar la clave `service_role` desde el panel de Supabase, actualizar `.env` y recrear los servicios. |
| **`JWT_SECRET`** | `.env` | `auth` (firma los tokens JWT) y `gateway` (verifica la firma) | **Sí** (en `Config.Env` de `auth` y `gateway`) | Generar una nueva cadena aleatoria (`secrets.token_urlsafe(48)`), actualizar `.env` y recrear `auth` y `gateway`; invalida todos los tokens vigentes. |
| **`ADMIN_PASSWORD`** | `.env` | Servicio `auth` (creación/validación inicial del usuario `admin`) | **Sí** (en `Config.Env` de `auth`) | Actualizar el valor en `.env` (o el hash en BD) y recrear el contenedor `auth`. |
| **`API_KEY_GATEWAY`** | `.env` | `gateway` (`API_KEY`) y clientes/perímetro autorizados | **Sí** (en `Config.Env` de `gateway`) | Generar nuevo token `tia_...`, actualizar `.env` y recrear `gateway`. |
| **`API_KEY_CLIENTES` / `PRODUCTOS` / `VENTAS` / `IA` / `IMAGENES` / `NOTIFICACIONES`** | `.env` | `gateway` (envía cabecera) y cada microservicio interno (valida cabecera) | **Sí** (en `Config.Env` de `gateway` y cada servicio respectivo) | Generar nuevo token `tia_...` por servicio, actualizar `.env` y recrear `gateway` y el microservicio afectado. |
| **`RABBITMQ_DEFAULT_USER` / `RABBITMQ_DEFAULT_PASS`** | `.env` | Broker `rabbitmq` (usuario administrador) | **Sí** (en `Config.Env` de `rabbitmq`) | Cambiar contraseña con `rabbitmqctl change_password`, actualizar `.env` y recrear `rabbitmq`. |
| **`RMQ_CLAVE_VENTAS` / `IA` / `WORKER` / `NOTIF`** | `.env` | Broker `rabbitmq` y cada microservicio/worker publicador o consumidor | **Sí** (en `Config.Env` de `rabbitmq` y cada servicio) | Cambiar la contraseña de cada usuario AMQP en RabbitMQ, actualizar `.env` y recrear los contenedores consumidores. |
| **`S3_IMAGENES_SECRET`** | `.env` y `seaweed/s3.json` | Microservicio `imagenes` y servidor de objetos `seaweedfs` | **Sí** en `imagenes` (`Config.Env`); **No** en `seaweedfs` (montado como archivo) | Actualizar `secretKey` de `svc-imagenes` en `seaweed/s3.json` y `.env`, reiniciar `seaweedfs` y recrear `imagenes`. |
| **`S3_ADMIN_SECRET`** (`admin` en `s3.json`) | `seaweed/s3.json` (y entorno de ejecución de respaldos) | Servidor `seaweedfs` y script `scripts/respaldo_cifrado.py` | **No** en `seaweedfs` (montado por volumen de solo lectura) | Modificar `secretKey` de `admin` en `seaweed/s3.json`, reiniciar `seaweedfs` y actualizar la variable al lanzar respaldos. |
| **`clave_datos`** | `secretos/clave_datos.txt` (Docker Secret) | Servicio `clientes` (cifrado simétrico AES-GCM de campos sensibles como correo/teléfono) | **No** (montado en `/run/secrets/clave_datos`, no pasa por `Config.Env`) | Generar nueva clave, descifrar registros existentes con la clave anterior, re-cifrar con la nueva en `secretos/clave_datos.txt` y recrear `clientes`. |
| **`clave_indice`** | `secretos/clave_indice.txt` (Docker Secret) | Servicio `clientes` (cálculo de HMAC-SHA256 / blind index para búsquedas sin descifrar) | **No** (montado en `/run/secrets/clave_indice`, no pasa por `Config.Env`) | Generar nueva clave HMAC en `secretos/clave_indice.txt`, recalcular todos los índices ciegos en la base de datos y recrear `clientes`. |
| **`CLAVE_MAESTRA`** | `.env` (KEK – Key Encryption Key) | Script `scripts/respaldo_cifrado.py` (cifra y descifra la `llave_datos` de cada sobre) | **No** (no reside en servicios permanentes; solo se inyecta al ejecutar el script) | Generar una nueva clave AES-256 base64, descargar los sobres `.json.enc`, descifrar la DEK con la clave vieja y re-cifrarla con la nueva. |
| **`llave_datos` (DEK)** | Dentro de cada objeto `.json.enc` en S3 (cifrada bajo `CLAVE_MAESTRA`) | Script `scripts/respaldo_cifrado.py` | **No** (se genera en memoria y nunca se almacena en claro) | Rotación automática en cada respaldo nuevo (`AESGCM.generate_key(bit_length=256)`). |

## Observaciones sobre `docker inspect` (Parte B, Paso 5)

1. **Variables de entorno (`environment:` en `docker-compose.yml`):** Al ejecutar `docker inspect tiendaia-equipo1-gateway-1`, secretos como `JWT_SECRET` y `API_KEY` aparecen en texto plano dentro del arreglo `Config.Env`. Esto implica que cualquier usuario o proceso con acceso al daemon/socket de Docker puede leer todas las credenciales de los servicios que reciben secretos por variables de entorno.
2. **Docker Secrets y archivos montados (`/run/secrets/...` y volúmenes):** Los secretos almacenados en `secretos/clave_datos.txt` y `secretos/clave_indice.txt` (inyectados mediante la sección `secrets:` de Docker Compose) así como `seaweed/s3.json` (montado como archivo de solo lectura) **no aparecen** en `Config.Env` al hacer `docker inspect`, reduciendo la superficie de exposición frente a inspección de metadatos, logs de entorno o volcados de configuración.

## Resultado de auditoría con Trivy y Git History (Parte D, Paso 2 y 3)

- **Revisión de historial (`git log -p`):** Sin secretos reales expuestos; únicamente figuran nombres de variables y valores de ejemplo (`ejemplo_ventas`, `CLAVE_MAESTRA=`).
- **Escaneo Trivy (`aquasec/trivy fs --scanners secret`):**
  - **Archivos del Lab 7 (`.env.ejemplo`, `scripts/`, `docker-compose.yml`, `seaweed/s3.json`):** `0` secretos detectados.
  - **Hallazgo en `imagenes/almacen_azure.py:8` (`CRITICAL: azure-storage-account-key`):** Corresponde a la clave pública predeterminada del emulador local **Azurite** (`devstoreaccount1`), utilizada únicamente en entornos locales de desarrollo (no corresponde a una credencial productiva ni a secretos de `.env` o `secretos/`).
