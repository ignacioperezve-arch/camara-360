import cv2
import time

# Configuración avanzada para cámaras problemáticas
RTSP_URL = "rtsp://admin:Camara2025@ip:554/stream"  # Reemplaza con tus datos
TRANSPORT = "tcp"  # Fuerza TCP para mayor estabilidad
PARAMS = {
    'rtsp_transport': TRANSPORT,
    'buffer_size': '6553600',  # Buffer ampliado
    'stimeout': '5000000',     # Timeout de 5 seg
    'max_delay': '500000'      # Máximo retraso permitido
}

# Construye la cadena de parámetros FFmpeg
ffmpeg_params = " ".join([f"-{k} {v}" for k,v in PARAMS.items()])
url_with_params = f"{RTSP_URL}?{ffmpeg_params}"

cap = cv2.VideoCapture(url_with_params, cv2.CAP_FFMPEG)

if not cap.isOpened():
    print("¡Error! No se pudo conectar a la cámara")
    exit()

# Ajustes adicionales para mejorar la estabilidad
cap.set(cv2.CAP_PROP_FPS, 30)
cap.set(cv2.CAP_PROP_POS_MSEC, 3000)  # Offset inicial de 3 seg

print("Conexión establecida. Mostrando stream...")

try:
    while True:
        ret, frame = cap.read()
        if not ret:
            print("Error de frame. Reintentando...")
            time.sleep(1)
            continue
            
        cv2.imshow('Stream RTSP', cv2.resize(frame, (1280, 720)))
        
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

finally:
    cap.release()
    cv2.destroyAllWindows()