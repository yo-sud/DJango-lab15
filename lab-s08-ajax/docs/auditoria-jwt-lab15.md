# Auditoría JWT y permisos Lab 15

## Resultados por requisito

| N.º | Hallazgo inicial | Corrección o prueba | Estado |
|---:|---|---|---|
| 1 | La semana 14 usaba tokens DRF permanentes y esquema `Token`. | Se añadió SimpleJWT; el cliente usa `Bearer` y el servidor valida JWT. | Corregido |
| 2 | No existía vencimiento del token. | Se fijó access de 5 minutos y refresh de 1 día, configurables por entorno. | Corregido |
| 3 | El ingreso devolvía un solo token y no tenía refresco. | Se declararon `/api/token/` y `/api/token/refresh/`; cliente REST HTTP local recibió `200` en ambos, obtuvo identidad y renovó. | Corregido y comprobado con usuarios temporales, sin usar credenciales de aula |
| 4 | La comprobación anterior enviaba `Authorization: Token`. | Cliente REST HTTP local: `/orders/` sin token `401` y con `Authorization: Bearer` `200`. | Corregido y comprobado |
| 5 | El permiso global permitía operaciones sin distinguir recursos. | Productos/categorías permiten GET público; escrituras del catálogo solo staff; pedidos requieren autenticación. Test: visitante GET productos `200`, POST `401`; cliente autenticado POST `403`; staff POST `201`; pedidos sin JWT `401`. | Corregido y probado |
| 6 | Login y API client escribían/adjuntaban token en sitios distintos y usaban esquema antiguo. | `apiClient.js` es el único módulo que almacena, renueva y adjunta access/refresh; los componentes solo llaman a login/logout. | Corregido |
| 7 | No se renovaba el token vencido. | Interceptor reintenta una vez con refresh; ante refresh inválido limpia tokens e identidad, emite `auth:expired` y redirige a ingreso. | Implementado; falta prueba E2E de navegador con expiración real |
| 8 | `total` era de solo lectura pero el guardado debía demostrarse en servidor. | La creación ignora el total entrante, vuelve a consultar productos/precios de base de datos y serializa el total desde las líneas. Test envía `0.01` por dos unidades a `10.25`; API devuelve `20.50`. | Corregido y probado |
| 9 | El queryset de detalle no garantizaba filtrar directamente por dueño. | `get_queryset()` ahora filtra `Order.objects.filter(user=request.user)`; prueba del pedido ajeno da `404`, lista ajena vacía. | Corregido y probado |
| 10 | Había clave de desarrollo, hosts/CORS y fallback de URL en código. | Se externalizaron clave, hosts, CORS, DEBUG y expiraciones en `.env`; URL React queda en `.env` y solo contiene la URL pública del API. `.env` está excluido de Git. | Corregido |
| 11 | La lista separada de auditoría no venía como archivo. | Se aplicaron los once puntos escritos en la consigna a la tienda y se registró cada hallazgo, corrección y limitación en esta tabla. | Completado con la lista suministrada en la tarea |

## Respuestas observadas

Pruebas automáticas locales con usuarios temporales:

- `GET /api/orders/` sin autenticación: `401 Unauthorized`.
- `GET /api/orders/` con access JWT válido: `200 OK`.
- `POST /api/token/refresh/` con refresh válido: `200 OK` y nuevo access.
- Access vencido: `401 Unauthorized`; el cliente intenta el refresh automáticamente.
- Pedido de usuario B consultado con JWT de usuario A: `404 Not Found`.
- Pedido con `total: 0.01`, producto a S/ 10.25 y cantidad 2: la API devuelve total `20.50` y precio unitario de base de datos `10.25`.

Prueba HTTP local ejecutada con `scripts/audit_api.py` (usuarios temporales creados y eliminados al finalizar): obtención JWT `200`, refresh `200`, `/orders/` sin token `401`, `/orders/` con Bearer `200`, catálogo público `200`, POST con total manipulado `201` y total devuelto `10.25` para cantidad 1, lectura del pedido desde la segunda cuenta `404`. La prueba automatizada cubre además cantidad 2: total del servidor `20.50` aunque se envíe `0.01`. Las escrituras anónimas del catálogo respondieron `401`, las de un cliente con token `403` y las de personal `201`, según las pruebas de permisos.

La comprobación no incluye contraseñas reales ni tokens de sesión. Se usaron cuentas temporales locales para completar la prueba HTTP; las credenciales de aula no se recibieron ni se necesitaron para verificar el contrato de autenticación.

## Riesgo y límites conocidos

SQLite ignora `select_for_update()` para bloqueos de fila. La operación de pedido es atómica, pero para garantizar la protección frente a dos compras concurrentes del mismo stock debe usarse PostgreSQL u otra base con bloqueos de fila. La caducidad se comprobó en el backend y el refresh automático/expulsión se cubrió con pruebas del interceptor; queda como mejora una prueba E2E visual en navegador usando un refresh realmente vencido.
