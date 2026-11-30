import os
import time
import requests

BASE_URL = os.getenv("GATEWAY_URL", "http://localhost:8081")
TOKEN_VENDEDOR = os.getenv("TOKEN_VENDEDOR", "")
TOKEN_ADMIN = os.getenv("TOKEN_ADMIN", "")

PAYLOAD_VENTA = {
    "cliente_id": 1,
    "producto_id": 1,
    "cantidad": 1
}

def registrar_venta(token: str) -> requests.Response:
    headers = {"Authorization": f"Bearer {token}"}
    return requests.post(f"{BASE_URL}/api/ventas", json=PAYLOAD_VENTA, headers=headers, timeout=5)

def revocar_servicio(token: str, servicio: str) -> requests.Response:
    headers = {"Authorization": f"Bearer {token}"}
    return requests.delete(f"{BASE_URL}/api/auth/servicios/{servicio}", headers=headers, timeout=5)

def main():
    if not TOKEN_VENDEDOR or not TOKEN_ADMIN:
        print("Error: Exporta TOKEN_VENDEDOR y TOKEN_ADMIN antes de ejecutar.")
        return

    print("1. Verificando venta inicial (esperando 201)...")
    resp = registrar_venta(TOKEN_VENDEDOR)
    if resp.status_code != 201:
        print(f"Fallo inicial inesperado: código {resp.status_code} - {resp.text}")
        return
    print("   Venta inicial exitosa (201). Esperando 5s...")
    time.sleep(5)

    print("2. Revocando la clave de 'ventas' con token de admin...")
    inicio = time.time()
    resp_rev = revocar_servicio(TOKEN_ADMIN, "ventas")
    if resp_rev.status_code != 204:
        print(f"Error al revocar: código {resp_rev.status_code} - {resp_rev.text}")
        return
    print("   Clave revocada (204) en t = 0.00s. Iniciando sondeo cada 5s...")

    while True:
        time.sleep(5)
        transcurrido = time.time() - inicio
        resp_venta = registrar_venta(TOKEN_VENDEDOR)
        print(f"   [+{transcurrido:5.2f}s] POST /api/ventas -> HTTP {resp_venta.status_code}")

        if resp_venta.status_code != 201:
            print(f"\n>>> Primer fallo detectado a los {transcurrido:.2f} segundos (código {resp_venta.status_code}).")
            break

        if transcurrido > 70:
            print("\n>>> Advertencia: Superó los 60s sin fallar. Revisa la API_KEY de ventas.")
            break

if __name__ == "__main__":
    main()