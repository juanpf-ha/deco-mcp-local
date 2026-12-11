# deco-mcp-local

**Estado: versión alfa experimental.** [Notas de versión](CHANGELOG.md).

MCP para TP-Link Deco con consultas y **reinicio individual opcional de satélites**, ejecutado en tu servidor Linux con
Docker y accesible por SSH/stdio. No abre un puerto MCP ni usa la nube de TP-Link.

Es experimental: se probaron login, estado y lista de clientes en una malla
X20 1.4.0/M5 1.9.5. Eso no certifica otras revisiones o firmwares. La API del Deco
no está documentada oficialmente. Ver [validación](docs/validation.md).

## Privacidad

Las cuatro consultas originales no devuelven nombres por defecto y reemplazan MAC/IP por alias HMAC estables. `deco_nodes` muestra nombres de nodos como datos no confiables. Los
alias permiten relacionar dispositivos y nodos entre consultas. Es
**seudonimización**, no anonimato: modelos, firmware, topología, cantidades y
tráfico todavía revelan información. Los resultados llegan al cliente MCP y,
si usás un modelo en la nube, pueden enviarse a su proveedor.

Consultas originales: `deco_status`, `deco_clients`, `deco_reservations` y
`deco_traffic`. Se agregan `deco_nodes` y `deco_reboot_node`; el reinicio se habilita explícitamente. No hay consultas arbitrarias. Las listas
usan `limit` y `offset`; dispositivos admite `online_only` booleano.

## Instalación

1. Leé [el modelo de seguridad](SECURITY.md) y descargá el código en el servidor.
2. Construí y probá los contenedores con los comandos del [README](README.md).
3. Obtené la huella SHA-256 del certificado con `--inspect-certificate` y
   **verificala por una vía confiable** antes de aceptarla.
4. Ejecutá `python3 scripts/enroll.py` en una terminal local del servidor, o por
   SSH con terminal. La contraseña se pide de forma oculta y queda en `secrets/`.
   Nunca la pegues en el chat ni la pases como argumento.
5. Ejecutá `chmod 755 scripts/run-mcp.sh` y luego
   `docker compose run --rm -T --no-deps deco-mcp --check`.
6. Adaptá localmente [la plantilla Codex](examples/codex-config.toml) con tu
   usuario, host y ruta. No publiques esa configuración personalizada.

El contenedor se inicia por cada sesión MCP; no uses `compose up -d`.
La primera ejecución de Compose crea su propia red bridge. No toca servicios
existentes, no necesita modo privilegiado y no monta el socket Docker.

La huella es obligatoria y se comprueba antes de enviar la contraseña. Si cambia,
se bloquea la conexión hasta que la vuelvas a verificar. Copiar una huella sin
verificar no demuestra que el dispositivo sea tu router.

`DECO_REVEAL_IDENTIFIERS=1` en el `.env` local permite mostrar nombres y direcciones
para diagnosticar; esos datos pueden llegar al modelo. Ninguna herramienta puede
activar ese modo. Conservá el valor predeterminado `0` salvo necesidad concreta.

## Publicación segura

El repositorio usa ejemplos ficticios, conserva la licencia MIT y la atribución
original. `.env` y `secrets/` están ignorados y no entran en la imagen Docker.
Revisá archivos e historial completo antes de publicar. No subas salidas reales,
capturas, credenciales, respaldos ni configuración SSH.

El bloqueo de destinos implementado en Python no reemplaza un firewall de salida
contra una dependencia maliciosa. Para aislamiento adicional usá una VM/VLAN y
reglas que permitan únicamente TCP 443 al router. No se cambia automáticamente
el firewall de un servidor que ya aloja otros servicios.

Ver [README completo](README.md), [SECURITY](SECURITY.md) y
[atribuciones](NOTICE.md) para límites, pruebas y mantenimiento.


## Reinicio individual opcional

Agregá `DECO_ALLOW_NODE_REBOOT=1` al `.env` privado del servidor para habilitarlo;
por defecto es `0`. Consultá `deco_nodes` y pasá su alias exacto como `node_id` a
`deco_reboot_node` solamente cuando el usuario haya solicitado el reinicio real.
Se acepta un único satélite conectado. El principal, destinos ambiguos o vacíos,
roles desconocidos y listas de varios nodos quedan rechazados. Los clientes y
nodos que dependan de ese AP pueden desconectarse temporalmente.

Una respuesta `accepted` confirma la recepción de la orden, no que ya reinició.
Si se pierde la respuesta se devuelve `uncertain`: no repetir automáticamente.
La lectura posterior informa conectividad, con `reboot_verified=false`; usá
`deco_nodes` para observar su salida y regreso. Las pruebas son sintéticas y el
contrato se contrastó con el código web del firmware; esta versión todavía no
ha ejecutado un reinicio físico. No admite otros cambios ni reset de fábrica.


## Detalles de clientes (0.3.0)
`deco_clients` conserva paginación y alias estables. La opción del operador
`DECO_REVEAL_CLIENT_NAMES=1` muestra nombres no confiables (máximo64 caracteres)
sin revelar IP/MAC; por defecto0. DECO_REVEAL_IDENTIFIERS=1 conserva su efecto.
Campos nuevos: node_name, node_status, node_source, current_band, mesh_enabled,
preferred_node, preferred_band y preferences_status. Mesh puede ser true, false
o null (no disponible). Banda actual: 2.4GHz/5GHz/6GHz o null. Preferencias
guardadas: no disponibles en la API web soportada, nunca inferidas del estado.
El access_host numérico no identifica un nodo por MAC. Una consulta por nodo
resuelve únicamente pertenencia online única tras un recorrido completo.
Lecturas parciales/ambiguas dejan nodo desconocido; no son una captura atómica.
Máximo8 nodos, presupuesto90s y hasta15s por consulta; el transporte puede
agregar tiempo. No se cambian ajustes del router.
