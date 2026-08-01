import cv2
import datetime
import time
import os

# Configuración de la cámara
url_camara = "rtsp://admin:Camara2025@192.168.1.108:554/cam/realmonitor?channel=1&subtype=0"
captura = cv2.VideoCapture(url_camara, cv2.CAP_FFMPEG)  # Usar FFMPEG en lugar de DSHOW

# Configuración de resolución
captura.set(cv2.CAP_PROP_FRAME_WIDTH, 3840)
captura.set(cv2.CAP_PROP_FRAME_HEIGHT, 2160)

# Directorio para guardar imágenes
output_dir = "capturas"
os.makedirs(output_dir, exist_ok=True)

def capturar_imagen():
    ret, frame = captura.read()
    if not ret:
        print("Error al capturar frame")
        return None
    
    frame = cv2.resize(frame, (1366, 768))
    ahora = datetime.datetime.now()
    
    if ahora.minute % 15 == 0 and ahora.second == 0:
        nombre_archivo = os.path.join(output_dir, ahora.strftime('%d-%m-%Y_time_%H-%M-%S.jpg'))
        cv2.imwrite(nombre_archivo, frame)
        print(f"Imagen guardada como {nombre_archivo}")
        time.sleep(58)  # Espera para evitar múltiples capturas
    return ret

try:
    last_capture_time = None
    while True:
        if capturar_imagen():
            current_time = time.time()
            if last_capture_time is None or (current_time - last_capture_time) > 60:
                last_capture_time = current_time
        
        time.sleep(0.5)

except KeyboardInterrupt:
    print("\nPrograma terminado por el usuario")

finally:
    captura.release()
    print("Recursos liberados")