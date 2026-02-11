# jetsonDrive

Aplicacion FastAPI para controlar movimiento y visualizar datos/camara asociados a fiduciales.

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

