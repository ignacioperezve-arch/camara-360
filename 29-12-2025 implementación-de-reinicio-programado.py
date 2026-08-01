import cv2
import datetime
import time
import os
import subprocess
import sys

# Configuración de la cámara
RTSP_URL = "rtsp://admin:Camara2025@192.168.0.103:554/cam/realmonitor?channel=1&subtype=0"

# Carpeta base para capturas
CARPETA_BASE = "capturas"

def obtener_carpeta_dia():
    """Obtiene la carpeta del día actual (formato: 24-12-2025)"""
    fecha = datetime.datetime.now().strftime('%d-%m-%Y')
    carpeta = os.path.join(CARPETA_BASE, fecha)
    os.makedirs(carpeta, exist_ok=True)
    return carpeta

def capturar_y_guardar(cap):
    """Captura y guarda una imagen con timestamp en la carpeta del día"""
    ret, frame = cap.read()
    if ret:
        timestamp = datetime.datetime.now().strftime('%d-%m-%Y_time_%H-%M-%S')
        carpeta = obtener_carpeta_dia()
        nombre_archivo = os.path.join(carpeta, f"foto_{timestamp}.jpg")
        cv2.imwrite(nombre_archivo, frame)
        print(f"📸 Imagen guardada: {nombre_archivo}")
        return True
    else:
        print("❌ Error al capturar imagen")
        return False

def reiniciar_windows():
    """Reinicia el computador de Windows"""
    print("🔄 Iniciando reinicio del sistema en 10 segundos...")
    time.sleep(10)
    subprocess.run(["shutdown", "/r", "/t", "0"])

# Conectar a la cámara
cap = cv2.VideoCapture(RTSP_URL, cv2.CAP_FFMPEG)

if not cap.isOpened():
    print("❌ Error: No se pudo conectar a la cámara")
    exit()

print("✅ Sistema de captura iniciado (cada 15 minutos)")
print("📅 Imágenes se guardarán en carpetas por fecha")
print("🔄 Reinicio programado diariamente a las 14:15")
print("Presiona Ctrl+C para detener")

try:
    while True:
        ahora = datetime.datetime.now()
        
        # Capturar si estamos en minuto 0, 15, 30 o 45
        if ahora.minute % 15 == 0 and ahora.second < 2:
            capturar_y_guardar(cap)
            
            # Si es las 20:00, reiniciar el computador
            if ahora.hour == 14 and ahora.minute == 15:
                cap.release()
                print("\n⏰ Son las 14:15 - Reiniciando el sistema...")
                reiniciar_windows()
                sys.exit(0)  # Terminar el programa antes del reinicio
            
            # Esperar 2 minutos para evitar capturas múltiples
            time.sleep(120)
        
        # Verificar cada segundo
        time.sleep(1)

except KeyboardInterrupt:
    print("\n⏹️ Programa detenido por el usuario")

finally:
    cap.release()
    print("✅ Recursos liberados")