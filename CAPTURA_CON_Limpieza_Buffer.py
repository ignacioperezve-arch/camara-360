import cv2
from datetime import datetime
import time
import os
import subprocess

# Configuración de la cámara
RTSP_URL = "rtsp://admin:Camara2025@192.168.0.103:554/cam/realmonitor?channel=1&subtype=0"
CARPETA_BASE = "capturas"
HORA_REINICIO = 15
MINUTO_REINICIO = 30

# Contador de capturas para reconexión preventiva
CAPTURAS_ANTES_RECONEXION = 20
contador_capturas = 0

def escribir_log(mensaje, nivel="INFO", archivo_log="camara_log.txt"):
    """Escribe mensajes en un archivo de log con timestamp."""
    try:
        timestamp = datetime.now().strftime("%d-%m-%Y %H:%M:%S")
        linea_log = f"[{timestamp}] [{nivel}] {mensaje}\n"
        with open(archivo_log, "a", encoding="utf-8") as f:
            f.write(linea_log)
        print(linea_log.strip())
    except Exception as e:
        print(f"Error al escribir en el log: {e}")

def conectar_camara(max_intentos=3):
    """Conecta a la cámara con reintentos"""
    for intento in range(max_intentos):
        try:
            escribir_log(f"🔌 Intentando conectar a la cámara (intento {intento + 1}/{max_intentos})", "INFO")
            cap = cv2.VideoCapture(RTSP_URL, cv2.CAP_FFMPEG)
            
            # Configurar timeouts
            cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
            cap.set(cv2.CAP_PROP_OPEN_TIMEOUT_MSEC, 10000)
            cap.set(cv2.CAP_PROP_READ_TIMEOUT_MSEC, 10000)
            
            if cap.isOpened():
                # Leer un frame de prueba
                ret, _ = cap.read()
                if ret:
                    escribir_log("✅ Conexión exitosa a la cámara", "INFO")
                    return cap
                else:
                    cap.release()
                    escribir_log("⚠️ Conexión abierta pero no se puede leer frame", "WARNING")
            else:
                escribir_log("❌ No se pudo abrir la conexión", "ERROR")
                
        except Exception as e:
            escribir_log(f"❌ Error al conectar: {e}", "ERROR")
        
        if intento < max_intentos - 1:
            time.sleep(5)
    
    return None

def limpiar_buffer(cap, num_frames=5):
    """Limpia el buffer leyendo y descartando frames"""
    for _ in range(num_frames):
        cap.grab()

def obtener_carpeta_dia():
    """Obtiene la carpeta del día actual (formato: 24-12-2025)"""
    fecha = datetime.now().strftime('%d-%m-%Y')
    carpeta = os.path.join(CARPETA_BASE, fecha)
    os.makedirs(carpeta, exist_ok=True)
    return carpeta

def capturar_y_guardar(cap, es_reconexion=False):
    """Captura y guarda una imagen con timestamp en la carpeta del día"""
    try:
        # Limpiar buffer antes de capturar
        limpiar_buffer(cap, 3)
        
        ret, frame = cap.read()
        if ret and frame is not None:
            timestamp = datetime.now().strftime('%d-%m-%Y_time_%H-%M-%S')
            carpeta = obtener_carpeta_dia()
            
            # Agregar sufijo si es captura post-reconexión
            sufijo = "_RECONEXION" if es_reconexion else ""
            nombre_archivo = os.path.join(carpeta, f"foto_{timestamp}{sufijo}.jpg")
            
            cv2.imwrite(nombre_archivo, frame)
            tipo_captura = "📸🔄 Imagen de reconexión guardada" if es_reconexion else "📸 Imagen guardada"
            escribir_log(f"{tipo_captura}: {nombre_archivo}", "INFO")
            return True
        else:
            escribir_log("❌ Error al capturar imagen (ret=False o frame=None)", "ERROR")
            return False
    except Exception as e:
        escribir_log(f"❌ Excepción al capturar: {e}", "ERROR")
        return False

def reiniciar_sistema():
    """Reinicia el sistema usando shutdown"""
    escribir_log(f"🔄 Reiniciando el sistema a las {HORA_REINICIO}:{MINUTO_REINICIO:02d}", "INFO")
    try:
        subprocess.run(["shutdown", "/r", "/f", "/t", "30", "/c", "Reinicio automático del sistema de cámara"], check=True)
        escribir_log("✅ Reinicio programado en 30 segundos", "INFO")
    except Exception as e:
        escribir_log(f"❌ Error al intentar reiniciar: {e}", "ERROR")

# Conectar a la cámara
cap = conectar_camara()

if cap is None:
    escribir_log("❌ Error: No se pudo conectar a la cámara después de varios intentos", "ERROR")
    exit()

escribir_log("✅ Sistema de captura iniciado (cada 5 minutos)")
print("📅 Imágenes se guardarán en carpetas por fecha")
print("Presiona Ctrl+C para detener")

# Bandera para captura inmediata después de reconexión
captura_inmediata = False

try:    
    while True:
        ahora = datetime.now()
        
        # Verificar si la conexión está activa
        if not cap.isOpened():
            escribir_log("⚠️ Conexión perdida, reconectando...", "WARNING")
            cap.release()
            cap = conectar_camara()
            if cap is None:
                escribir_log("❌ No se pudo reconectar, esperando 60 segundos...", "ERROR")
                time.sleep(60)
                continue
            contador_capturas = 0
            captura_inmediata = True  # Marcar para captura inmediata
        
        # Captura inmediata después de reconexión
        if captura_inmediata:
            escribir_log("📸 Capturando imagen inmediatamente después de reconexión", "INFO")
            time.sleep(2)  # Pequeña pausa para estabilizar conexión
            exito = capturar_y_guardar(cap, es_reconexion=True)
            captura_inmediata = False
            
            if exito:
                contador_capturas += 1
            else:
                # Si falla, marcar para reintentar
                escribir_log("⚠️ Fallo en captura post-reconexión, intentando reconectar nuevamente...", "WARNING")
                cap.release()
                time.sleep(2)
                cap = conectar_camara()
                contador_capturas = 0
                captura_inmediata = True  # Reintentar captura inmediata
                continue
        
        # Capturar en horarios programados (cada 15 minutos)
        if ahora.minute % 15 == 0 and ahora.second == 0:
            exito = capturar_y_guardar(cap, es_reconexion=False)
            
            if exito:
                contador_capturas += 1
                
                # Reconexión preventiva
                if contador_capturas >= CAPTURAS_ANTES_RECONEXION:
                    escribir_log(f"🔄 Reconexión preventiva después de {contador_capturas} capturas", "INFO")
                    cap.release()
                    time.sleep(2)
                    cap = conectar_camara()
                    contador_capturas = 0
                    captura_inmediata = True  # Capturar después de reconexión preventiva
            else:
                # Si falla la captura, intentar reconectar
                escribir_log("⚠️ Fallo en captura programada, reconectando...", "WARNING")
                cap.release()
                time.sleep(2)
                cap = conectar_camara()
                contador_capturas = 0
                captura_inmediata = True  # Capturar después de reconectar
        
        # Verificar cada segundo
        time.sleep(1)

except KeyboardInterrupt:
    escribir_log("\nℹ️ Programa detenido por el usuario", "WARNING")
except Exception as e:
    escribir_log(f"❌ Error crítico: {e}", "ERROR")
finally:
    if cap is not None:
        cap.release()
    escribir_log("✅ Recursos liberados")