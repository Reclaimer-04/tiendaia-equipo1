# Registro de Riesgos de TiendaIA - Laboratorio 7

## 1. Tabla de Registro de Riesgos

| ID | Riesgo (Amenaza, Vulnerabilidad, Activo) | Hallazgo | P × I Inicial | Nivel Inicial | Tratamiento y Control | P × I Residual | Nivel Residual |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **R-01** | **Envenenamiento de datos (IA):** Un vendedor registra ventas falsas masivas que corrompen el entrenamiento del modelo predictivo (`/ia/train`) | N/A | $3 \times 4 = 12$ | **Alta** | **Mitigar:** Restringir entrenamiento exclusivamente al rol `admin` y validar/auditar distribución de ventas antes de entrenar | $2 \times 4 = 8$ | **Media** |
| **R-02** | **Extracción / Inversión del modelo (IA):** Atacante realiza consultas automatizadas masivas a `/ia/predict` para inferir patrones o datos de entrenamiento | N/A | $3 \times 3 = 9$ | **Media** | **Mitigar:** Exigir JWT válido en API Gateway, aplicar rate limiting en Nginx (`10 req/s`) y no devolver metadatos sensibles | $2 \times 2 = 4$ | **Baja** |
| **R-03** | **Pérdida de llave de cifrado (Datos personales):** Extravío de `clave_datos` deja irrecuperables todos los correos cifrados de clientes en MySQL | N/A | $2 \times 5 = 10$ | **Alta** | **Mitigar / Transferir:** Resguardar copia de seguridad en gestor de contraseñas cifrado del equipo (y KMS en producción) | $1 \times 5 = 5$ | **Media** |
| **R-04** | **Inferencia por índice ciego (Datos personales):** El `correo_idx` (HMAC determinista) permite saber si dos registros comparten el mismo correo | N/A | $2 \times 2 = 4$ | **Baja** | **Aceptar:** Se acepta por escrito; el costo de eliminar el índice impediría búsquedas exactas y unicidad sin descifrar toda la tabla, y el impacto es limitado | $2 \times 2 = 4$ | **Baja** |
| **R-05** | **Exposición de puertos de administración:** Apertura temporal de `8333` (SeaweedFS) o `15672` (RabbitMQ) permite acceso directo sin pasar por Caddy/Nginx | H-01 | $2 \times 4 = 8$ | **Media** | **Mitigar:** Cerrar puerto `8333` y mover `seaweedfs` exclusivamente a red `interna`; mantener `15672` ligado solo a `127.0.0.1` | $1 \times 4 = 4$ | **Baja** |
| **R-06** | **Secuestro de sesión vía CORS / XSS:** Configuración `CORS *` y ausencia de `CSP` permiten que un sitio malicioso ejecute peticiones autenticadas | H-02, H-03 | $3 \times 3 = 9$ | **Media** | **Mitigar:** Restringir `CORS_ORIGINS=https://localhost` y configurar cabeceras `Content-Security-Policy` y `Permissions-Policy` en Caddy | $1 \times 3 = 3$ | **Baja** |
| **R-07** | **Pérdida de disponibilidad por falta de respaldos:** Falla en volúmenes `mysql_data`, `mongo_data` o `auth_data` provoca pérdida de datos operativos | H-05 | $2 \times 5 = 10$ | **Alta** | **Mitigar / Transferir:** Programar respaldos cifrados con `respaldo_cifrado.py` hacia almacenamiento S3 y usar servicios administrados en nube | $1 \times 4 = 4$ | **Baja** |
| **R-08** | **Fuga de secretos por inspección de contenedores:** Contraseña de MySQL visible en `DATABASE_URL` mediante `docker inspect` | H-04, H-06 | $2 \times 4 = 8$ | **Media** | **Mitigar:** Restringir acceso al socket de Docker (`root`/grupo docker) y migrar credenciales restantes a Docker Secrets | $1 \times 4 = 4$ | **Baja** |

---

## 2. Matriz de Riesgos $5 \times 5$ (Antes $\rightarrow$ Después)

| Probabilidad \ Impacto | 1 (Insignificante) | 2 (Menor) | 3 (Moderado) | 4 (Mayor) | 5 (Catastrófico) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **5 (Casi seguro)** | 5 | 10 | 15 | 20 | 25 |
| **4 (Probable)** | 4 | 8 | 12 | 16 | 20 |
| **3 (Posible)** | 3 | 6 | **R-02**, **R-06** (9) | **R-01** (12) | 15 |
| **2 (Improbable)** | 2 | **R-02'**, **R-04 / R-04'** (4) | 6 | **R-01'**, **R-05**, **R-08** (8) | **R-03**, **R-07** (10) |
| **1 (Casi imposible)** | 1 | 2 | **R-06'** (3) | **R-05'**, **R-07'**, **R-08'** (4) | **R-03'** (5) |

* **Escala:** 1–4 Baja | 5–9 Media | 10–16 Alta | 20–25 Crítica.
