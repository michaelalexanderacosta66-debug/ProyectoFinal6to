# Preparación de hardware

Este documento describe la integración prevista. Ningún componente físico se afirma probado hasta que existan registros reales de instalación y prueba.

## Estado general

| Componente | Estado | Integración preparada |
|---|---|---|
| Celdas de carga | No adquiridas/probadas | Contrato de peso y protocolo serial |
| HX711 | No adquirido/probado | Pendiente firmware y calibración |
| HC-SR04 | No adquirido/probado | Contrato serial y conversión a estatura |
| Arduino/ESP32 | No adquirido/probado | Firmware inicial y protocolo JSON |
| Pantalla táctil | No definida | Interfaz PySide6 adaptable |
| Lector QR | No adquirido | Contrato `IdentifierReader` y entrada simulada |
| Fuente de alimentación | Por definir | Pendiente especificación eléctrica |
| Estructura física | Por construir | Pendiente altura de montaje y montaje seguro |

## Componentes previstos

### Celdas de carga y HX711

Las celdas requieren montaje mecánico estable, HX711 compatible y alimentación según sus especificaciones. El software recibirá una lectura de peso ya procesada desde el controlador.

Configuración pendiente:

- factor de calibración;
- tara;
- voltaje y resistencia según el módulo;
- protección mecánica y eléctrica;
- validación física de lecturas.

### HC-SR04

El sensor mide la distancia entre su montaje y la cabeza. La estatura se calcula restando esa distancia de la altura fija de montaje.

Configuración:

- `sensor_mount_height_cm` en `config/settings.json`;
- tiempo de espera y reintentos;
- rango plausible de estatura;
- método alternativo si las pruebas muestran precisión insuficiente.

No se garantiza precisión sin pruebas. El montaje superior debe evitar movimientos, rebotes y medidas obstruidas.

### Arduino o ESP32

El controlador central centralizará respuestas de sensores y comunicará con Python por USB serie.

| Solicitud de Python | Respuesta del controlador |
|---|---|
| `{"type":"MEASURE_WEIGHT"}` | `{"type":"WEIGHT_RESULT","value":72.4}` |
| `{"type":"MEASURE_DISTANCE"}` | `{"type":"DISTANCE_RESULT","value":47.5}` |
| Comando desconocido o falla | `{"type":"ERROR","error":"descripcion"}` |

- Velocidad inicial: 115200 baudios.
- Línea terminada por `\n`.
- Timeout actual: 2 segundos.
- JSON sin datos sensibles.
- El peso se responde en kg y la distancia ultrasónica en cm.
- Python calcula la estatura como `sensor_mount_height_cm - distancia`.
- Las solicitudes seriales se realizan en segundo plano para mantener la interfaz disponible.

### Lector QR

Puede implementarse con un lector USB que envíe texto como teclado o mediante una API específica. El contrato mantiene esta decisión fuera de la lógica central.

## Calibración

La calibración debe mantenerse en configuración o almacenamiento externo, no dentro de los cálculos principales:

1. medir una masa conocida;
2. registrar tara;
3. calcular el factor;
4. repetir varias veces;
5. almacenar el factor;
6. verificar rangos plausibles.

## Configuración sin hardware

Mantén `"mode": "simulation"` en `config/settings.json`. No se abrirá un puerto físico y las lecturas se marcarán como simuladas.

Para hardware:

```json
{
  "mode": "hardware",
  "serial_port": "COM3",
  "serial_baud": 115200,
  "sensor_mount_height_cm": 220.0
}
```

En Linux el puerto puede ser, por ejemplo, `/dev/ttyUSB0` o `/dev/ttyACM0`. No te conectes a un dispositivo real hasta verificar el puerto y las especificaciones eléctricas. En modo hardware los fallos de conexión se muestran; no se sustituyen silenciosamente por valores simulados.
