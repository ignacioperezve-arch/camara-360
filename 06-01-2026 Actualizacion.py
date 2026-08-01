import cv2
import os
import datetime
import time

# Nueva URL de la cámara
RTSP_URL = "rtsp://admin:Camara2025@192.168.0.103:554/cam/realmonitor?channel=1&subtype=0"

# Carpeta base para guardar imágenes
CARPETA_BASE = "capturas"

# Obtiene la carpeta del día actual
def obtener_carpeta_dia():
    """Obtiene la carpeta del día actual (formato: 24-12-2025)"""
    fecha = datetime.datetime.now().strftime('%d-%m-%Y')
    carpeta = os.path.join(CARPETA_BASE, fecha)
    os.makedirs(carpeta, exist_ok=True)
    return carpeta

# Captura y guarda imagen
def capturar_y_guardar(frame):
    """Captura y guarda una imagen con timestamp en la carpeta del día"""
    timestamp = datetime.datetime.now().strftime('%d-%m-%Y_time_%H-%M-%S')
    carpeta = obtener_carpeta_dia()
    nombre_archivo = os.path.join(carpeta, f"foto_{timestamp}.jpg")
    cv2.imwrite(nombre_archivo, frame)
    alto, ancho = frame.shape[:2]
    print(f"📸 Imagen guardada: {nombre_archivo}")
    print(f"   Resolución: {ancho}x{alto}")
    return True

# Programa principal
captura = cv2.VideoCapture(RTSP_URL)

# ✅ NO configurar resolución - Dejar que la cámara use su resolución nativa

if not captura.isOpened():
    print("❌ No se pudo conectar a la cámara")
    exit()

# Leer primer frame para detectar resolución nativa
ret, frame_test = captura.read()
if ret:
    alto_nativo, ancho_nativo = frame_test.shape[:2]
    print("="*60)
    print(f"📹 Resolución nativa de la cámara: {ancho_nativo}x{alto_nativo}")
    print("✅ Cámara conectada")
    print("📸 Captura automática cada 15 minutos (00, 15, 30, 45)")
    print("Presiona Ctrl+C para salir")
    print("="*60)
else:
    print("❌ No se pudo leer frame de prueba")
    captura.release()
    exit()

# Variable para evitar capturas duplicadas
ultima_captura_minuto = -1

try:
    while True:
        ret, frame = captura.read()
        
        if not ret:
            print("❌ Error al leer frame")
            break
        
        # ✅ Guardar frame tal cual viene de la cámara (resolución nativa)
        
        # Obtener hora actual del sistema
        ahora = datetime.datetime.now()
        
        # Verificar si es momento de captura (minutos 00, 15, 30, 45)
        if ahora.minute % 15 == 0 and ahora.second == 0:
            if ahora.minute != ultima_captura_minuto:
                capturar_y_guardar(frame)
                ultima_captura_minuto = ahora.minute
        
        # Resetear control si cambió el minuto
        if ahora.minute % 15 != 0:
            ultima_captura_minuto = -1
        
        # Pequeña pausa para no saturar el CPU
        time.sleep(0.5)

except KeyboardInterrupt:
    print("\n⚠️ Programa interrumpido por el usuario")

finally:
    captura.release()
    print("🎬 Programa finalizado")