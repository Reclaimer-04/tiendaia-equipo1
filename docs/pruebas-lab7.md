# Registro de Pruebas y Mediciones – Laboratorio 7

## Resumen de las 9 Pruebas (Parte E, Paso 5)

| # | Prueba | Procedimiento | Evidencia / Resultado |
| :--- | :--- | :--- | :--- |
| 1 | Rendimiento | python scripts/bench_cifrado.py (1, 10 y 100 MB) | AES-GCM: 1,529 MB/s cifrado y 1,215 MB/s descifrado (100 MB); Fernet: 382 MB/s (+33% tamano); SHA-256: 1,480 MB/s. |
| 2 | Sobrecarga en la API | medir_clientes.py (100 POST /api/clientes) lab6 vs lab7 | Sobrecarga minima en memoria por AES-GCM + HMAC-SHA256 frente a latencia de red/MySQL. |
| 3 | Datos en reposo | SELECT * FROM clientes en MySQL | correo_cif en Base64 ilegible (5o/7C9EBFfGWPHBRhEE1ckTNeX4upOzK/1NhEELt26843ob4mOEE6Mzvlg==) y correo_idx SHA-256 (64 hex). |
| 4 | Integridad | UPDATE correo_cif alterando 1 caracter y GET /api/clientes/<id> | HTTP 500 (Integridad comprometida en el cliente 3); tras DELETE, HTTP 204. |
| 5 | Indice ciego | Busqueda con mayusculas/espacios y POST duplicado | Busqueda normalizada: HTTP 200 (ana@ejemplo.com); duplicado: HTTP 409. |
| 6 | Llave incorrecta | Cambio temporal de secretos/clave_datos.txt y recreacion | Lectura falla con HTTP 500; al restaurar la llave original vuelve a responder HTTP 200. |
| 7 | TLS | Verificacion HTTPS en Caddy (-tls1_2 y -tls1_1) | TLSv1.2 aceptado (ECDHE-ECDSA-AES128-GCM-SHA256); TLSv1.1 rechazado (tlsv1 alert protocol version). |
| 8 | Respaldo cifrado | scripts/respaldo_cifrado.py (sobre AES-256-GCM + CLAVE_MAESTRA) | Objeto .json.enc ilegible en SeaweedFS; restauracion con SHA-256 integro y rechazo InvalidTag con llave falsa. |
| 9 | Secretos | Escaneo Trivy sobre clon limpio del repositorio | 0 secretos reales filtrados (documentado en docs/inventario-secretos.md). |

## Tabla de Rendimiento (Prueba 1)

| Tamano | AES-GCM cifrado | AES-GCM descifrado | Fernet | Tamano Fernet | SHA-256 |
| :---: | :---: | :---: | :---: | :---: | :---: |
| 1 MB | 338 MB/s | 591 MB/s | 225 MB/s | +33 % | 1,018 MB/s |
| 10 MB | 1,126 MB/s | 1,225 MB/s | 406 MB/s | +33 % | 1,713 MB/s |
| 100 MB | 1,529 MB/s | 1,215 MB/s | 382 MB/s | +33 % | 1,480 MB/s |

![Grafica de rendimiento](grafica-rendimiento-lab7.png)
