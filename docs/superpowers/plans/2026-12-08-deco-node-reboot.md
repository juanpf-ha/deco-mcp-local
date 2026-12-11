# Reinicio individual Deco Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox syntax for tracking.

**Goal:** Añadir identificación por nombre y reinicio de un satélite concreto al MCP existente.
**Architecture:** Conservar las cuatro consultas y la protección TLS. Una capacidad de escritura explícita habilita un servicio de reinicio con destino resuelto desde inventario fresco y transporte restringido.
**Tech Stack:** Python 3.14, unittest, Docker Compose, SSH/stdio, tplink-deco-api 2.1.1.
**Spec:** ../specs/2026-12-08-deco-node-reboot-design.md

## Global Constraints
No reinicio real sin solicitud posterior del usuario. No principal, grupos ni endpoints arbitrarios. No reintentar escritura. Credenciales y direcciones ocultas por defecto. Cambios bajo rama codex/deco-node-reboot.

## Review Focus
- Nodo desaparecido, duplicado o con rol desconocido: rechazo antes de escribir.
- Destino principal, vacío o all/default: rechazo.
- Corte tras escritura: resultado incierto y ninguna repetición.
- Nombres no confiables: limitar longitud, limpiar controles y etiquetar como datos.
- Cambio de certificado/configuración deshabilitada: impedir transmisión de escritura.

### Task 1: Contrato y base
**Files:** docs/validation.md, tests/test_core.py (baseline).
**Interfaces:** datos de device_list; endpoint individual comprobado en código público del firmware.
- [x] Inspeccionar firmware sin enviar escrituras y registrar payload/destino comprobados.
- [x] Ejecutar suite base en Docker, sin red durante pruebas.
- [x] Si contrato individual no es verificable, conservar escritura bloqueada y reportar límite concreto.

### Task 2: Nodos y reinicio
**Files:** deco_mcp_local/{config,router,transport,tools,server}.py; nuevo deco_mcp_local/actions.py; tests/test_actions.py, tests/test_transport.py, tests/test_sdk.py.
**Interfaces:** deco_nodes({}) -> inventario con alias estable/nombre/modelo/rol/estado/reboot_available; deco_reboot_node({node_id}) -> accepted/uncertain/refused. Config allow_node_reboot; sin allowlist adicional de alias, según decisión registrada. Router.reboot_node(node_id, privacy) con inventario fresco y exactamente una orden.
- [x] Escribir pruebas de configuración, inventario y rechazo de principal/desconocido/duplicados/argumentos adicionales.
- [x] Ejecutar pruebas nuevas y confirmar fallos por funciones aún ausentes.
- [x] Implementar allowlist de reinicio individual, validación estricta y servicio de acciones; exposición MCP con required node_id y anotaciones de escritura no idempotente.
- [x] Probar incertidumbre por timeout y payload exacto contra peer sintético usando SDK real; sin credenciales físicas.
- [x] Añadir observación posterior del nodo sin repetir la orden ni confundir conectividad con prueba de reinicio.
- [x] Ejecutar suite completa y registrar resultado.

### Task 3: Documentación y despliegue
**Files:** README.md, README.es.md, SECURITY.md, CHANGELOG.md, compose.yaml, .env.example, docs/validation.md, pyproject.toml, deco_mcp_local/__init__.py.
**Interfaces:** imagen versionada y script SSH existente.
- [x] Documentar herramientas, activación explícita, selección de satélite, incertidumbre y límites de validación.
- [x] Revisar diff y ejecutar suite offline completa antes del despliegue.
- [x] Respaldar instalación Ubuntu01, construir imagen nueva, conservar imagen anterior para rollback.
- [x] Probar inicio MCP, listado, lecturas y rechazo de escritura deshabilitada; habilitar sólo capacidad comprobada.
- [x] Registrar alias/nombre del garage sin enviar reinicio real. Guardar contexto de proyecto y commit en rama de trabajo, sin publicar ni fusionar.
