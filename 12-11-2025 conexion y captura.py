import cv2
import datetime
import os

# Configuración de la cámara
RTSP_URL = "rtsp://admin:Camara2025@192.168.0.103:554/cam/realmonitor?channel=1&subtype=0"

# Crear carpeta para guardar la foto
os.makedirs("capturas", exist_ok=True)

# Conectar a la cámara
cap = cv2.VideoCapture(RTSP_URL, cv2.CAP_FFMPEG)

if not cap.isOpened():
    print("❌ Error: No se pudo conectar a la cámara")
    exit()

print("📸 Capturando imagen...")

# Leer frame
ret, frame = cap.read()

if ret:
    # Generar nombre de archivo con fecha y hora
    timestamp = datetime.datetime.now().strftime('%d-%m-%Y_time_%H-%M-%S')
    nombre_archivo = f"capturas/foto_{timestamp}.jpg"
    
    # Guardar imagen
    cv2.imwrite(nombre_archivo, frame)
    print(f"✅ Imagen guardada: {nombre_archivo}")
else:
    print("❌ Error al capturar la imagen")

# Liberar recursos
cap.release()
print("✅ Recursos liberados")