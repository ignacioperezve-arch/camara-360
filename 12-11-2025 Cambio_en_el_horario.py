import cv2
import datetime
import time
import os

# Configuración de la cámara
RTSP_URL = "rtsp://admin:Camara2025@192.168.0.103:554/cam/realmonitor?channel=1&subtype=0"

# Crear carpeta para guardar imágenes
os.makedirs("capturas", exist_ok=True)

def capturar_y_guardar(cap):
    """Captura y guarda una imagen con timestamp"""
    ret, frame = cap.read()
    if ret:
        timestamp = datetime.datetime.now().strftime('%d-%m-%Y_time_%H-%M-%S')
        nombre_archivo = f"capturas/foto_{timestamp}.jpg"
        cv2.imwrite(nombre_archivo, frame)
        print(f"📸 Imagen guardada: {nombre_archivo}")
        return True
    else:
        print("❌ Error al capturar imagen")
        return False

# Conectar a la cámara
cap = cv2.VideoCapture(RTSP_URL, cv2.CAP_FFMPEG)

if not cap.isOpened():
    print("❌ Error: No se pudo conectar a la cámara")
    exit()

print("✅ Sistema de captura iniciado (cada 15 minutos)")
print("Presiona Ctrl+C para detener")

try:
    while True:
        ahora = datetime.datetime.now()
        
        # Capturar si estamos en minuto 0, 15, 30 o 45
        if ahora.minute % 15 == 0 and ahora.second < 2:
            capturar_y_guardar(cap)
            # Esperar 2 minutos para evitar capturas múltiples
            time.sleep(120)
        
        # Verificar cada segundo
        time.sleep(1)

except KeyboardInterrupt:
    print("\n⏹️ Programa detenido por el usuario")

finally:
    cap.release()
    print("✅ Recursos liberados")