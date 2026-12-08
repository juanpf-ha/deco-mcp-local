# Primera etapa: reinicio individual de un nodo Deco

Fecha: 2026-12-08

## Intención y alcance
Permitir solicitar el reinicio de un AP concreto desde el MCP de Ubuntu01. Primer caso: AP del garage. El usuario eligió desarrollo por etapas.

## Alternativas
- Por etapas (elegida): identificar nodos y añadir reinicio individual; ampliar operaciones después de validarlo.
- Varias operaciones juntas: reinicio, reservas DHCP y nombres; descartada para esta etapa por elección del usuario.

## Comportamiento propuesto
- Añadir consulta de nodos con nombre legible, modelo, rol, estado y alias estable. Mantener credenciales, MAC e IP ocultas por defecto.
- Añadir herramienta de reinicio que reciba el alias exacto de un nodo y resuelva internamente el identificador exigido por el firmware. Los nombres sirven para elegir; no se usan como identificador ambiguo al ejecutar.
- Habilitar explícitamente la capacidad de reinicio en la configuración del servidor. Mantener las operaciones actuales de lectura.
- Restringir la nueva ruta de escritura al reinicio de un único nodo satélite conocido. No admitir destino vacío, todos los nodos, nodo principal ni peticiones arbitrarias.
- Informar que el comando fue aceptado únicamente cuando exista evidencia de la respuesta. Un corte o timeout devuelve resultado incierto y no dispara reintentos automáticos.
- Después de solicitar el reinicio, comprobar el retorno del nodo y reportar la evidencia disponible sin afirmar que reinició sólo porque responde.

## Implementación y validación
Extender el proyecto Python existente, su lista de endpoints permitidos y el transporte TLS con huella verificada. Probar con respuestas sintéticas: selección de nodo, rechazo de principal/desconocido, escritura deshabilitada, payload exacto, errores e incertidumbre sin reintentos. Comprobar regresión de las cuatro consultas existentes.

La documentación local describe admin/device, form reboot, operation write y params.device_id. Confirmar el contrato en el código web/firmware disponible antes de implementarlo; si no se puede demostrar selección individual, no enviar la orden.

Preparar una versión instalable y respaldo en Ubuntu01. La prueba real reinicia exclusivamente el AP del garage, tras identificarlo inequívocamente y contar con una solicitud del usuario de ejecutar ese reinicio. Aprobar el desarrollo no ejecuta por sí solo un reinicio.

## Fuera de esta etapa
Cambios de Wi-Fi, DHCP, reservas, nombres, firmware, reinicio del principal o de toda la red y restauración de fábrica.

## Decisiones propuestas por el implementador
Reutilizar Python, Docker y SSH/stdio; habilitación por configuración; comenzar por satélites; ninguna repetición automática de órdenes de reinicio.

## Resultado de verificación del contrato
La inspección de los módulos públicos del firmware estableció un contrato distinto al ejemplo genérico inicial: admin/device, form=system, operation=reboot, params.mac_list con exactamente una MAC seleccionada. La implementación utiliza ese contrato observado y mantiene bloqueado form=reboot. No se envió ninguna mutación para descubrirlo.
