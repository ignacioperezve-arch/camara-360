import requests
from requests.auth import HTTPDigestAuth
import datetime

CAMARA_IP = "192.168.0.103"
USUARIO = "admin"
CONTRASENA = "Camara2025"

def obtener_hora_desde_camara_http():
    """Intenta obtener la hora de la cámara vía HTTP"""
    try:
        # Endpoint común para cámaras Dahua/Hikvision
        url = f"http://{CAMARA_IP}/cgi-bin/configManager.cgi?action=getConfig&name=General"
        
        response = requests.get(
            url,
            auth=HTTPDigestAuth(USUARIO, CONTRASENA),
            timeout=5
        )
        
        if response.status_code == 200:
            print("✅ Respuesta de la cámara:")
            print(response.text)
            # Parsear la respuesta según el formato de tu cámara
        else:
            print(f"❌ Error HTTP: {response.status_code}")
            
    except Exception as e:
        print(f"❌ Error: {e}")

# Probar
obtener_hora_desde_camara_http()