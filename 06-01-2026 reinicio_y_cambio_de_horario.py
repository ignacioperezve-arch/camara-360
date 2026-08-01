import cv2
import datetime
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

def reiniciar_sistema():
    """Reinicia el sistema usando shutdown"""
    print(f"🔄 Reiniciando el sistema a las {HORA_REINICIO}:{MINUTO_REINICIO:02d}")
    try:
        # Usar shutdown de Windows con 30 segundos de espera
        subprocess.run(["shutdown", "/r", "/f", "/t", "30", "/c", "Reinicio automático del sistema de cámara"], check=True)
        print("✅ Reinicio programado en 30 segundos")
    except Exception as e:
        print(f"❌ Error al intentar reiniciar: {e}")

# Conectar a la cámara
cap = cv2.VideoCapture(RTSP_URL, cv2.CAP_FFMPEG)

if not cap.isOpened():
    print("❌ Error: No se pudo conectar a la cámara")
    exit()

print("✅ Sistema de captura iniciado (cada 15 minutos)")
print("📅 Imágenes se guardarán en carpetas por fecha")
#print(f"🔄 Reinicio programado diariamente a las {HORA_REINICIO}:{MINUTO_REINICIO:02d}")
print("Presiona Ctrl+C para detener")

try:
    #ultima_captura = None
    
    while True:
        ahora = datetime.datetime.now()
        
        # Capturar si estamos en minuto 0, 15, 30 o 45
        if ahora.minute % 15 == 0 and ahora.second == 0:
            # Evitar capturas duplicadas
            #if ultima_captura != ahora.minute:
            capturar_y_guardar(cap)
                #ultima_captura = ahora.minute
        
        # Verificar si es hora de reiniciar
        #if ahora.hour == HORA_REINICIO and ahora.minute == MINUTO_REINICIO:
            #cap.release()
            #reiniciar_sistema()
            #time.sleep(60)  # Esperar para que se reinicie
            #break
        
        # Verificar cada segundo
        time.sleep(1)

except KeyboardInterrupt:
    print("\n⏹️ Programa detenido por el usuario")

finally:
    cap.release()
    print("✅ Recursos liberados")
