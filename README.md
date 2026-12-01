# Kiosco de Bienestar Estudiantil

Base provisional para un kiosco local de orientación preventiva de salud estudiantil. El nombre definitivo aún no fue elegido.

> El sistema ofrece orientación educativa y no sustituye una evaluación clínica, especialmente para menores de edad.

## Contenido

- [Objetivo](#objetivo)
- [Estado actual](#estado-actual)
- [Arquitectura](#arquitectura)
- [Instalación](#instalación)
- [Uso](#uso)
- [Pruebas](#pruebas)
- [Hardware](#hardware)
- [Limitaciones](#limitaciones)

## Objetivo

Preparar una aplicación Python de escritorio que pueda:

1. identificar al usuario;
2. registrar una fecha de nacimiento y sexo;
3. simular o leer peso y estatura;
4. calcular el IMC;
5. aplicar una escala orientativa propia;
6. generar recomendaciones generales;
7. guardar evaluaciones localmente;
8. continuar el flujo sin depender de hardware.

## Estado actual

Completado:

- interfaz PySide6 con flujo de kiosco;
- simulación de peso, estatura e identificador;
- cálculo y validación básica de IMC;
- clasificación adulta convencional;
- aviso explícito para menores sin curvas OMS integradas;
- cuestionario y escala educativa orientativa;
- recomendaciones generales;
- SQLite local;
- contrato serial y firmware inicial;
- pruebas críticas.

Pendiente:

- curvas de crecimiento OMS validadas;
- integración real de sensores;
- calibración del HX711;
- medición y montaje real;
- lector QR físico;
- gestión avanzada de datos personales.

## Arquitectura

```mermaid
flowchart LR
    UI[PySide6 UI] --> App[Lógica de aplicación]
    App --> Health[IMC y validaciones]
    App --> Risk[Cuestionario]
    App --> Rules[Recomendaciones]
    App --> DB[SQLite]
    App --> Sensors[Contratos de sensores]
    Sensors --> Sim[Simulación]
    Sensors --> Serial[PySerial]
    Serial --> Controller[Arduino o ESP32]
```

```mermaid
flowchart TD
    A[Inicio] --> B[Identificación]
    B --> C[Mediciones]
    C --> D[Cuestionario]
    D --> E[Resultados]
    E --> F[Guardar localmente]
    F --> G[Nueva evaluación]
```

Responsabilidades principales:

| Carpeta | Responsabilidad |
|---|---|
| `app/` | interfaz PySide6 y flujo visual |
| `core/` | modelos, cálculos, cuestionario y recomendaciones |
| `db/` | SQLite local |
| `hardware/` | contratos, simulación y comunicación serial |
| `config/` | modo y parámetros externos |
| `firmware/` | esqueleto inicial para Arduino/ESP32 |
| `tests/` | pruebas sin dispositivos |
| `docs/` | preparación de hardware |

## Instalación

Requisitos:

- Python 3.10 o superior;
- entorno virtual;
- Linux o Windows.

### Windows

```powershell
python -m venv .venv
cpython -m pip install --upgrade pip
python -m pip install -e ".[test]"
```

### Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e ".[test]"
```

## Uso

Modo simulación predeterminado:

```json
{
  "mode": "simulation",
  "serial_port": "COM3",
  "serial_baud": 115200,
  "sensor_mount_height_cm": 220.0
}
```

Iniciar:

```bash
python -m app
```

O, si el paquete fue instalado:

```bash
kiosco-bienestar
```

El flujo completo puede ejecutarse sin hardware.

## Pruebas

```bash
pytest
```

Las pruebas cubren validaciones, categorías adultas, escala orientativa, SQLite, simuladores y formato serial.

## Hardware

Consulta [docs/HARDWARE.md](docs/HARDWARE.md).

El protocolo inicial usa una línea JSON por solicitud y respuesta. Python no abrirá hardware si `config/settings.json` mantiene `simulation`.

## Limitaciones

- no existen curvas OMS locales validadas;
- no se afirma precisión clínica;
- el HC-SR04 no fue probado;
- el modo hardware cae a simulación si no puede abrir el puerto configurado;
- el lector QR sigue siendo simulado;
- las evaluaciones se almacenan en `data/kiosco.db`;
- no se envían datos a terceros.
