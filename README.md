# Kiosco de Bienestar Estudiantil

Prototipo local de escritorio para orientación preventiva de bienestar estudiantil. El nombre es provisional.

> **Importante:** este prototipo es educativo. No diagnostica, no sustituye atención profesional y no clasifica el IMC de menores con criterios adultos.

## Vista previa

Estas capturas muestran la aplicación de escritorio ejecutándose en modo de simulación. En GitHub se pueden abrir a tamaño completo:

| Inicio | Identificación |
|---|---|
| ![Pantalla de inicio del kiosco](docs/preview/inicio.png) | ![Pantalla de identificación](docs/preview/identificacion.png) |

| Mediciones | Cuestionario |
|---|---|
| ![Pantalla de mediciones simuladas](docs/preview/mediciones.png) | ![Cuestionario preventivo orientativo](docs/preview/cuestionario.png) |

| Resultados |
|---|
| ![Pantalla de resultados y recomendaciones](docs/preview/resultados.png) |

Las mediciones de demostración son aleatorias y ficticias; no representan resultados reales. Para recorrer el prototipo en tu computadora, sigue [Instalación y ejecución](#instalación-y-ejecución).

## Qué hace

- Flujo de escritorio: bienvenida, identificación, mediciones, cuestionario y orientación.
- Funciona sin sensores: incluye simulación para probar el recorrido.
- Calcula el IMC con validación de peso y estatura.
- Para menores de 18 años, evita categorías adultas y advierte que hace falta una referencia de crecimiento apropiada.
- Usa una escala educativa propia, no validada clínicamente, para organizar respuestas sobre hábitos.
- Presenta recomendaciones generales y guarda evaluaciones localmente en SQLite.
- Deja una capa serial preparada para futuras pruebas con un controlador físico.

## Instalación y ejecución

Requisitos: Python 3.10 o posterior. No se requiere conexión a sensores ni una cuenta o servicio externo.

### Windows (PowerShell)

Desde la carpeta del repositorio:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e ".[test]"
python -m app
```

Si PowerShell bloquea la activación del entorno, puedes omitir la activación y usar el ejecutable directamente:

```powershell
.\.venv\Scripts\python.exe -m pip install -e ".[test]"
.\.venv\Scripts\python.exe -m app
```

### Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[test]"
python -m app
```

La ventana se abre en pantalla completa. Cierra la aplicación con `Alt + F4`.

## Configuración

La primera ejecución usa simulación. Los ajustes se leen desde [`config/settings.json`](config/settings.json):

```json
{
  "mode": "simulation",
  "serial_port": "COM3",
  "serial_baud": 115200,
  "sensor_mount_height_cm": 220.0
}
```

Mantén `mode` en `simulation` mientras desarrollas sin hardware. Al seleccionar `hardware`, las lecturas seriales se hacen en segundo plano y los errores se muestran en pantalla; el programa no inventa mediciones de reemplazo.

Los datos se guardan en `data/kiosko.db`, dentro del repositorio local. La base está excluida de Git.

## Arquitectura

```mermaid
flowchart LR
    UI[Interfaz PySide6] --> Flow[Flujo de evaluación]
    Flow --> Core[Cálculos y reglas]
    Flow --> DB[(SQLite local)]
    Flow --> Hardware[Contratos de sensores]
    Hardware --> Simulation[Simulación]
    Hardware --> Serial[PySerial]
    Serial --> Controller[Arduino o ESP32]
```

| Ruta | Responsabilidad |
|---|---|
| `app/` | Inicio y experiencia de escritorio |
| `app/ui/` | Pantallas, estilos y medición asíncrona |
| `core/` | Modelos, cálculo de IMC, puntuación y recomendaciones |
| `hardware/` | Interfaces, sensores simulados y protocolo serial |
| `config/` | Parámetros de ejecución |
| `db/` | Persistencia local SQLite |
| `firmware/` | Punto de partida para el microcontrolador |
| `tests/` | Pruebas automáticas sin hardware |
| `docs/` | Guía y capturas del prototipo |

## Pruebas

Con el entorno virtual activado:

```bash
python -m pytest
```

Las pruebas no necesitan sensores. Cubren cálculos, validaciones, menores, cuestionario, persistencia, configuración y protocolo.

## Preparación de hardware

La integración física está pendiente de compra y pruebas. Componentes previstos:

- celdas de carga y amplificador HX711;
- sensor ultrasónico HC-SR04;
- Arduino o ESP32;
- pantalla táctil, lector QR, alimentación y estructura.

El protocolo de una línea JSON y el estado de cada componente están en [docs/HARDWARE.md](docs/HARDWARE.md). Para el sensor ultrasónico, el controlador enviará la distancia en centímetros; Python la convertirá a estatura usando `sensor_mount_height_cm`.

## Limitaciones conocidas

- No hay sensores físicos conectados ni precisión de hardware verificada.
- La referencia de crecimiento de la OMS para menores todavía no está integrada.
- El cuestionario y su puntuación son orientativos, no validados clínicamente.
- No se envían datos fuera del dispositivo.
- Las recomendaciones son generales y no constituyen una dieta o tratamiento.
