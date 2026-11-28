# Changelog

Todos los cambios relevantes del proyecto se documentan en este archivo.

**SIGEDA** (Sistema de Gestión Documental del Acueducto Bodegas y Pilas) se
construye desde el 04/11/2026 sobre la base de código de **LICS v2.5.0**
(Alejandro Arias Rojas, con su autorización). Las entradas desde `[0.1.0]`
hacia arriba son de SIGEDA; las entradas de `2.5.0` hacia abajo son el
historial original de LICS, que se conserva tal cual por crédito a su autor
y porque documenta decisiones de infraestructura que SIGEDA todavía usa.

El formato utiliza estas categorías:

- Added
- Changed
- Fixed
- Removed
- Security
- Validated
- Pending

---

## [No liberado]

> 23/11/2026: confirmado el despliegue de producción (laptop Windows de la
> ASADA) y cerrado el renombrado lics→sigeda del instalador y la
> infraestructura. Los Incrementos 2 a 4 (13/11/2026) no habían quedado
> registrados aquí todavía — ver `docs/evidencia/` para el detalle y la
> evidencia real de cada uno.
>
> 24/11/2026: rediseño visual completo del frontend (login, barra lateral,
> las 17 pantallas), y **primera prueba real end-to-end del instalador de
> Windows** sobre el hardware de Kendal (imagen dorada, runner self-hosted,
> `.exe` compilado e instalado). Encontró varios problemas reales —
> detallados abajo — ya corregidos donde fue simple, anotados como
> pendientes donde no.
>
> 28/11/2026: construida PAN-02 "Inicio" (el único enlace global del
> mapa de navegación del prototipo que faltaba) y encontrada la causa
> real — no solo el síntoma — del bug de red de Docker en WSL2 del
> 24/11/2026.

### Added

- Incrementos 2 a 4 completos (13/11/2026): sesión y cuentas (PAN-01,
  PAN-14, RNF-09), expediente completo (PAN-02, PAN-04, PAN-06, PAN-13) con
  sus diálogos, abonado y personas, respaldo y restauración cifrados
  (PAN-08, D-05), importación de SADA (PAN-09), tipos de documento (PAN-10,
  CRUD real), completitud a fondo (PAN-07), bitácora (PAN-11), exportación
  (PAN-12). 252 pruebas automáticas en verde, 0 infracciones de
  accesibilidad.

### Added

- Enlace fijo "Nuevo abonado" (PAN-06) en el grupo "Expediente" de la
  barra lateral. Antes solo se llegaba a través del aviso de "sin
  resultados" al buscar una paja inexistente — el mapa de navegación
  oficial del prototipo (`pantallas.json`, sección "NAV") ya marcaba
  "Nuevo abonado" como enlace global (`*`) desde el Incremento 2a
  (13/11/2026); nunca se había implementado así. Confirmado con el
  historial de git que el rediseño visual del 24/11/2026 no le quitó
  nada: la barra anterior ya tenía esta misma carencia.
- Rediseño visual del frontend (24/11/2026): login de pantalla dividida,
  barra lateral agrupada, botones y tarjetas más espaciados en las 17
  pantallas, sin cambiar ninguna regla de negocio. 0 infracciones de
  accesibilidad (axe-core) mantenidas.
- **PAN-02 "Inicio" (28/11/2026)**: el único enlace global del mapa de
  navegación del prototipo (`pantallas.json`, sección "NAV") que nunca
  se había construido — quien iniciaba sesión caía directo en "Buscar
  expediente". Contenido fiel al `SCREENS["PAN-02"]` del prototipo
  navegable (saludo según la hora, fecha de hoy, aviso si el respaldo
  quedó fallido o pendiente, 3 accesos directos, "Últimos expedientes
  abiertos"), salvo el panel "Avance de la digitalización" (pedido
  explícito de Kendal: no es tan importante). "Últimos expedientes
  abiertos" se guarda en `localStorage` por cuenta
  (`features/sigeda/expedientes-recientes.ts`): no hay ningún registro
  de "consulta" en la bitácora (RF-15 solo registra cambios, abrir un
  expediente no es uno), así que no hay de dónde más sacarlo sin
  inventar un dato que el servidor no tiene. El login ahora redirige
  ahí (antes a un abonado de prueba hardcodeado, `0412`). Verificado de
  punta a punta con Playwright contra la app real (login, los 7
  enlaces de la barra lateral, buscar y abrir el abonado 0412, volver a
  Inicio y confirmarlo en "recientes"), 0 infracciones de
  accesibilidad.

### Changed

- Renombrado lics→sigeda (23/11/2026) de todo `infra/`, `scripts/` y
  `.github/workflows/`: Electron (`package.json`, canales IPC, tareas
  programadas de Windows, instalador NSIS), systemd, `compose.prod.yml` /
  `.env.prod.example` (incluida la falta de los volúmenes de documentos
  cifrados/respaldos/exportaciones, que se agregó), el workflow de
  GitHub Actions (`SIGEDA-Setup`, runner `sigeda-windows`).

### Fixed

- `infra/systemd/sigeda-backup.service` disparaba el `scripts/backup.sh`
  viejo de LICS (`pg_dump` sin cifrar, sin el volumen de documentos),
  nunca conectado al mecanismo real que SIGEDA construyó en el
  Incremento 3a (`apps/respaldos`, cifrado AES-256-GCM, verificado con
  SHA-256). Ahora dispara `manage.py respaldar automatico`. De haberse
  instalado tal cual estaba, el respaldo diario automático de producción
  habría sido el incorrecto.
- `provision-golden-image.sh` generaba `.env.prod` sin sustituir
  `DOCUMENT_ENCRYPTION_KEY_B64` (el generador no se había actualizado
  cuando esa variable se agregó el 23/11/2026) — encontrado el
  24/11/2026 en la primera instalación real, cuando `start.sh` lo
  rechazó recién al validar el entorno.
- **Causa real (no solo el síntoma) del bug de red de Docker en WSL2**
  anotado como pendiente el 24/11/2026 ("la red interna de Docker se
  puede quedar en mal estado... se corrige con
  `systemctl restart docker`"). Reproducido el 28/11/2026 en la laptop
  de Kendal: `nginx` fallaba con "host not found in upstream" al
  arrancar, o con `recv() failed (111: Connection refused) while
  resolving` después. La causa real es que nginx resuelve
  "frontend"/"backend" **una sola vez**, con el resolvedor del sistema
  operativo, al arrancar — y en esta laptop ese resolvedor hereda de
  Tailscale (la VPN instalada) una lista de dominios de búsqueda
  (`search ...` + `options ndots:0` en `/etc/resolv.conf`) que puede
  hacer fallar esa única resolución. Reiniciar Docker "arreglaba" esto
  por pura casualidad: regenera `/etc/resolv.conf` en ese momento, no
  corrige la causa. Arreglo real en `infra/nginx/default.conf` y
  `default.prod.conf`: `resolver 127.0.0.11 valid=10s;` (el DNS propio
  de Docker) + `proxy_pass` a una variable, para que nginx vuelva a
  resolver en cada petición en vez de una sola vez al arrancar.

### Removed

- `infra/windows-demo/` (histórico, ya marcado como no usado en ningún
  lado por su propio README).
- Modo kiosco, descartado desde el diseño real de `infra/windows/`:
  `infra/systemd/lics-kiosk.service`, `scripts/start-kiosk.sh`,
  `scripts/install-kiosk.sh`, `scripts/install-autologin-gdm.sh`,
  `scripts/install-workstation.sh`, `scripts/install-desktop-user.sh`,
  `scripts/wait-for-sigeda.sh` (antes `wait-for-lics.sh`, solo se usaba
  para esperar antes de abrir el kiosco Chromium).
- El universo viejo de respaldo/restauración en bash, reemplazado por
  `apps/respaldos`: `scripts/backup.sh`, `scripts/restore.sh`,
  `scripts/test-restore.sh`, `scripts/verify-backup.sh`,
  `scripts/cleanup-backups.sh`. `scripts/rollback.sh` se conserva (revierte
  una actualización de código fallida, no el respaldo del archivo
  documental): su resguardo pre-rollback ahora llama al mecanismo real en
  vez del `backup.sh` retirado, y `scripts/update.sh` genera su propio
  respaldo pre-actualización inline (mismo formato que ya esperaba
  `rollback.sh` para restaurar).

### Validated

- Instalador de Windows probado de punta a punta por primera vez
  (24/11/2026), contra hardware real: build offline → imagen dorada →
  runner self-hosted (`sigeda-windows`, ya registrado) → `.exe`
  compilado por GitHub Actions → instalado → app real de SIGEDA
  alcanzada y usable (login, completitud, buscar expediente). Evidencia
  real, no simulada; ver detalle de lo encontrado en "Pending" abajo.

### Fixed

- `infra/windows/electron/main.js` cargaba `http://127.0.0.1/` (la
  pantalla genérica que quedó de la base LICS: `src/app/page.tsx`,
  `/account`, `/system/status`, con módulos "Inventario"/"Ventas" que
  no aplican a SIGEDA) en vez de `http://127.0.0.1/sigeda/`, la app
  real. Encontrado el 24/11/2026 en la primera instalación real.
  Corregido; falta recompilar el `.exe` para confirmarlo en hardware.
- **D-05 (observación 1 de la retroalimentación del Plan de Pruebas,
  16/11/2026, severidad alta/crítica según su propia escala): una
  versión de documento puede quedar con fila en `version_documento`
  pero sin archivo confirmado.** `cargar_documento`/`cargar_nueva_version`
  mueven el archivo de cuarentena a su ubicación definitiva con
  `transaction.on_commit`, DESPUÉS de que la fila ya quedó commiteada
  — si el proceso muere justo ahí (el daemon de Docker se reinicia
  solo dentro de WSL2, algo que esta misma laptop ya demostró hoy que
  pasa de verdad), la fila queda viva con el archivo todavía en
  cuarentena. Agregado el caso de reconciliación al arrancar que pedía
  la observación: `apps/documents/management/commands/
  reconciliar_documentos.py` (autocuración si el archivo sigue en
  cuarentena; lo deja ver, sin esconderlo, en la bitácora y en la
  salida si no está en ningún lado), con su propio timer de systemd
  cada 2 minutos (`sigeda-reconciliacion.timer`, mismo patrón que
  `sigeda-watchdog.timer`). 3 pruebas automáticas nuevas, probado
  también de verdad simulando el corte (mover el archivo de vuelta a
  cuarentena, y borrarlo del todo).
- Observación 4 de la misma retroalimentación: "Pesa 10,0 MB" para un
  archivo de 10 485 761 bytes (1 byte sobre el máximo) parecía decir
  que mide justo el límite, no que lo pasa — el redondeo ahora va
  siempre hacia arriba. El mensaje de un archivo vacío (0 bytes) decía
  "Es un archivo PDF. Solo se aceptan PDF o PNG" (contradictorio: PDF
  sí se acepta); ahora dice que está vacío. 2 pruebas automáticas
  nuevas (`controlador.py`).
- DIMEX se validaba como 11 o 12 dígitos (`controlador_personas.py`),
  un rango sin confirmar — Kendal confirmó el 28/11/2026 que es 12
  exactos (la cédula jurídica, 10 dígitos, ya estaba bien). Ajustado el
  rango, el texto de ayuda de PAN-06
  (`features/sigeda/identificacion.ts`) y las pruebas automáticas.

### Added

- `apps/accounts/management/commands/crear_cuentas_iniciales.py`: crea
  las cuentas reales `secretaria`/`administracion` (sin ningún dato
  ficticio, a diferencia de `seed_sigeda_demo`) con contraseñas al
  azar y `es_contrasena_temporal=True` — SIGEDA ya obliga a cambiarlas
  en el primer inicio de sesión (RF-20), no es solo una sugerencia
  como con el superusuario genérico de Django. `provision-golden-
  image.sh` ya lo llama al construir la imagen dorada, mismo patrón
  que el administrador inicial: contraseñas en
  `CUENTAS_INICIALES_SIGEDA.txt`, solo root, distintas en cada build.

### Pending

- La contraseña de Postgres puede desincronizarse de `.env.prod` si el
  archivo se regenera (p. ej. se borra a mano) después de que el volumen
  de Postgres ya quedó inicializado con una contraseña anterior —
  encontrado hoy tras varias corridas de `provision-golden-image.sh`
  durante la misma prueba. Si vuelve a pasar, se corrige con
  `ALTER USER sigeda WITH PASSWORD '...'` usando el valor real de
  `.env.prod`, sin perder datos.
- Volver a registrar el runner self-hosted de GitHub Actions con el label
  `sigeda-windows` si se usa en otra máquina — hoy ya se registró y
  probó con éxito en la laptop de Kendal.

---

## [0.1.0] - 2026-11-05

> Avance de Construcción (06/11/2026): script DDL del Modelo ER v1.1 y
> rebanada vertical de CU-04 Cargar documento, sobre la base de LICS v2.5.0.

### Added

- Modelo ER v1.1 completo (14 tablas) como modelos Django, con CHECK, UQ
  parciales, los 2 EXCLUDE de `vinculo_abonado` (RN-02) y llaves primarias
  compuestas (apps `abonados`, `bitacora`, `respaldos`, y adiciones a
  `accounts`, `configuration`, `documents`).
- `db/ddl/sigeda_v1.1.sql`, generado desde la base migrada.
- CU-04 Cargar documento: `ControladorDocumentos`, cifrado AES-256-GCM,
  SHA-256, bitácora de solo inserción, API REST y frontend (PAN-05 con sus
  6 estados, PAN-04 y PAN-13 mínimos), con la guía de estilo propia de
  SIGEDA (`frontend/src/app/sigeda/`).
- Catálogos iniciales (sectores, 14 tipos de documento, grupo "Permiso o
  formulario") y datos de prueba ficticios.
- `docs/evidencia/prueba_terminado_CU04.md`, con evidencia real.
- 40 pruebas automáticas nuevas (`make test-sigeda`), una por cada
  restricción del modelo y cada caso de la prueba de terminado de CU-04.

### Removed

- Apps de negocio de LICS (`inventory`, `sales`, `cash`, `customers`,
  `legacy_migration`) y todo lo que dependía de ellas en `apps/core`
  (búsqueda, panel de inicio, reportes, `ModulePermissions`,
  `PaymentMethod`) y en el frontend (incluida la administración de
  usuarios con permisos por módulo).
- Documentación histórica de LICS no aplicable a SIGEDA (auditorías,
  roadmap, backlog de cliente, migración DBF, modelo de datos de negocio,
  capturas de pantalla de módulos de negocio).

### Changed

- Nombre del proyecto Docker Compose de desarrollo: `lics` → `sigeda`.
- Marca visible en las pantallas que quedan de LICS (título, logo,
  endpoint de salud) → SIGEDA.

### Pending

- Ver «[No liberado]» arriba: Incrementos 2 a 4 y el renombrado
  lics→sigeda del instalador ya se cerraron (13/11/2026 y 23/11/2026).
  Queda compilar/probar el instalador en hardware Windows real y las
  preguntas abiertas con la administradora (CLAUDE.md, sección 9).

---

## [2.5.0] - 2026-10-27

> Implementa el plan del 2026-10-22 (`docs/auditoria-mejoras-2026-10-22.md`;
> la sección 6 tiene el detalle de cada punto): servicios con cobro por
> líneas, recepción completa, orden de productos y etiquetas, traslados a
> la otra sede y crear lo que falta desde el mismo formulario.

### Cómo llevar esta versión a una instalación existente

- **Django y Next:** con el release offline de `2.5.0` copiado en
  `C:\lics-dev\`, usar **LICS > Actualizar aplicación (Django/Next)…**.
  `update.sh` respalda, corre las migraciones y vuelve a correr
  `setup_roles`, así que el permiso nuevo de Ventas y los de traslados se
  aplican solos.
- **App de escritorio:** `LICS Setup 2.5.0.exe` se instala encima del
  actual y no reemplaza la distro. Trae el menú LICS de la 2.4.0 a quien
  no lo tenga. Antes de instalarlo, respaldar fuera de la distro: el
  desinstalador de los `.exe` anteriores, que corre al instalar encima,
  pregunta si borrar la distro `lics-wsl` (base y respaldos); la
  respuesta es **No**.
- **Migraciones:**
  - `customers/0012`: precio de mano de obra del tipo de servicio (vacío en
    los existentes) y descripción como texto libre. Aditiva.
  - `customers/0013`: líneas de cobro. **Mueve datos sin cambiar montos:**
    cada servicio que tenía precio queda con una línea "Servicio" por ese
    mismo precio y sus accesorios en ₡0. El total de cada servicio, lo
    congelado de los entregados y los cierres de caja quedan iguales.
  - `customers/0014`: quita el kit de accesorios del tipo de servicio
    (agregado en la `0012`). Destructiva solo para esa lista de referencia,
    sin movimientos de inventario.
  - `customers/0015`: borra el histórico de precios por tipo de servicio
    (`ServiceTypePriceHistory`). **Destructiva para esa tabla:** guardaba el
    total de cada servicio, con los accesorios, como si fuera el precio del
    tipo, y era la causa del precio que se acumulaba. Ya no se escribía ni
    se leía. No toca servicios, líneas, accesorios ni montos cobrados.
  - `inventory/0027`: colación ICU `lics_natural` para ordenar "A2" antes
    que "A10". No toca tablas.
  - `inventory/0028` y `0029`: sedes, traslados y sus líneas, el tipo de
    movimiento "Traslado a sede" y la sede "Otra sede" ya creada. Aditivas.
  - `core/0005`: permisos `view/add/change/cancel_transfers`, solo para el
    Administrador. Aditiva.
- **Servicios existentes:** revisar en el detalle de los servicios abiertos
  que la línea "Servicio" migrada tenga el concepto correcto. Se puede
  cambiar o partir en mano de obra y accesorios antes de entregar.
- **Sede:** renombrar "Otra sede" desde el panel de administración
  (Inventario › Sedes) con el nombre real.

### Added

- **Cobro por líneas en los servicios** (puntos 3 y 1B):
  - "Mano de obra" u otros conceptos, cada uno con cantidad y precio;
  - los accesorios llevan su propio precio, fijo al agregarlos (el precio
    de venta del producto en ese momento);
  - el total se calcula solo y ya no se escribe a mano;
  - la factura muestra el detalle.
  Solo el Administrador ve y cambia montos.
- **Accesorios editables** en el servicio: cantidad, precio y notas. Al
  cambiar la cantidad se revierte la salida de inventario vigente y se
  registra una nueva; quitar el accesorio o anular el servicio devuelve
  solo la salida vigente.
- **Tipo de servicio completo** (punto 1A): precio de mano de obra (solo lo
  ve el Administrador; es el precio que propone la línea), descripción de
  qué incluye y pantalla para administrarlos en Servicios › Tipos de
  servicio.
- **Recepción completa del servicio** (punto 1C):
  - cliente, uno o varios inyectores del mismo cliente, fecha, tipo de
    servicio (solo el Administrador) y lo que reporta el cliente de cada
    inyector, en un solo formulario;
  - un servicio por inyector, todos o ninguno
    (`POST /api/customers/service-records/receive/`, hasta 20);
  - cliente y tipo se crean desde la lista; el inyector, con "+ Nuevo
    inyector de …" con el cliente ya puesto;
  - cada fila avisa si el inyector ya tiene un servicio abierto, sin
    bloquear.
- **"Corregir recepción"** en el detalle del servicio: inyector (del mismo
  cliente) y fecha de recepción, mientras no esté entregado.
- **Aviso al entregar un servicio con total ₡0.**
- **Orden de la lista de productos** (punto 2): por código, nombre,
  descripción, ubicación, existencia, fecha de registro o de modificación,
  ascendente o descendente, desde el selector o los encabezados. Recuerda
  el último orden. El código y la ubicación se ordenan de forma natural
  ("A2" antes que "A10").
- **Etiquetas con orden y copias** (puntos 2 y 4): "Generar etiquetas" abre
  una ventana con los productos seleccionados (aunque estén en otras
  páginas), el orden (propuesto: el de la lista) y las copias de cada uno
  (1 por defecto, con un atajo para poner la misma cantidad a todos).
- **Traslados a la otra sede** (punto 6), en Inventario › Traslados, solo
  para el Administrador:
  - documento con líneas: borrador → confirmar (sale el inventario) →
    anular con motivo obligatorio (vuelve);
  - guía de traslado en PDF, solo con cantidades y una columna "Recibido"
    para anotar;
  - la sede se elige de una lista y se crea desde el mismo traslado;
  - Movimientos muestra "Traslado #N" con enlace. "Productos que más se
    mueven" no los cuenta; Bajo mínimo sí los refleja.
- **Crear lo que falta desde el mismo formulario** (punto 7), en una
  ventana encima que no pierde lo escrito y deja elegido lo creado:
  - en los buscadores (cliente, proveedor, producto), cuando no hay
    resultados: "+ Crear … «lo buscado»", con lo buscado ya escrito;
  - en las listas desplegables (ubicación, sede, tipo de servicio,
    categoría de costo): la última opción "+ Nueva …".
  Solo aparece para quien puede crear eso. Cerrar con Esc o la × pregunta
  si hay cambios, y Ctrl+S guarda solo la ventana abierta.

### Changed

- **El rol Ventas puede crear clientes** desde la venta o la proforma
  (`add_customers`), sin editarlos.
- **Cierre de caja** (punto 5): "Debe haber al contar" grande, centrado y
  arriba, antes del desglose (también en el detalle, sin repetirse);
  "Total cobrado" centrado y con ese nombre en el formulario y el detalle.
- **Formularios y pantallas uniformes en todo el sistema:**
  - fechas en el mismo formato;
  - montos en colones con ₡, alineados a la derecha;
  - filtros de fechas con su etiqueta;
  - escanear en cualquier buscador de producto elige el producto solo;
  - ya no hay botones "Nuevo" al lado de los campos: se crea desde la
    lista, lo que obliga a buscar antes y evita duplicados.
- **Textos de la interfaz neutros e informativos** en todo el sistema, en
  vez de imperativos: "Búsqueda por nombre…" en vez de "Busque por
  nombre…", "El cliente es obligatorio." en vez de "Debe seleccionar un
  cliente.". Incluye los mensajes del backend que se muestran en pantalla.
- `POST /api/inventory/products/labels/` acepta `items` (producto y copias,
  en el orden en que se imprimen); `product_ids` se sigue aceptando.

### Fixed

- **El precio sugerido del servicio crecía cada vez que se guardaba**
  (punto 3): se anotaba el total, con los accesorios, como precio del
  tipo, y el sugerido les volvía a sumar los accesorios.
- **Operaciones simultáneas que descuadraban datos** (pasada previa a la
  liberación, 2026-10-27; venían de versiones anteriores salvo lo de
  servicios). Reproducidas en vivo y corregidas bloqueando el documento y
  los productos mientras se escriben (`apps/core/locking.py`,
  `lock_products`):
  - dos documentos que sacaban el mismo producto a la vez (dos ventas,
    venta y traslado, accesorios en dos servicios) pasaban los dos la
    verificación de existencia y la dejaban en negativo;
  - aprobar un conteo dos veces a la vez (doble clic con red lenta)
    registraba el ajuste dos veces;
  - guardar una venta mientras se confirmaba la devolvía a borrador con el
    stock ya descontado (lo mismo podía pasar en compras, traslados,
    conteos y servicios);
  - una línea agregada a un conteo mientras se aprobaba quedaba sin ajuste;
  - un accesorio agregado mientras se entregaba el servicio salía del
    inventario sin cobrarse.
- **La API permitía lo que la pantalla no:**
  - borrar un servicio, incluso entregado y por el rol Clientes y servicio:
    se llevaba lo cobrado de la caja y dejaba sus accesorios fuera del
    inventario. Ahora un servicio no se borra, se anula;
  - mover una línea de venta o de compra a un documento ya confirmado, o
    sacar una línea de un conteo aprobado;
  - "Corregir recepción" con un inyector de otro cliente, y fechas de
    recepción en el futuro.
- **Respuestas de error 500 donde correspondía un aviso:** borrar algo con
  historial (cliente, inyector, tipo de servicio, proveedor, producto de
  proveedor, categoría de costo, usuario), repetir una acción sobre un
  accesorio ya quitado o un servicio ya anulado, y un servicio cuyo total
  no cabe en el precio (más de ₡99 999 999,99).
- Los avisos de "venta ya confirmada" y similares llegaban como nombre
  técnico (`SaleAlreadyConfirmedError`); ahora son una frase.
- `seed_demo_data --reset` fallaba si había traslados, y no borraba las
  salidas de caja chica.
- **El desinstalador podía borrar la base de datos al actualizar.** Al
  instalar un `.exe` encima de otro, electron-builder corre el
  desinstalador anterior, que preguntaba si borrar la distro `lics-wsl`.
  Desde el 2.5.0, en una actualización no pregunta ni la toca
  (`${isUpdated}`), y en modo silencioso la conserva (`/SD IDNO`).

### Removed

- Kit de accesorios del tipo de servicio: se agregó en esta misma versión y
  se quitó porque descontaba inventario por suposición.
- Histórico de precios por tipo de servicio (`ServiceTypePriceHistory`) y
  su endpoint de solo lectura
  `/api/customers/service-type-price-history/`.

### Pending

- Lo pendiente de la 2.4.0 sigue igual: probar en la máquina Windows el
  menú LICS e "Imprimir", y "Actualizar aplicación" de punta a punta con
  hardware real.

---

## [2.4.0] - 2026-10-22

> Implementa las 30 mejoras auditadas el 2026-09-21
> (`docs/auditoria-mejoras-30-puntos-2026-09-21.md`; la sección 6 tiene el
> detalle de cada punto). El punto 6 (Movimientos en el menú) se descartó a
> pedido del cliente.

### Cómo llevar esta versión a una instalación existente

- **Django y Next:** con el release offline de `2.4.0` copiado en
  `C:\lics-dev\`, usar **LICS > Actualizar aplicación (Django/Next)…**.
  `update.sh` respalda, corre las migraciones y vuelve a correr
  `setup_roles`, así que los roles nuevos se aplican solos.
- **App de escritorio:** el menú nuevo (confirmación, progreso, errores) y
  el visor de PDF para "Imprimir" viven en el `.exe`, no en las imágenes.
  Hay que instalar el `LICS Setup 2.4.0.exe` encima del actual; no borra la
  distro ni los datos.
- **Migraciones, todas aditivas, ninguna borra datos:**
  - `sales/0005` y `customers/0011`: descuento, impuesto y montos
    congelados. Las ventas confirmadas o anuladas y los servicios
    entregados existentes quedan con subtotal = total, sin descuento ni
    impuesto, que es lo que fueron.
  - `cash/0004`: impuestos y descuentos del cierre (0 en los cierres
    existentes).
  - `cash/0005`: caja chica. Los cierres existentes quedan con fondo y
    salidas en 0, así que su diferencia no cambia.
  - `inventory/0026`: código propio del producto (vacío en los
    existentes) con índice único parcial.
  - `core/0004`: el permiso nuevo `view_costs`.
- **Dependencia nueva del backend:** `openpyxl==3.1.5` (Excel). Va dentro
  de la imagen; no requiere nada en la máquina.
- **Usuarios no administradores:** revisar en Usuarios la casilla "Puede
  ver costos". Sin ella, nadie fuera del Administrador ve costos ni el
  precio sugerido.

### Added

- **Impuesto y descuento en ventas, servicios y proforma** (puntos 15, 19
  y 26). El descuento es un monto o un porcentaje sobre el subtotal, y el
  impuesto un porcentaje editable (13 % por defecto) sobre el subtotal ya
  con descuento. Los montos se congelan al confirmar la venta o entregar el
  servicio. El cálculo vive en un solo lugar: `apps/core/money.py`, con su
  espejo en `frontend/src/lib/document-amounts.ts`. Facturas y proforma
  muestran Subtotal / Descuento / Impuesto cuando no son cero.
- **Impuestos como rubro aparte en el cierre de caja** (punto 18). "De ese
  dinero" muestra los impuestos cobrados (de Hacienda), el ingreso del
  negocio (total − impuestos) y los descuentos dados como dato informativo.
  Se fijan al cerrar.
- **Caja chica** (puntos 21 y 22). Fondo semanal heredado del cierre
  anterior (el primero se escribe a mano), salidas con monto y motivo
  registradas durante la semana desde la pantalla de Caja, y en el cierre:
  fondo − salidas = saldo, y lo cobrado + saldo = lo que debe haber al
  contar. Solo el Administrador registra salidas, y no se tocan las de una
  semana ya cerrada.
- **Resumen de ventas** (punto 20), que reemplaza al reporte "Ventas por
  fecha":
  - ventas, servicios y total del negocio por día, semana (sábado a
    viernes) o mes;
  - subtotal, descuentos, impuestos, ingreso y método de pago;
  - comparación contra el período anterior, el año pasado u otro rango.
  Cuenta exactamente lo mismo que la caja.
- **PDF e impresión de todos los reportes, de Movimientos y del cierre de
  caja** (puntos 2 y 27).
  - Generado en el servidor con el diseño de la proforma, con los mismos
    filtros que la pantalla.
  - Botones "Descargar PDF" e "Imprimir" (abre el PDF en el visor).
  - Todos llevan al pie el recuadro "Revisado por / Fecha / Observaciones".
  - Bajo mínimo y Stock por ubicación traen una columna vacía para anotar
    ("Cantidad a pedir", "Conteo físico").
- **Excel de Movimientos** (punto 28): `.xlsx` real con los filtros de la
  pantalla, con saldo si se filtra por un producto.
- **Reporte nuevo "Productos que más se mueven"** (punto 28):
  - entradas, salidas y total movido por producto, con Excel y PDF;
  - no cuenta el inventario inicial;
  - neto de reversiones: lo revertido no cuenta, ni su reversión.
- **Código propio del producto** (punto 16).
  - Opcional, en mayúsculas y único cuando tiene valor.
  - Se busca en productos, el buscador general, compras y ventas.
  - Se muestra en la etiqueta, la proforma y las facturas.
  - El código de barras de la etiqueta lleva el código propio si lo hay.
- **Escanear en compras y ventas** reconoce el código propio. Si una
  familia comparte el código universal, se elige el producto sin código
  propio, o se deja elegir de la lista si hay duda. Antes tomaba uno de la
  familia sin avisar.
- **La variante puede tener su propia ubicación** al crearla (punto 16);
  la del original es solo el valor por defecto.
- **Cambio y restablecimiento de contraseñas** (punto 3): "Mi cuenta" para
  la propia (mínimo 8 caracteres, no cierra la sesión) y restablecer desde
  Usuarios para el Administrador.
- **Filtro por fechas y buscador en cierres de caja** (punto 1).
- **Proformas con cantidades desde Ventas** (`/sales/proforma`).
- **La línea de venta precarga el precio de venta del producto**, con botón
  "usar precio" (puntos 17 y 23).
- **Enlaces al documento de origen en el historial de movimientos**
  (compra, venta, conteo o servicio; punto 12).
- **El cierre de caja se elige de una lista de semanas por cerrar**, en vez
  de un calendario (punto 9).
- **Menú LICS de la app de escritorio** (punto 7):
  - backup y reinicio piden confirmación;
  - las acciones muestran el progreso y el historial de líneas;
  - una sola acción a la vez;
  - si fallan, dicen qué falló (la línea `[ERROR]` del script), guardan el
    registro en `%APPDATA%\LICS\logs\acciones\` y ofrecen "Reintentar".
- `seed_demo_data`: comando de datos de demostración para desarrollo.

### Changed

- **Roles nuevos** (puntos 4, 13, 14 y 25):
  - **Inventario:** solo productos y ubicaciones, con el precio de venta y
    sin costos. Ya no ve compras, proveedores ni conteos.
  - **Ventas:** puede buscar productos y clientes para armar una venta, sin
    esos módulos en su menú, y ve solo el precio de venta.
  - **Clientes y servicio:** recibe, inicia y marca listo. Solo el
    Administrador pone el precio y el tipo de servicio y entrega. El
    operario no ve el precio, el método de pago, el importe de los
    accesorios ni la factura.
  - **Permiso nuevo `view_costs`** (casilla "Puede ver costos"): los costos
    y el precio sugerido solo los ve quien lo tiene, y el precio de venta
    solo lo cambia quien lo tiene.
  Detalle en `docs/security.md`.
- **La caja y los reportes comparten la definición de qué cuenta**: ventas
  confirmadas y activas, servicios entregados y activos. Los inactivos ya
  no cuentan en ninguno.
- **El precio de venta y los costos del producto salen solo de la última
  compra confirmada**; al anular una compra vuelve el precio anterior.
- **Los botones que avanzan un servicio van al final de la pantalla**, como
  en compras (punto 24).
- **"Volver" ya no regresa a la pantalla de edición**: editar es un modo
  del detalle, y cancelar una creación no deja el formulario en el
  historial. Aplica a toda la app.
- El instalador de Windows toma su versión de `VERSION` (punto 10).
- Los montos congelados de ventas y servicios son de solo lectura en el
  admin de Django.
- Los tests del backend corren con `--buffer` (solo muestran la salida de
  los que fallan).

### Fixed

- **Editar una variante que comparte código estándar fallaba** con "Ya
  existe un producto con este código estándar", aunque no se tocara el
  código.
- **Los accesorios de un servicio anulado no volvían al inventario**
  (punto 8).
- **El cálculo de costos quedaba viejo** al agregar, editar o borrar
  líneas de una compra o tocar sus costos de importación; ahora se descarta
  (punto 29).
- **El equivalente en colones de un costo en dólares repetía el mismo
  número** (punto 30).
- **Se podía cerrar una semana que no había terminado** (punto 9).
- **Fechas imposibles en los filtros (2026-02-30) daban error 500**; ahora
  responden 400.
- **El texto de `is_staff` decía que daba acceso a todo**; solo da acceso
  al admin de Django (punto 5).
- La línea de venta mostraba referencias de costo a quien no debe verlas.
- El resumen de costos de una compra no exigía ver costos.

### Removed

- Reporte "Ventas por fecha" (`/api/reports/sales-by-date/`): lo reemplaza
  "Resumen de ventas".
- Migración vacía que estaba en el frontend (punto 11).

### Pending

- Probar en la máquina Windows, con el `.exe` nuevo, el menú LICS y
  "Imprimir": lista en `docs/windows-production-checklist.md`, sección
  "Menú LICS de la aplicación de escritorio".
- "Actualizar aplicación" sigue sin probarse de punta a punta con hardware
  real; esta versión es la ocasión de hacerlo.
- El código legacy de los productos migrados sigue dentro de la descripción
  ("Código legacy: X"); no se pasó al código propio, por decisión del
  cliente.

---

## [2.3.0] - 2026-09-12

> Esta sección cierra también lo que se construyó como `2.2.0`, que nunca
> tuvo entrada propia en este archivo: `VERSION` llegó a decir `2.2.0` y
> se generó `release/lics-2.2.0-linux-amd64/`, pero el changelog saltaba
> de `2.1.0` a "No liberado". En vez de inventar una sección `2.2.0`
> retroactiva, todo ese contenido queda acá bajo `2.3.0`, que es la
> versión que efectivamente se libera.

### Added

- **Agrupación de productos equivalentes del legacy bajo un mismo código
  universal.** `REFPIE_03` (INVEN03) no era, como se creía en el cierre
  de la migración DBF, un campo sin uso operativo: codifica una relación
  real de equivalencia entre filas del catálogo que son la misma pieza
  física comprada a distinto proveedor. Nuevo comando
  `apps/legacy_migration/management/commands/migrate_legacy_equivalences.py`
  que agrupa los conjuntos equivalentes usando el mecanismo que el
  modelo ya tenía construido
  y vacío desde la migración `0023`: `standard_code` compartido +
  `variant_kind` (§3.6 de `data-model.md`). **No crea ni borra
  productos, y no toca precios, costos, stock, movimientos ni
  ubicaciones**; solo reescribe `standard_code`, `variant_kind` y
  `description` de filas que ya existen. Cada producto deja constancia
  en `description` de bajo qué código universal quedó, cuál era su
  código legacy propio (que sigue siendo buscable) y, cuando aporta
  algo, una nota de ubicación. Los 124 productos que quedaron en `SINUB`
  con un equivalente sí ubicado reciben la pista de dónde ir a
  buscarlos. Idempotente y reversible con `--rollback` sin guardar
  estado nuevo, porque la traza ya vive en `LegacyRecordMap`. **Solo se
  aplican los grupos de 2 miembros** (`--max-group-size`, default 2):
  los de 3 o más se forman por encadenamiento y en los datos reales unen
  piezas distintas (un rodillo suelto con un juego de rodillos, una punta
  con una válvula), así que se reportan y se excluyen. Además, **el valor
  crudo de `REFPIE_03` se guarda en `description` de todo producto que lo
  tenga, agrupe o no**, para no perder ese dato del legacy. Con el export
  que tiene producción: 333 grupos aplicables (666 productos), 63 grupos
  excluidos, 1.118 productos que solo reciben la referencia, 1.784
  productos actualizados en total. Detalle completo, incluidas las tres
  trampas del algoritmo, en `docs/dbf-migration-closure.md`, sección
  "Etapa posterior".
- **Requiere actualizar la aplicación instalada antes de correrse en
  producción**: el backend productivo corre desde la imagen, sin montar
  el código, así que el comando no existe en el contenedor hasta que se
  instala una versión que lo incluya. No hace falta un `.exe` nuevo:
  alcanza con copiar el release a `C:\lics-dev\` y usar el menú
  **LICS > Actualizar aplicación (Django/Next)…**.
- `scripts/migrate-legacy-equivalences.sh`: corre esa migración en
  producción en un solo comando. No necesita los `.DBF` ni ninguna ruta
  (lee el staging de la base). Verifica primero, **sale sin crear
  respaldo si no hay nada pendiente**, pide confirmación explícita,
  respalda con `backup.sh manual` antes de escribir una sola fila,
  aplica y vuelve a verificar exigiendo 0 pendientes. Deja log con
  timestamp en `logs/`. `--rollback` hace lo mismo al revés.
- `docs/development.md`, sección 10: cómo apuntar los scripts de
  `scripts/` al stack de desarrollo (`LICS_COMPOSE_FILE` /
  `LICS_ENV_FILE`) y por qué sin eso fallan con `Estado: missing`.
- `infra/windows/electron/resources/windows/Reiniciar-LICS.bat`: acceso
  directo para el personal del taller que relanza las dos tareas programadas
  de LICS y verifica el resultado, pensado para usarse sin conocimiento
  técnico y sin permisos de administrador. Reintenta `healthcheck.sh` cada 10
  segundos hasta 2 minutos, muestra el estado final y, si falla, pide una
  foto de la ventana e indica explícitamente que no se reinstale LICS. Se
  instala solo (está dentro de `resources/windows`, que `extraResources` ya
  copia entero); el acceso directo en el escritorio se crea a mano una vez
  por máquina. Ver `docs/troubleshooting.md`, sección "Windows: el acceso
  directo Reiniciar LICS".

### Changed

- **`ProductSerializer` ya no impide cambiar la ubicación de un producto
  con variantes.** La regla anterior rechazaba cualquier cambio con
  "todas deben permanecer en la misma ubicación". Se quitó por dos
  razones: es falsa en este negocio (111 familias de equivalentes del
  cliente están repartidas en estantes distintos) y producía un bloqueo
  mutuo — para mudar una familia unificada había que mover al primero, y
  mover al primero siempre fallaba, así que una familia de variantes no
  se podía reubicar nunca. El bug ya existía; casi no se notaba porque
  casi no había familias. Compartir ubicación queda como valor por
  defecto de `add-variant`, no como restricción. Sin este cambio, los
  100 productos en `SINUB` a los que la migración les escribe "su
  equivalente está en G102, candidato a ubicar ahí" no habrían podido
  moverse ahí desde el sistema. El docstring de `VariantKind` y el test
  correspondiente se actualizaron.

### Validated

- Migración de equivalencias ejercitada de punta a punta contra los datos
  reales del cliente (12/09/2026): suite completa del proyecto en verde,
  más corridas del comando y del script demostrando idempotencia (la
  segunda corrida reporta 0 productos pendientes), rollback exacto (el
  estado vuelve byte a byte al inicial), rollback idempotente, y que una
  segunda corrida no crea respaldo.

### Fixed

- **El instalador de Windows no podía instalarse en una máquina limpia.**
  Habilitar las características `Microsoft-Windows-Subsystem-Linux` y
  `VirtualMachinePlatform` no instala WSL2: si el paquete del runtime nunca
  se instaló, `wsl.exe` queda como un stub que solo entiende
  `--install`/`--status`/`--help` e imprime la ayuda ante cualquier otro
  comando, `--import` incluido. `install-wsl-distro.ps1` daba por hecho que
  después del reinicio `--import` iba a existir, así que moría con "Hubo un
  problema configurando WSL2 (código 1)" sin explicar nada. Detectado en la
  primera instalación real en la máquina del cliente (11/09/2026); la
  validación de agosto no lo había encontrado porque esa Windows ya tenía
  WSL instalado de antes. Ahora el script detecta el runtime faltante y lo
  instala él mismo desde el MSI oficial de Microsoft con `msiexec /qn`, sin
  internet, y sale con código 2 (el que el hook de NSIS ya traducía a
  "reinicie y vuelva a abrir el instalador") si Windows pide reinicio.
- **La detección de la distro existente siempre fallaba.** `wsl.exe` emite
  UTF-16LE y Windows PowerShell 5.1 (el que usa el hook de NSIS) lo lee como
  ANSI, dejando un byte nulo entre cada caracter. El `-notcontains` sobre
  `wsl -l -q` daba siempre verdadero, así que reintentar una instalación
  intentaba reimportar una distro ya existente y fallaba con código 1. Nuevo
  helper `Get-WslText` filtra esos bytes nulos y además aísla
  `$ErrorActionPreference`, porque con `Stop` activo un `2>&1` sobre un
  comando nativo lanza `NativeCommandError` apenas `wsl.exe` escribe a
  stderr, justo en los casos que se quieren capturar.
- Los errores de `install-wsl-distro.ps1` ahora incluyen la salida real de
  `wsl.exe`, no solo el código de salida. Diagnosticar el problema de arriba
  llevó tres rondas precisamente porque el mensaje original no decía nada.

### Changed

- `.github/workflows/build-windows-installer.yml` copia
  `wsl.*.x64.msi` desde `C:\lics-build` al checkout en cada corrida, igual
  que ya hacía con la imagen dorada, y falla antes de compilar si no hay
  exactamente uno.
- El MSI del runtime queda fuera de git (`.gitignore`), igual que el `.tar`.
- Documentación: `infra/windows/README.md` gana la sección "El runtime de
  WSL2 también va adentro del `.exe`"; `docs/troubleshooting.md` gana
  "Windows: la instalación del .exe falla con código 1";
  `docs/guia-despliegue-produccion.md` y
  `docs/windows-production-checklist.md` reflejan el requisito y el
  procedimiento de rescate manual.

### Validated

- Instalación completa en la primera máquina de producción real
  (Windows 11, 11-12/09/2026): runtime de WSL2 instalado desde el MSI
  offline, distro `lics-wsl` importada, tareas programadas registradas y
  arranque automático confirmado tras reiniciar la máquina e iniciar sesión
  sin intervención manual.

### Pending

- La rama que instala el MSI solo pudo probarse con el runtime ya presente
  (toma el camino del `else`). Falta ejercitarla de punta a punta en una
  Windows 11 limpia, idealmente una VM, antes de considerarla validada.
- `C:\lics-build\wsl.<version>.x64.msi` tiene que estar presente en la
  máquina de build o el próximo `npm run dist` falla a propósito.

---

## [2.1.0] - 2026-09-09

### Added

- Cimientos visuales y sistema de diseño del frontend.
- Cliente API tipado con manejo centralizado de errores.
- Autenticación: login, sesión y cierre de sesión desde la interfaz.
- Pantalla administrativa de estado del sistema.
- Estructura común de navegación de la aplicación (`AppShell`).
- Módulo de productos: listado, detalle, creación, edición, referencias equivalentes, historial de movimientos de stock y generación de etiquetas PDF.
- Módulo de ubicaciones: listado, creación y edición.
- Búsqueda universal desde la interfaz, con atajo de teclado.
- Módulo de proveedores: listado, detalle, creación, edición y gestión de productos asociados.
- Módulo de compras: listado con filtros (búsqueda, proveedor, estado, moneda, fecha, activo/inactivo), detalle, creación, edición de borrador, líneas de compra, confirmación y anulación con motivo obligatorio.
- Módulo de costos de importación: categorías con filtros, costos por compra con tipo de cambio propio, resumen de costos con desglose de precio sugerido por producto, aplicación de costos a productos e histórico append-only con equivalente en colones.
- Módulo de ventas: listado con filtros (búsqueda por cliente, cliente, estado, moneda, fecha, activo/inactivo), detalle, creación, edición de borrador, líneas de venta con referencia de precio sugerido desde el histórico de costos y validación de stock disponible, confirmación y anulación con motivo obligatorio.
- Módulo de clientes: listado con filtros (búsqueda, tipo, activo/inactivo), detalle con inyectores y ventas relacionadas, creación y edición.
- Módulo de inyectores y servicios: inyectores (listado, detalle, creación, edición) y bandeja operativa de servicios de inyector (recepción, inicio, marcar listo, entrega y anulación), con datos técnicos editables mientras el servicio está abierto y gestión de accesorios utilizados con catálogo creado en línea.
- Módulo de conteos físicos: listado con filtros (búsqueda por referencia, estado, rango de fechas, activo/inactivo), creación, captura rápida de líneas (búsqueda de producto, cantidad, avance con `Enter`, prevención de duplicados), diferencia visible contra el stock actual del sistema, edición y eliminación de líneas mientras el conteo está en borrador, aprobación (genera automáticamente movimientos de ajuste de inventario por cada diferencia) y anulación (acción nueva en el backend; antes solo existía aprobar y el estado `CANCELLED` no era alcanzable desde la API).
- Módulo de movimientos de inventario: `StockMovementViewSet` ya no exige `product` (antes era obligatorio) y ahora acepta filtros opcionales por ubicación, tipo, dirección, rango de fechas, compra, venta y conteo físico, con ordenamiento configurable; `StockMovement` gana una FK opcional a `InventoryCount` para vincular cada ajuste generado por un conteo físico con el conteo que lo originó. Pantalla `/inventory/movements`: listado general paginado con esos mismos filtros y modo kardex automático (saldo corriente) al filtrar por un solo producto; cada movimiento enlaza a su origen (compra, venta o conteo físico).
- Módulo de reportes: nuevo reporte de comparación de precios por proveedor (`GET /api/reports/product-supplier-prices/?product=<id>`), con historial expandible de compras individuales por proveedor para detectar cambios de precio del mismo proveedor a lo largo del tiempo; nuevo reporte de clientes con más ventas (`GET /api/reports/top-customers/`). Galería `/reports` (mismo estilo visual que `/dashboard`) con los 8 reportes operativos (bajo mínimo, stock por ubicación, movimientos, compras por proveedor, comparación de precios por proveedor, ventas por fecha, productos más vendidos, clientes con más ventas), y una única entrada "Reportes" en el menú lateral en vez de una por reporte — el reporte de stock por ubicación, antes accesible solo por URL directa, ahora se alcanza también desde ahí. Botón "Volver" agregado a las 8 pantallas de reporte.
- `infra/systemd/lics-watchdog.service` y `lics-watchdog.timer`, instalados por `scripts/install-watchdog-timer.sh`: corren `start.sh` cada 2 minutos dentro de la distro para reconciliar cualquier servicio productivo (típicamente `nginx`) que haya quedado caído tras un reinicio inesperado del daemon de Docker. Ver `infra/windows/README.md` (sección "Problema conocido") para el detalle de la investigación.
- `infra/windows/wsl/cut-release.ps1`: un solo comando en la Windows que detecta la carpeta de release offline más nueva en `C:\lics-dev\`, reconstruye la imagen dorada y dispara el workflow de Actions (`gh workflow run`, si está disponible GitHub CLI).
- Target `make release` como atajo de `scripts/build-offline-release.sh`.
- Validación en Windows 11 real de la app de escritorio (`infra/windows/`): imagen dorada, instalador `.exe` vía runner self-hosted de GitHub Actions, instalación, primera sesión y uso real.
- Tarea programada "LICS - Mantener sesion WSL activa" en `register-scheduled-task.ps1`: mantiene un proceso `wsl.exe` conectado a la distro de forma indefinida para evitar que WSL2 la apague por quedarse sin clientes (causa raíz real de las caídas intermitentes de conexión — ver Fixed).
- `create_initial_admin()` en `provision-golden-image.sh`: crea automáticamente un usuario `admin` con contraseña aleatoria (`openssl rand -base64 24`) al construir la imagen dorada, en vez de requerir `createsuperuser` manual tras cada instalación. La contraseña queda en `/opt/lics/ADMIN_CREDENTIALS_INICIALES.txt` (permisos 600, solo root) con instrucciones de cambiarla de inmediato; si ese archivo ya existe no se genera otro admin. Todas las instalaciones hechas desde la misma imagen dorada comparten esa contraseña hasta que se cambie.
- Menú **LICS > Actualizar aplicación (Django/Next)…** en la app de escritorio: expone por primera vez `scripts/update.sh` (ya existía, nunca se había conectado a Windows) desde una instalación existente, con confirmación explícita antes de correr. Nuevo `infra/windows/electron/resources/windows/update-application.sh` corre dentro de la distro `lics-wsl` ya viva: detecta el release offline más nuevo en `C:\lics-dev\` (mismo criterio que `cut-release.ps1`), lo copia a un directorio nativo de WSL y llama a `update.sh` sin modificarlo (checksums, respaldo obligatorio, migraciones, healthcheck, conserva la versión anterior completa). Resuelve una limitación real: reinstalar el `.exe` sobre una máquina que ya tiene LICS **no** actualiza el backend/frontend, porque `install-wsl-distro.ps1` se salta la reimportación del `.tar` si la distro ya existe (para no perder datos) — este mecanismo corre en runtime dentro de la distro, no depende de reimportar nada, así que sí llega a instalaciones existentes con solo un `.exe` nuevo. `lib/backend.js` gana `updateApplication()`/`runScriptFileInDistro()`/`spawnInDistro()` (refactor del spawn compartido con `runInDistro()`, sin cambiar su comportamiento).
- Backlog de la visita al cliente (2026-09, 20 puntos, ver `docs/backlog-cliente-2026-09.md`): completado en su totalidad salvo el punto §5 (sin contenido concreto todavía, pendiente de que el cliente identifique qué le molesta específicamente del proceso de clientes/servicios). Incluye, entre otros ya reflejados en entradas propias más abajo, cierre de caja semanal, proforma y facturas internas, precio de servicio con sugerencia de accesorios, y el rediseño de "referencia" (variantes de producto).
- §2.2/§2.3: proforma (`POST /api/documents/proforma/`) y factura interna descargable tanto para ventas confirmadas (`GET /api/documents/sales/{id}/invoice/`) como para servicios entregados (`GET /api/documents/services/{id}/invoice/`) — comprobantes internos para el cliente, **no** facturas electrónicas de Hacienda (confirmado explícitamente con el dueño del proyecto). La factura de servicio usa un solo renglón por el precio total (incluye accesorios) más una lista informativa de accesorios sin precio aparte, para no duplicar el total. Estilo visual con los colores de marca de la app, reutilizando y refactorizando en helpers compartidos (`apps/documents/pdf.py`) el dibujo que ya usaba la proforma.
- §2.3: cierre de caja semanal (sábado a viernes, cierre los viernes) — nueva app `apps.cash`, con vista previa (`GET /api/cash/closings/preview/`) que calcula el total esperado sin persistirlo y creación con total congelado (`expected_total`) que nunca se recalcula después. Permisos `view_cash`/`add_cash` asignados solo al rol ADMIN por ahora, por decisión explícita del cliente ("déjalo solo admin mejor por el momento").
- §1.2/§1.4: el precio de un servicio de inyector ahora sugiere automáticamente el precio del tipo de servicio más el precio de los accesorios (productos reales de inventario) usados en ese servicio, manteniéndose totalmente editable — un valor manual siempre tiene prioridad sobre la sugerencia. Nueva tarjeta resumen en el detalle del servicio mostrando el precio total cobrado.
- **§3.6 — rediseño completo de "referencia": productos genéricos vs. originales.** El cambio de mayor riesgo y alcance del backlog. `ProductReference` (tabla puramente descriptiva, sin precio ni stock propio) se retira por completo, reemplazada por variantes reales: `Product.standard_code` deja de ser único, así que un original y su equivalente genérico (o cualquier otra variante) son ahora filas `Product` independientes que comparten el mismo código estándar y la misma ubicación, cada una con su propio precio y stock. Nuevo campo `Product.variant_kind` (Original/Genérico/Otro). Las variantes solo pueden crearse mediante una acción guiada nueva (`POST /api/inventory/products/{id}/add-variant/`, hereda código y ubicación del producto padre, no se pueden sobreescribir) — el formulario normal de creación de productos sigue rechazando códigos duplicados exactamente igual que antes, así que nunca se crea una variante por accidente. Nueva validación: no se puede cambiar la ubicación de un producto si tiene variantes hermanas (todas deben permanecer juntas). La búsqueda universal por código ahora muestra automáticamente todas las variantes de un mismo código, sin desarrollo adicional. Migración de datos: las filas de `ProductReference` existentes se convierten en productos reales (`variant_kind=GENERIC`, mismo código/ubicación que su padre, sin precio ni stock porque nunca existieron en el modelo anterior).
- Búsqueda universal (`GET /api/search/`) ampliada de verdad: productos ahora se encuentran también por nombre y descripción (antes solo por código), clientes también por identificación y teléfono (antes solo por nombre), y se agregaron dos categorías completas que no existían — ventas (por nombre de cliente) y servicios de inyector (por número de inyector o nombre de cliente) — usando exactamente el mismo criterio de búsqueda que ya tenía la pantalla dedicada de cada entidad.
- Pantalla de inicio (`/dashboard`) reconstruida de cero como resumen de pendientes accionables, no de métricas decorativas: nuevo `GET /api/dashboard/summary/` con productos bajo mínimo (lista real, no solo un número), servicios listos para entregar (con cliente e inyector, para poder llamarlo), ventas y compras en borrador sin terminar, y un aviso de cierre de caja pendiente (si la última semana ya terminada todavía no tiene cierre, con enlace directo para crearlo). Cada sección se muestra solo si el usuario tiene el permiso del módulo correspondiente.
- "Vistos recientemente" en el dashboard: registro 100% del lado del navegador (`localStorage`, sin backend nuevo) de los últimos productos, ubicaciones, proveedores, compras, ventas, clientes, inyectores, servicios y cierres de caja que el usuario abrió, con enlace directo de vuelta a cada uno.
- Cierre de caja: el total esperado y el desglose ahora cubren los 4 métodos de pago (efectivo, tarjeta, transferencia, otro), no solo efectivo — el negocio concilia efectivo contado + vouchers del datafono + comprobantes de transferencia contra el sistema, así que hacía falta ver los cuatro. El desglose por método queda guardado de forma permanente en cada cierre (no solo en la vista previa), y sigue existiendo un único campo de "total contado" para el conteo físico, sin cambios en esa parte del flujo.
- `docs/dbf-migration-kickoff-prompt.md`: prompt autocontenido para arrancar la migración legacy DBF en un chat nuevo, una vez que ya se cuenta con archivos reales o muestras representativas del cliente — referencia las reglas de esta sesión, el diseño conceptual ya documentado en `docs/data-model.md` y los pasos previos obligatorios (inspeccionar la estructura real de los archivos antes de diseñar el mapeo).

### Changed

- `docs/roadmap.md`, `README.md`, `docs/index.md`, `docs/frontend-audit.md` y `docs/frontend-roadmap.md` actualizados para reflejar el estado real del proyecto — varios se contradecían entre su propio resumen y el detalle de las fases (por ejemplo, `roadmap.md` decía en un lado que compras/ventas/clientes/inyectores/reportes ya estaban implementados y, más abajo, los seguía listando como "Pendiente"; "Fase 11: caja" decía "pendiente de requerimientos" cuando el cierre de caja ya estaba hecho). Quedaron documentados también, por primera vez, los riesgos reales pendientes de la app de escritorio Windows (endurecimiento de tareas programadas y "Actualizar aplicación" sin validar con uso real extendido) y los dos huecos de UI reales encontrados en esta revisión (búsqueda universal limitada, dashboard puramente decorativo) antes de corregirlos.
- Universal search (`GET /api/search/`) ya no expone la categoría `product_references` (retirada junto con el modelo `ProductReference`, ver §3.6).

### Fixed

- `register-scheduled-task.ps1`: `New-ScheduledTaskPrincipal -GroupId 'BUILTIN\Users'` fallaba con `IdentityNotMappedException` ("No se efectuó ninguna asignación entre los nombres de cuenta y los identificadores de seguridad") en cualquier Windows con idioma distinto al inglés, porque la traducción de nombre a SID es literal y no reconoce el nombre localizado del grupo (p. ej. "Usuarios" en español); reemplazado por el SID fijo `S-1-5-32-545` (BUILTIN\Users), independiente del idioma del sistema. Confirmado en instalación real en Windows en español.
- Validación de nombre de proveedor duplicado: ahora detecta coincidencias sin distinguir mayúsculas de minúsculas antes de llegar a la base de datos, evitando un error 500 no controlado.
- Cálculo de costos de importación en moneda distinta a la de la compra: ahora convierte correctamente usando el tipo de cambio propio de cada costo (siempre expresado en colones por dólar), en vez de sumar montos de monedas distintas como si valieran lo mismo.
- Columna "Calculado" del histórico de costos: mostraba la fecha ISO sin formatear.
- Validación de identificación duplicada de clientes: antes solo se aplicaba al crear un cliente; ahora también se aplica al editar, evitando que dos clientes queden con la misma identificación.
- Validación de número de inyector duplicado por cliente: antes solo se aplicaba al crear; editar un inyector hacia un número ya usado por el mismo cliente producía un error 500 no controlado en vez de un error de validación.
- El detalle de producto mostraba "Sin documento asociado" en ajustes generados por un conteo físico aprobado; ahora reconoce el conteo como origen.
- `build-golden-image.ps1`: el chequeo de virtualización (`Win32_Processor.VirtualizationFirmwareEnabled`) daba falso negativo en hardware real y bloqueaba la instalación aun con la BIOS/UEFI bien configurada; ahora es una advertencia, no un bloqueo — el chequeo real y definitivo es el intento de arranque de WSL2.
- `build-golden-image.ps1`: una descarga de rootfs interrumpida dejaba un archivo corrupto que el script daba por válido solo por existir; ahora se valida con `tar -tzf` (la misma herramienta que usa WSL internamente) y se reintenta la descarga si falla.
- `build-golden-image.ps1`: el script fallaba con un error de parseo de PowerShell ("Falta la cadena en el terminador") únicamente en Windows PowerShell 5.1 real, nunca en el entorno de desarrollo — causado por caracteres acentuados sin BOM UTF-8, que 5.1 decodifica mal con la codepage ANSI del sistema. Reescrito sin caracteres no-ASCII y guardado con BOM.
- `provision-golden-image.sh`: `install_docker_engine()` daba por instalado Docker Engine con solo `command -v docker`, lo cual encontraba un stub de Docker Desktop (si estaba instalado en la Windows) sin que hubiera Docker Engine real dentro de la distro; ahora exige además `dpkg -s docker-ce`.
- `build-golden-image.ps1`: aísla el `PATH` de Windows dentro de la distro (`[interop] appendWindowsPath=false` en `wsl.conf`) para que binarios del lado Windows no se filtren dentro de WSL2.
- `wsl-pro.service` (agente de Ubuntu Pro, no usado por LICS) entraba en crash-loop constante por un problema de interop tras aislar el `PATH`; se enmascara por defecto en `provision-golden-image.sh`.
- Workflow `build-windows-installer.yml`: usaba `shell: pwsh`, pero el runner self-hosted solo tiene Windows PowerShell 5.1 instalado (no PowerShell 7); cambiado a `shell: powershell`.
- Workflow `build-windows-installer.yml`: el checkout del runner es una carpeta de trabajo aislada, distinta de cualquier clon manual en la máquina, y el `.tar` de la imagen dorada está en `.gitignore` a propósito (pesa varios GB); se agregó un paso que lo copia desde `C:\lics-build\` en cada corrida.
- `npm run dist` (electron-builder) fallaba al extraer `winCodeSign` por falta de privilegio para crear symlinks (paquete trae `.dylib` de macOS aunque el build sea solo para Windows); resuelto activando el Modo de Desarrollador de Windows, no con una variable de entorno.
- Exclusión de Windows Defender faltante sobre el directorio de la distro (`C:\ProgramData\LICS\wsl`, con el `.vhdx`); el escaneo en tiempo real podía frenar el I/O. `install-wsl-distro.ps1` y `build-golden-image.ps1` la agregan automáticamente ahora. Buena práctica, pero investigación posterior confirmó que no era la causa raíz de las caídas intermitentes (ver el siguiente punto).
- **Causa raíz confirmada y resuelta de las caídas intermitentes de conexión** (ver `infra/windows/README.md`, sección "Problema conocido"): WSL2 apagaba la distro `lics-wsl` completa (todo `systemd`, no solo Docker) segundos después de terminar de arrancar, cuando no quedaba ningún proceso `wsl.exe` conectado como cliente — la única tarea programada que arrancaba la distro corría `start.sh` y terminaba en cuanto ese script terminaba, sin dejar ningún cliente conectado detrás. `systemd=true` en `wsl.conf` (correctamente configurado) no fue suficiente por sí solo en esta versión de WSL2. Confirmado con `journalctl` acotado al segundo exacto: apagado limpio de toda la distro, siempre 2 segundos después de terminar de arrancar. `register-scheduled-task.ps1` ahora registra una segunda tarea programada ("LICS - Mantener sesion WSL activa") que mantiene un `wsl.exe -d lics-wsl -- sleep infinity` corriendo de forma indefinida. Confirmado resuelto con uso real extendido tras aplicar el fix.
- Bug de foco de Electron en Windows: tras un rato de uso (o tras alt-tab, un diálogo nativo, minimizar/restaurar), los campos de texto dejaban de responder a clics aunque la ventana se veía enfocada — la ventana recuperaba el foco del sistema operativo sin que el `webContents` (el contenido web) recuperara el foco con ella. Por eso abrir y cerrar "Ver estado" "arreglaba" el síntoma: cualquier diálogo nativo forzaba el refoco. `main.js` ahora fuerza `win.webContents.focus()` cada vez que la ventana gana foco, en vez de depender de que el usuario note el síntoma y abra un diálogo.
- **Reaparición del bug de foco de Electron (el fix anterior no alcanzaba) — mitigación adicional, no resuelto de raíz**: el síntoma volvió a aparecer en uso real pese al fix de `win.on('focus', ...)`. Confirmado contra `electron/electron#20464` (cerrado por los mantenedores de Electron como "not planned") que el desenfoque puede ocurrir sin un ciclo real de blur/focus a nivel de SO, así que un handler que solo escucha `'focus'` no cubre todos los casos — es un bug real de Electron/Chromium en Windows, no algo resoluble por completo desde el código de la app. `main.js` ahora suma un chequeo periódico (cada 1.5s, gated en `win.isFocused() && !win.webContents.isFocused()` para nunca robarle el foco a otra aplicación como Word/Excel) que fuerza el refoco cuando detecta el desenfoque. Ver `infra/windows/README.md`, sección "Problema conocido: cuadros de texto dejan de responder tras un rato".
- **`register-scheduled-task.ps1`: "LICS - Iniciar backend" seguía mostrando una ventana (minimizada, en negro, inutilizable) al iniciar sesión, pese a tener el mismo wrapper `Start-Process -WindowStyle Hidden` que "LICS - Mantener sesion WSL activa" (esa sí quedó confirmada invisible)**. Causa real: `-WindowStyle Hidden` en `Start-Process` oculta la ventana después de creada, no impide que se cree; para un proceso sin salida (`sleep infinity`) esa ventana no se nota, pero para `start.sh` (con salida real durante segundos o minutos) sí queda visible el tiempo suficiente. Reemplazado por `System.Diagnostics.Process` con `CreateNoWindow=$true`/`UseShellExecute=$false`, que evita la creación de la ventana desde el nivel de `CreateProcess`, no un ocultamiento posterior — mecanismo distinto y más confiable para procesos de consola con salida real. Aplicado a las dos tareas.
- `provision-golden-image.sh`: `install_application()` se saltaba por completo la sincronización de la app si `/opt/lics` ya existía; reconstruir la imagen dorada sobre una distro `lics-build` ya aprovisionada no recogía una versión nueva de la app. Ahora siempre resincroniza (`cp -a` del release sobre `/opt/lics`); es seguro porque `.env.prod` no forma parte del payload del release y nunca se sobreescribe.
- `wait_for_all_services()` en `scripts/lib/common.sh`: le daba a cada uno de los 4 servicios (postgres/backend/frontend/nginx) el timeout completo por separado en vez de un presupuesto compartido, así que el peor caso real era timeout × 4 (720s con el default de 180s) — supera el `TimeoutStartSec=300` de `lics.service`, que mata el script a mitad de camino sin que el propio script llegue a loguear su error (SIGTERM/SIGKILL de systemd, no una falla de comando que un `trap ERR` pueda capturar). Ahora comparte un presupuesto total entre los 4 servicios, acotado con margen real contra `TimeoutStartSec`.
- **Endurecimiento de la tarea "Mantener sesion WSL activa" (reaparición del bug de caídas intermitentes tras varios días funcionando bien)**: el fix original (ver el punto de más arriba) reapareció porque `-Hidden` en `New-ScheduledTaskSettingsSet` no oculta la ventana del proceso lanzado, solo oculta la tarea de la lista del Programador de Tareas (confirmado contra la documentación oficial de Microsoft). `wsl.exe -d lics-wsl -- sleep infinity` corría con una ventana de consola real, visible e indistinguible de cualquier otra terminal — cerrarla por error (`LastTaskResult 0xC000013A`, `STATUS_CONTROL_C_EXIT`) mataba el proceso y reproducía el apagado de la distro. `register-scheduled-task.ps1` ahora lanza ambas tareas envueltas en `powershell.exe -WindowStyle Hidden` + `Start-Process ... -WindowStyle Hidden`, sin ninguna ventana que se pueda cerrar por accidente, y la tarea de mantener sesión suma un bucle de reintento propio además del `RestartCount` de Task Scheduler.
- Un servicio de inyector podía marcarse como entregado sin tener precio definido. Como `SUM()` en SQL ignora silenciosamente los valores `NULL`, ese servicio desaparecía sin ningún aviso del total del cierre de caja en vez de dar error. `deliver_service()` ahora exige precio antes de permitir la entrega, y el botón "Entregar" queda deshabilitado en la interfaz mientras el servicio no tenga precio.
- **Cierre de caja: solo se estaba sumando lo pagado en efectivo, ignorando por completo tarjeta y transferencia** — un problema de diseño real detectado al validar con el dueño del proyecto cómo concilia caja realmente el negocio (efectivo + vouchers + comprobantes, todo junto contra el sistema), no una regresión de código. Corregido junto con el desglose por método (ver Added).
- Búsqueda universal: hueco documentado desde antes de construir el frontend (`docs/frontend-audit.md`) y nunca cerrado — productos solo se encontraban por código, clientes solo por nombre, sin cobertura de ventas ni servicios de inyector. Corregido (ver Added).
- Pantalla de inicio (`/dashboard`): en su primera versión seguía siendo prácticamente decorativa (conteos pasivos y "accesos rápidos" que solo duplicaban el menú lateral) pese a construirse en esta misma sesión — el propio objetivo original de esta pantalla ("debe mostrar información útil, no métricas decorativas") ya estaba documentado desde antes de empezar el frontend. Reconstruida como resumen de pendientes accionables (ver Added).
- `apps/core/tests.py`: dos tests desactualizados desde que §2.2 agregó `add_documents` y §2.3 agregó `view_cash`/`add_cash` (nadie había vuelto a correr la suite completa de `apps.core` desde entonces) — esperaban que el módulo `documents` siguiera siendo de solo lectura y que hubiera exactamente 34 permisos de módulo en total, cuando ya eran 37 y `documents` sí podía escribir (proforma/facturas). Corregidos para reflejar el estado real, con un test nuevo dedicado a la forma exacta de los permisos de `documents` (tiene `add_documents` pero no `change_`/`cancel_documents`, porque no existe la noción de "editar" o "cancelar" un documento ya generado).
- Al construir el resumen de caja del dashboard casi se reutiliza el formateador de fecha existente (pensado para fechas con hora completa) para campos de solo fecha (`sale_date`, `purchase_date`, `cash_pending_week_start`); ese formateador interpreta una fecha `YYYY-MM-DD` como medianoche UTC, lo que la corre un día hacia atrás al mostrarla en la zona horaria de Costa Rica, además de agregar una hora sin sentido. Detectado antes de mostrárselo al usuario; se usó el mismo patrón de formateo de solo-fecha que ya existía en la pantalla de búsqueda.

### Pending

- Validación con usuarios reales.
- Validación con datos reales.
- Validación final en Linux Mint XFCE o Ubuntu Desktop gráfico.
- Validación completa del modo kiosco en el equipo objetivo.
- Hardening final de SSH y firewall.
- Copia externa de respaldos a USB o disco externo.
- Migración legacy DBF — ya se cuenta con archivos reales/muestras del cliente (ver `docs/dbf-migration-kickoff-prompt.md` para arrancarla en un chat nuevo); todavía no se ha ejecutado.
- Documentos PDF adicionales más allá de proforma y facturas internas (catálogo interno, reportes en PDF, boletas de recepción/entrega de inyector) — solo si el negocio los pide de verdad, no por suposición.
- Manuales de usuario y técnico, capacitación y plan de soporte formal.
- Punto §5 del backlog de la visita al cliente: sigue sin contenido concreto, pendiente de que el cliente identifique qué le molesta específicamente del proceso de clientes/servicios.
- `install_docker_engine()` en `provision-golden-image.sh` sigue omitiendo la reinstalación si Docker Engine ya está presente (a diferencia de `install_application()`, que ya se corrigió); no suele importar en la práctica porque la versión de Docker Engine no cambia entre releases de la app, pero queda documentado.
- Reemplazar `infra/windows/electron/build/icon.ico` (placeholder) por el logo real.
- Evaluar certificado de firma de código si SmartScreen se vuelve un problema para usuarios finales no técnicos.
- No hay puente automático de archivos entre la máquina de build y la Windows; la transferencia del release sigue siendo manual (USB, red).
- Validar contra hardware real (uso extendido, sin que nadie cierre nada) el endurecimiento de la tarea "Mantener sesion WSL activa" con ventanas realmente ocultas; solo probado por revisión de código y contra la documentación oficial hasta ahora.
- Validar contra hardware real el menú "Actualizar aplicación (Django/Next)"; ver `docs/windows-desktop-stage-closure.md`, §10.2.
- El bug de foco de Electron en Windows (`electron/electron#20464`) es upstream y está cerrado como "not planned" por Electron — la segunda capa de mitigación (chequeo periódico) reduce la frecuencia del síntoma pero no lo elimina con garantía. Pendiente confirmar con uso real si el síntoma reaparece incluso con esta segunda capa; si vuelve a pasar, no asumir automáticamente que el código está mal, es el límite conocido del framework en Windows.
- Validar contra hardware real (uso extendido, arranque en frío) que "LICS - Iniciar backend" ya no muestra ninguna ventana con `CreateNoWindow`; el diagnóstico y el fix se hicieron sobre reportes reales, pero el mecanismo nuevo todavía no tuvo su propia validación de reinicio limpio.

---

## [2.0.0] - 2026-08-26

### Changed

- El número de versión saltó directamente de `0.2.0-alpha` a `2.0.0`, sin pasar por un incremento normal (0.3.0, 1.0.0, etc.), por decisión explícita: antes de fijar este esquema de versión ya se había generado y distribuido un instalador `.exe` de prueba bajo un número de versión anterior (una serie de compilaciones internas que pasaron por `0.2.3-beta`, `0.3.0-beta`, `0.4.0-beta`, antes de revertir `VERSION` a `0.2.0-alpha`). El salto a `2.0.0` evita cualquier colisión o ambigüedad con ese número ya distribuido y deja esta versión reconocida sin duda como la más reciente. No hay lógica de comparación semántica de versiones en el código (`update-application.sh`, `cut-release.ps1` eligen el release más nuevo por fecha de modificación de carpeta, no por número de versión); el salto responde puramente a esta decisión de numeración, no a un requisito mecánico del sistema.

---

## [0.2.0-alpha] - 2026-07-14

### Added

- Backend base funcional.
- Autenticación con token.
- Login.
- Logout.
- Endpoint de usuario actual.
- Administración básica de usuarios.
- Roles base del sistema.
- Creación idempotente de roles base.
- Permisos por módulo.
- Usuario de solo lectura.
- Endpoint administrativo de estado del sistema.
- Dominio de inventario base.
- Ubicaciones físicas.
- Productos.
- Referencias o códigos alternos de producto.
- Proveedores.
- Referencias proveedor-producto.
- Compras.
- Líneas de compra.
- Confirmación de compras.
- Anulación de compras.
- Auditoría de confirmación y anulación de compras.
- Costos de importación.
- Categorías de costos de importación.
- Resumen calculado de costos por compra.
- Historial de costos append-only.
- Ventas.
- Líneas de venta.
- Confirmación de ventas.
- Anulación de ventas.
- Validación de stock suficiente antes de confirmar ventas.
- Reversa de stock al anular ventas confirmadas.
- Auditoría de confirmación y anulación de ventas.
- Clientes.
- Inyectores.
- Registros de servicio de inyectores.
- Accesorios de inyectores.
- Relación entre servicios y accesorios.
- Conteo físico de inventario.
- Aprobación de conteo físico.
- Ajustes auditables por diferencia de conteo.
- Búsqueda universal.
- Reportes JSON iniciales.
- Módulo inicial de documentos PDF.
- Generación de etiquetas PDF de productos.
- Códigos de barras reales Code128 en etiquetas PDF.
- Dependencia `reportlab`.
- Tests automatizados para módulos principales del backend.
- Documento de cierre de backend base.
- Índice general de documentación.

### Changed

- Se actualizó la versión del proyecto a `0.2.0-alpha`.
- Se actualizó el README para reflejar el estado real del proyecto.
- Se documentó el backend base como cerrado.
- Se actualizó el roadmap según el avance real.
- Se actualizó la lista de preparación para producción.
- Se actualizó la documentación de despliegue con el estado real de validación.
- Se marcó el cierre de infraestructura como documento histórico.
- Se actualizó la documentación del dominio de inventario con el estado de implementación.
- Se reorganizó la documentación principal con enlaces cruzados.
- Se reforzó la regla de no seguir agregando backend por suposición antes de validar con frontend y usuarios reales.

### Validated

- Django system check sin errores.
- Suite backend con 226 tests ejecutada correctamente.
- Generación de etiquetas PDF validada mediante tests.
- Códigos de barras reales Code128 agregados y cubiertos por pruebas funcionales.
- Documentación actualizada y versionada.
- Cambios subidos a `origin/main`.

### Pending

- Frontend operativo mínimo.
- Validación con flujos reales.
- Validación con usuarios reales.
- Validación con datos reales.
- Instalación limpia en Linux Mint XFCE o Ubuntu Desktop gráfico.
- Hardening final del sistema operativo.
- Copia externa de respaldos.
- Migración DBF legacy.
- Documentos PDF adicionales.
- Caja y procesos financieros si el negocio lo confirma.

---

## [0.1.0-alpha] - 2026-07-05

### Added

- Runtime productivo mediante Docker Compose.
- Imágenes productivas `linux/amd64`.
- PostgreSQL 17 con volumen persistente.
- Backend Django ejecutado mediante Gunicorn.
- Frontend Next.js en modo standalone.
- Proxy local Nginx.
- Healthchecks para PostgreSQL, backend, frontend y Nginx.
- Configuración productiva separada.
- Versionado central mediante archivo `VERSION`.
- Scripts de inicio, detención, reinicio, estado y healthcheck.
- Backup lógico PostgreSQL con metadatos y SHA-256.
- Verificación independiente de backups.
- Restauración de prueba en base temporal.
- Restauración productiva con backup preventivo y confirmación interactiva.
- Preflight para Linux x86_64.
- Generador de releases offline.
- Exportación de imágenes Docker amd64.
- Manifiesto y checksums para releases.
- Instalador offline inicial.

### Validated

- Persistencia después de reinicios.
- Detención idempotente.
- Recuperación de servicios.
- Detección de servicios caídos.
- Integridad de archivos estáticos.
- Detección de backups corruptos.
- Restauración en base temporal.
- Restauración productiva completa.
- Recuperación posterior a restore.
- Paquete offline sin secretos.
- Checksums completos del release.

### Pending

- Prueba del instalador en Linux x86_64 limpio.
- Servicio systemd.
- Chromium en modo kiosco.
- SSH y firewall.
- Backup automático.
- Actualizaciones offline.
- Rollback.
- Levantamiento de requerimientos.
- Autenticación, roles y configuración empresarial.
- Módulos de negocio.