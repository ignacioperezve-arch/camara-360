import cv2
from datetime import datetime
import time
import os
import subprocess

# Configuración de la cámara
RTSP_URL = "rtsp://admin:Camara2025@192.168.0.103:554/cam/realmonitor?channel=1&subtype=0"
CARPETA_BASE = "capturas"

# Días del mes en que se reiniciará (7, 14, 21, 28) a las 11:57
DIAS_REINICIO = [7, 14, 21, 28]
HORA_REINICIO = 11
MINUTO_REINICIO = 57

# Contador de capturas para reconexión preventiva
CAPTURAS_ANTES_RECONEXION = 20
contador_capturas = 0

def obtener_carpeta_dia():
    """Obtiene la carpeta del día actual (formato: 24-12-2025)"""
    fecha = datetime.now().strftime('%d-%m-%Y')
    carpeta = os.path.join(CARPETA_BASE, fecha)
    os.makedirs(carpeta, exist_ok=True)
    return carpeta

def obtener_archivo_log():
    """Obtiene la ruta del archivo de log del día actual"""
    fecha = datetime.now().strftime('%d-%m-%Y')
    carpeta = obtener_carpeta_dia()
    archivo_log = os.path.join(carpeta, f"log_{fecha}.txt")
    return archivo_log

def escribir_log(mensaje, nivel="INFO"):
    """Escribe mensajes en un archivo de log con timestamp (un log por día)."""
    try:
        timestamp = datetime.now().strftime("%d-%m-%Y %H:%M:%S")
        linea_log = f"[{timestamp}] [{nivel}] {mensaje}\n"
        
        # Obtener archivo de log del día
        archivo_log = obtener_archivo_log()
        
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

def limpiar_buffer(cap, num_frames=30):
    """Limpia el buffer leyendo y descartando frames.
    Se usan 30 frames para vaciar lo acumulado en 10 minutos de inactividad."""
    for _ in range(num_frames):
        cap.grab()

def capturar_y_guardar(cap, es_reconexion=False):
    """Captura y guarda una imagen con timestamp en la carpeta del día"""
    try:
        # Limpiar buffer antes de capturar (30 frames para vaciar acumulado)
        limpiar_buffer(cap, 30)
        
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
    escribir_log(f"🔄 Reiniciando el sistema programado", "INFO")
    try:
        subprocess.run(["shutdown", "/r", "/f", "/t", "30", "/c", "Reinicio automático del sistema de cámara"], check=True)
        escribir_log("✅ Reinicio programado en 30 segundos", "INFO")
    except Exception as e:
        escribir_log(f"❌ Error al intentar reiniciar: {e}", "ERROR")

def verificar_reinicio_programado():
    """Verifica si es hora de reiniciar el sistema (días 7, 14, 21, 28 a las 12:00)"""
    ahora = datetime.now()
    
    # Verificar si es uno de los días de reinicio
    if ahora.day in DIAS_REINICIO:
        # Verificar si es la hora exacta (12:00:00)
        if ahora.hour == HORA_REINICIO and ahora.minute == MINUTO_REINICIO and ahora.second == 0:
            escribir_log(f"⏰ Día {ahora.day} del mes a las {HORA_REINICIO}:{MINUTO_REINICIO:02d} - Iniciando reinicio programado", "INFO")
            return True
    
    return False

# Conectar a la cámara
cap = conectar_camara()

if cap is None:
    escribir_log("❌ Error: No se pudo conectar a la cámara después de varios intentos", "ERROR")
    exit()

escribir_log("✅ Sistema de captura iniciado (cada 10 minutos)")
escribir_log(f"🔄 Reinicio programado los días {DIAS_REINICIO} de cada mes a las {HORA_REINICIO}:{MINUTO_REINICIO:02d}")
escribir_log(f"📁 Logs diarios se guardan en: capturas/[fecha]/log_[fecha].txt")
print("📅 Imágenes y logs se guardarán en carpetas por fecha")
print("Presiona Ctrl+C para detener")

# Bandera para captura inmediata después de reconexión
captura_inmediata = False
# Bandera para evitar múltiples reinicios en el mismo minuto
reinicio_ejecutado_hoy = False
# Bandera para garantizar UNA SOLA captura por minuto programado (evita duplicados)
captura_ejecutada_este_minuto = False

try:    
    while True:
        ahora = datetime.now()
        
        # Resetear bandera de reinicio al cambiar de día
        if ahora.hour == 0 and ahora.minute == 0 and ahora.second == 0:
            reinicio_ejecutado_hoy = False
            captura_ejecutada_este_minuto = False
            escribir_log("📅 Nuevo día - Reiniciando contadores", "INFO")
        
        # Verificar si debe reiniciarse el sistema
        if not reinicio_ejecutado_hoy and verificar_reinicio_programado():
            cap.release()
            reiniciar_sistema()
            reinicio_ejecutado_hoy = True
            time.sleep(60)  # Esperar para que se reinicie
            break
        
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
        
        # Capturar en horarios programados (cada 10 minutos)
        # El flag evita múltiples capturas si el loop regresa dentro del mismo segundo
        if ahora.minute % 10 == 0 and ahora.second == 0 and not captura_ejecutada_este_minuto:
            captura_ejecutada_este_minuto = True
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
        
        # Resetear el flag cuando ya pasó el segundo 0
        if ahora.second != 0:
            captura_ejecutada_este_minuto = False
        
        # Verificar cada segundo
        time.sleep(1)

except KeyboardInterrupt:
    escribir_log("\n⛔ Programa detenido por el usuario", "WARNING")
except Exception as e:
    escribir_log(f"❌ Error crítico: {e}", "ERROR")
finally:
    if cap is not None:
        cap.release()
    escribir_log("✅ Recursos liberados")