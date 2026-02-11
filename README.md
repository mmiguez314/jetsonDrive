# jetsonDrive

Aplicacion FastAPI para controlar movimiento y visualizar datos/camara asociados a fiduciales.

## ¿Qué es la Jetson?

NVIDIA Jetson es una serie de computadoras embebidas diseñadas específicamente para aplicaciones de inteligencia artificial, visión por computadora y aprendizaje profundo en dispositivos edge (al borde de la red). Son sistemas en módulo (SoM) o kits de desarrollo que integran GPU, CPU, memoria y almacenamiento en un formato compacto y de bajo consumo energético.

### Características principales:

- **GPU NVIDIA**: Incluyen arquitectura CUDA para procesamiento paralelo de IA
- **Bajo consumo**: Optimizadas para aplicaciones móviles y embebidas
- **Soporte completo de software**: Compatible con frameworks como TensorFlow, PyTorch, OpenCV
- **Casos de uso**: Robótica autónoma, visión industrial, drones, vehículos autónomos, IoT inteligente

### Modelos disponibles y precios (2026):

| Modelo | Precio aproximado (USD) | Características principales |
|--------|-------------------------|----------------------------|
| Jetson Nano | $99 - $149 | Ideal para aprendizaje y proyectos básicos (descontinuado en favor de Orin Nano) |
| Jetson Orin Nano | $199 - $299 | 20-40 TOPS AI, reemplazo del Nano con más rendimiento |
| Jetson Xavier NX | $399 - $479 | 21 TOPS AI, equilibrio entre rendimiento y consumo |
| Jetson AGX Orin | $999 - $1,999 | 200-275 TOPS AI, máximo rendimiento para aplicaciones complejas |
| Jetson AGX Xavier | $699 - $899 | 32 TOPS AI (modelo anterior a Orin) |

**Nota**: Los precios pueden variar según el proveedor, región y disponibilidad. Se recomienda verificar con distribuidores oficiales de NVIDIA.

### Enlaces útiles:

- [NVIDIA Jetson Official](https://www.nvidia.com/en-us/autonomous-machines/embedded-systems/)
- [Jetson Developer Zone](https://developer.nvidia.com/embedded/jetson)
- [JetPack SDK](https://developer.nvidia.com/embedded/jetpack)

## Requisitos

- Python 3.10+
- Dependencias principales:
  - `fastapi`
  - `uvicorn`
  - `websockets`
  - `pyzmq` (opcional)

## Ejecucion local

```bash
python3 driveAgarFiducial.py --host 0.0.0.0 --port 8091
```

Abrir en navegador:

- `http://localhost:8091/`

## Variables de entorno relevantes

- `AGAR_WS_URL`: websocket de control (default `ws://192.168.0.55:8081/ws`)
- `AGAR_CAM_WS_URL`: websocket de camara (default `__AUTO__`)
- `AGAR_ZMQ_ENDPOINT`: endpoint ZMQ (default `tcp://127.0.0.1:5556`)
- `AGAR_ZMQ_TOPIC`: topico ZMQ (default `SENSOR`)
- `AGAR_CAMERA_TAG_ID`: fiducial de referencia para camara (default `1810`)
- `AGAR_HTTP_HOST`: host HTTP (default `0.0.0.0`)
- `AGAR_HTTP_PORT`: puerto HTTP (default `8091`)

## Gestion del proyecto en GitHub

Este repositorio incluye:

- Plantillas para reportes de bug y solicitudes de feature en `.github/ISSUE_TEMPLATE/`
- Guia de roadmap con hitos sugeridos en `docs/github-roadmap.md`

