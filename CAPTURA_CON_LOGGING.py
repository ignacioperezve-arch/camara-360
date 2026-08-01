import cv2
from datetime import datetime
import time
import os
import subprocess

# Configuración de la cámara
RTSP_URL = "rtsp://admin:Camara2025@192.168.0.103:554/cam/realmonitor?channel=1&subtype=0"

# Carpeta base para capturas
CARPETA_BASE = "capturas"

# Hora de reinicio (formato 24 horas)
HORA_REINICIO = 15
MINUTO_REINICIO = 30

def escribir_log(mensaje, nivel="INFO", archivo_log="camara_log.txt"):
    """
    Escribe mensajes en un archivo de log con timestamp.
    """
    try:
        timestamp = datetime.now().strftime("%d-%m-%Y %H:%M:%S")
        linea_log = f"[{timestamp}] [{nivel}] {mensaje}\n"
        
        # Crea el archivo si no existe, o agrega al final si existe
        with open(archivo_log, "a", encoding="utf-8") as f:
            f.write(linea_log)
        
        # También imprime en consola
        print(linea_log.strip())
        
    except Exception as e:
        print(f"Error al escribir en el log: {e}")

def obtener_carpeta_dia():
    """Obtiene la carpeta del día actual (formato: 24-12-2025)"""
    fecha = datetime.now().strftime('%d-%m-%Y')
    carpeta = os.path.join(CARPETA_BASE, fecha)
    os.makedirs(carpeta, exist_ok=True)
    return carpeta

def capturar_y_guardar(cap):
    """Captura y guarda una imagen con timestamp en la carpeta del día"""
    try:
        ret, frame = cap.read()
        if ret:
            timestamp = datetime.now().strftime('%d-%m-%Y_time_%H-%M-%S')
            carpeta = obtener_carpeta_dia()
            nombre_archivo = os.path.join(carpeta, f"foto_{timestamp}.jpg")
            cv2.imwrite(nombre_archivo, frame)
            escribir_log(f"📸 Imagen guardada: {nombre_archivo}", "INFO")
            return True
        else:
            escribir_log("❌ Error al capturar imagen", "ERROR")
            return False
    except Exception as e:
        escribir_log(f"{e}", "ERROR")

def reiniciar_sistema():
    """Reinicia el sistema usando shutdown"""
    escribir_log(f"🔄 Reiniciando el sistema a las {HORA_REINICIO}:{MINUTO_REINICIO:02d}", "INFO")
    try:
        # Usar shutdown de Windows con 30 segundos de espera
        subprocess.run(["shutdown", "/r", "/f", "/t", "30", "/c", "Reinicio automático del sistema de cámara"], check=True)
        escribir_log("✅ Reinicio programado en 30 segundos", "INFO")
    except Exception as e:
        escribir_log(f"❌ Error al intentar reiniciar: {e}", "ERROR")

# Conectar a la cámara
cap = cv2.VideoCapture(RTSP_URL, cv2.CAP_FFMPEG)

if not cap.isOpened():
    escribir_log("❌ Error: No se pudo conectar a la cámara", "ERROR")
    exit()

escribir_log("✅ Sistema de captura iniciado (cada 15 minutos)")
print("📅 Imágenes se guardarán en carpetas por fecha")
print("Presiona Ctrl+C para detener")

try:    
    while True:
        ahora = datetime.now()
        
        # Capturar si estamos en minuto 0, 15, 30 o 45
        if ahora.minute % 5 == 0 and ahora.second == 0:
            capturar_y_guardar(cap)
        
        # Verificar cada segundo
        time.sleep(1)

except KeyboardInterrupt:
    escribir_log("\n⏹️ Programa detenido por el usuario", "WARNING")
except Exception as e:
    escribir_log(f"{e}", "ERROR")


finally:
    cap.release()
    escribir_log("✅ Recursos liberados")
