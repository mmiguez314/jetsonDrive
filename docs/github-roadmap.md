# Roadmap GitHub (Milestones + Issues)

Este documento define un set inicial de hitos para planificar nuevas funcionalidades y correcciones.

## Milestones sugeridos

1. `M1 - Base estable` (target: 2026-03-15)
   - Estabilizar conexion WebSocket de control y camara.
   - Mejorar manejo de errores de red.
2. `M2 - UX operativa` (target: 2026-04-15)
   - Ajustes de UI para operadores.
   - Presets de movimiento mas robustos.
3. `M3 - Observabilidad` (target: 2026-05-15)
   - Metricas de latencia y eventos.
   - Logging estructurado para diagnostico.

## Ejemplos de issues

### Feature

- Titulo: `[FEATURE] Selector dinamico de fiducial para camara`
- Labels: `feature`, `needs-triage`
- Milestone sugerido: `M2 - UX operativa`
- Criterios:
  - Cambio de `AGAR_CAMERA_TAG_ID` desde UI sin reiniciar.
  - Validacion de rango y feedback en pantalla.

### Bug

- Titulo: `[BUG] Reconexion WS no recupera stream de camara`
- Labels: `bug`, `needs-triage`
- Milestone sugerido: `M1 - Base estable`
- Severidad: alta
- Reproduccion:
  1. Conectar control y camara.
  2. Cortar red por 10 segundos.
  3. Restaurar red y verificar que no vuelve el stream.

## Convencion de labels recomendada

- `bug`: errores funcionales.
- `feature`: nuevas capacidades.
- `needs-triage`: pendiente de clasificacion tecnica.
- `priority:high`, `priority:medium`, `priority:low`: urgencia.

