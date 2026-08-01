import cv2
import time
import ntplib
import os
from datetime import datetime

# Define la carpeta base donde se guardarán las imágenes
CARPETA_BASE = "capturas"  # Puedes cambiar esta ruta

# Proporciona la URL de transmisión de la cámara IP
url_camara = "rtsp://admin:Camara2025@192.168.0.103:554/cam/realmonitor?channel=1&subtype=0"
captura = cv2.VideoCapture(url_camara)

# Variable para controlar que no capture múltiples veces en el mismo minuto
ultimo_minuto_captura = -1

# Obtiene la hora actual desde un servidor NTP
def obtener_hora_chile():
    try:
        cliente_ntp = ntplib.NTPClient()
        respuesta = cliente_ntp.request('pool.ntp.org')
        hora_chile = time.localtime(respuesta.tx_time)
        return hora_chile
    except:
        print('No se pudo sincronizar con el servidor de tiempo.')
        return None

def obtener_carpeta_dia():
    """Obtiene la carpeta del día actual (formato: 24-12-2025)"""
    fecha = datetime.now().strftime('%d-%m-%Y')
    carpeta = os.path.join(CARPETA_BASE, fecha)
    os.makedirs(carpeta, exist_ok=True)
    return carpeta

while True:
    ret, frame = captura.read()
    if not ret:
        break
    
    # Redimensiona SOLO para mostrar en pantalla
    frame_display = cv2.resize(frame, (1366, 768))
    cv2.imshow("Camara IP", frame_display)

    # Obtiene la hora actual en Chile
    hora_chile = obtener_hora_chile()
    if hora_chile:
        minuto_actual = hora_chile.tm_min
        
        # Verifica si estamos en minuto 0, 15, 30 o 45 y no hemos capturado en este minuto
        if minuto_actual in [0, 15, 30, 45] and minuto_actual != ultimo_minuto_captura:
            # Obtiene la carpeta del día
            carpeta_dia = obtener_carpeta_dia()
            
            # Formatea la hora para el nombre del archivo
            fecha_hora = time.strftime('%d-%m-%Y,time,%H,%M,%S', hora_chile)
            nombre_archivo = f"{fecha_hora}.jpg"
            ruta_completa = os.path.join(carpeta_dia, nombre_archivo)
            
            # Guarda el frame ORIGINAL (sin resize)
            cv2.imwrite(ruta_completa, frame)
            print(f"Imagen guardada como {ruta_completa}")
            
            # Actualiza el último minuto de captura
            ultimo_minuto_captura = minuto_actual
    
    if cv2.waitKey(1) & 0xFF == ord("q"):
        break

captura.release()
cv2.destroyAllWindows()