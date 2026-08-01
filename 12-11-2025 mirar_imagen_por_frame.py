import cv2

# Configuración de la cámara
RTSP_URL = "rtsp://admin:Camara2025@192.168.0.103:554/cam/realmonitor?channel=1&subtype=0"

# Intentar conectar con diferentes configuraciones
cap = cv2.VideoCapture(RTSP_URL, cv2.CAP_FFMPEG)

# Configuración alternativa si la anterior no funciona
cap.set(cv2.CAP_PROP_BUFFERSIZE, 3)

if not cap.isOpened():
    print("❌ Error: No se pudo conectar a la cámara")
    print("Verifica la URL RTSP y las credenciales")
    exit()

print("✅ Conexión establecida. Mostrando stream en vivo...")
print("Presiona 'q' para salir")

try:
    while True:
        ret, frame = cap.read()
        
        if not ret:
            print("⚠️ Error al leer frame. Reintentando...")
            continue
        
        # Redimensionar para visualización (opcional)
        frame_resized = cv2.resize(frame, (1280, 720))
        
        cv2.imshow('Cámara en Vivo', frame_resized)
        
        # Salir con 'q'
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

except KeyboardInterrupt:
    print("\n⏹️ Programa detenido por el usuario")

finally:
    cap.release()
    cv2.destroyAllWindows()
    print("✅ Recursos liberados")