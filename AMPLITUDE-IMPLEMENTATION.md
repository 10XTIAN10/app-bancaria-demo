# Implementación de Amplitude — Banco Lumen (app bancaria demo)

Demo web de una app bancaria (marca ficticia **Banco Lumen**) armada con las capturas del Visor de eventos (flujos Home multiproductos, Login y Transferencias) y los **eventos del Criterio 2** de la taxonomía. Cada zona de la captura dispara el evento de la taxonomía con sus propiedades, como lo haría la app real.

## Datos del proyecto
| Campo | Valor |
|---|---|
| Proyecto Amplitude | [Demo] Cristian Bancaria · ID 922376 |
| API Key | 27b23823... |
| Repositorio GitHub | https://github.com/10XTIAN10/app-bancaria-demo |
| URL pública (GitHub Pages) | https://10xtian10.github.io/app-bancaria-demo/ |
| Rama / deploy | `main`, deploy directo desde la raíz |

## SDK utilizado
Unified Script (CDN, sin bundler) — API Key: 27b23823...

```html
<script src="https://cdn.amplitude.com/script/API_KEY.js"></script>            <!-- Analytics + Session Replay + Web Experiment -->
<script src="https://cdn.amplitude.com/script/API_KEY.engagement.js"></script> <!-- Guides & Surveys -->
<script src="https://unpkg.com/@amplitude/experiment-js-client@1.21.3/dist/experiment.umd.js"></script> <!-- Feature Experiment -->
```

**Orden de carga (v1.6):** `engagement.js` → Unified Script → `<script>` inline con los plugins y `amplitude.init()` **inmediatamente después**. Si `init()` no está en la cola cuando el cargador del Unified Script termina de bajar el SDK, el cargador inicializa Amplitude por su cuenta con autocapture por defecto (`[Amplitude] Page Viewed`, `Viewport Content Updated`) y nuestros plugins quedan afuera. Con los scripts en caché eso pasaba antes de que corriera el `init()` que estaba al final del `<body>`.

Los plugins de Session Replay (`sessionReplay.plugin({ sampleRate: 1 })`) y Guides & Surveys (`engagement.plugin()`) se agregan con `amplitude.add()` **antes** de `amplitude.init()`. Autocapture (desde v1.5, con `fetchRemoteConfig: false`: con `true`, la configuración de autocapture del proyecto en Amplitude pisaba la del código y seguía saliendo `[Amplitude] Page Viewed` al cargar la página):

| Opción | Estado |
|---|---|
| `attribution` | Activo: UTMs, referrer y fuentes de marketing |
| `pageViews` | Desactivado: las vistas son los eventos `*_viewed` de la taxonomía |
| `sessions` | Activo: `[Amplitude] Start Session` / `End Session` (lo usan los límites por sesión de Guides & Surveys) |
| `formInteractions` | Desactivado |
| `fileDownloads` | Desactivado |
| `pageUrlEnrichment` | Activo: URL, path y título en cada evento |
| `elementInteractions` | Desactivado: los clics se miden con los eventos de la taxonomía |
| `frustrationInteractions` | Activo: Rage Clicks y Dead Clicks |
| `networkTracking` | Desactivado |
| `webVitals` | Activo: LCP, INP, CLS, FCP, TTFB |
| `performanceTracking` | Desactivado |

Cada pantalla igual es una ruta (`#/H01`, `#/T05`…), que sirve para abrir la demo directo en una pantalla y para segmentar guías por URL.

## Productos activos
| Producto | Estado | Cómo está implementado |
|---|---|---|
| Analytics | Activo | Unified Script + autocapture acotado (ver tabla) + 40 eventos del Criterio 2 |
| Session Replay | Activo | `sessionReplay.plugin({ sampleRate: 1 })` (100 % de las sesiones) |
| Guides & Surveys | Activo — 5 borradores creados, falta publicarlos | `API_KEY.engagement.js` + `engagement.plugin()` |
| Web Experiment | Activo | Incluido en el Unified Script. Objetivo preparado: banner HTML `#home-promo-banner` del home |
| Feature Experiment | Activo — modo REMOTE (deployment `web-app-bancaria`) | `experiment-js-client@1.21.3` (UMD) — flag key `transfer-amount-cta` |

## Experimento pre-armado (Feature Experiment)
- **Flujo/botón**: botón «Continuar» del paso Monto de la transferencia (pantalla T05). Es un botón HTML (`#experiment-cta-btn`) superpuesto a la captura.
- **Tipo de cambio**: texto del botón (el payload también acepta `buttonColor`).
- **Flag key**: `transfer-amount-cta` — experimento A/B en Amplitude, iniciado el 30/11/2026 (50/50, bucketing por amplitude_id): [Transferencias: texto del CTA del paso Monto](https://app.amplitude.com/experiment/productminds/922376/config/1671757)
- **Variantes**: `control` = «Continuar» / `treatment` = «Revisar transferencia» (payload `{ "buttonText": ... }`)
- **Exposición**: `variant()` se llama recién al mostrar T05, así la exposición queda en el momento en que el usuario ve el botón.
- **Métrica sugerida**: conversión `transfer_started` → `transfer_completed` (mismo `flow_instance_id`). Evento de exposición proxy configurado: `transfer_amount_viewed`.
- **Modo actual**: REMOTE — evaluación real en Amplitude con el deployment `web-app-bancaria` (client, proyecto 922376). Si se borra `DEPLOYMENT_KEY`, la app vuelve al modo LOCAL (split 50/50 en el browser, solo para previsualizar; no es evaluación de Amplitude).

### Cómo está conectado
1. Deployment `web-app-bancaria` (client) en el proyecto 922376, asociado al experimento `transfer-amount-cta`.
2. `var DEPLOYMENT_KEY` en `index.html` tiene su key (las keys *client* son públicas por diseño).
3. `experiment.fetch()` trae la asignación real y Amplitude registra `[Experiment] Exposure` al mostrarse T05.
4. Para forzar una variante en la demo: en el experimento, **Testers** → agregar el Device ID o User ID que muestra el panel derecho.

## Web Experiment
El home se dibuja en dos partes y entre ellas va un banner HTML real (`#home-promo-banner`, con `#promo-title`, `#promo-text` y `#promo-cta`). Es el elemento pensado para editar con el editor visual: cambiar el texto, el color del botón u ocultarlo.

- URL para abrir en el editor visual: `https://10xtian10.github.io/app-bancaria-demo/#/H01` (o `#/H02`). La app abre directo en el home.
- El tap en el banner envía `element_interacted` (`element: open_consumer_loan_offer`, `location: home_promo_banner`), que sirve como métrica del experimento.

## Guides & Surveys (borradores en el proyecto 922376)
Se crearon por API como **borradores**; hay que publicarlos desde Amplitude. Disparadores y frecuencia ya configurados para que se puedan repetir en la demo.

| Tipo | Nombre | Cuándo aparece | Link |
|---|---|---|---|
| Survey | CSAT post transferencia (emojis 1-5 + comentario; guarda `beneficiary_bank_name` y `origin_account_type`) | Evento `transfer_completed` (+1,5 s) | [abrir](https://app.amplitude.com/guides-surveys/productminds/surveys/922376/113489) |
| Survey | Fricción en el login (opción única + «Otro»; guarda `error_code`) | `error_triggered` con `error_type = invalid_credentials` | [abrir](https://app.amplitude.com/guides-surveys/productminds/surveys/922376/113490) |
| Survey | NPS de la app (0-10 + por qué) | Segundo `home_viewed`, máx. 1 por sesión | [abrir](https://app.amplitude.com/guides-surveys/productminds/surveys/922376/113491) |
| Guide | Home: transferir en 3 pasos (pin con máscara sobre la tab «Transferir») | Cuando aparece `#z-H01-tab1` / `#z-H02-tab1`, 1 por sesión | [abrir](https://app.amplitude.com/guides-surveys/productminds/guides/922376/113492) |
| Guide | Home: ocultar saldos (tooltip con beacon sobre el ojo) | Cuando aparece `#z-H01-eye` / `#z-H02-eye` | [abrir](https://app.amplitude.com/guides-surveys/productminds/guides/922376/113493) |
| Survey | Búsqueda sin resultados (opción única + «Otro»; guarda `screen_name`) | `search_performed` con `results_count = 0` (+1,5 s). En la demo: simulador «Búsqueda sin resultados» | [abrir](https://app.amplitude.com/guides-surveys/productminds/surveys/922376/115626) |
| Survey | Intención al guardar un favorito (opción única + «Otro»; guarda `contact_type`) | `contact_updated` con `contact_update_type = added_to_favorites` (+1,5 s) | [abrir](https://app.amplitude.com/guides-surveys/productminds/surveys/922376/115627) |
| Survey | Abandono de transferencia (opción única + «Otro»; guarda `screen_name`) | `element_interacted` con `element = close` y `flow_step_name = amount_entry` | [abrir](https://app.amplitude.com/guides-surveys/productminds/surveys/922376/115628) |
| Survey | Rebote pasivo en el home (opción única + «Otro») | Disparador None: la app llama `engagement.gs.show('survey-rebote-pasivo-en-el-')` tras 20 s sin tocar ni hacer scroll en el home. No envía eventos | [abrir](https://app.amplitude.com/guides-surveys/productminds/surveys/922376/115629) |
| Survey | Retención: por qué no volviste (opción múltiple + texto) | Hosted survey: se comparte por link (ícono del globo) con `?userId=<user_id>`. No se muestra en la app | [abrir](https://app.amplitude.com/guides-surveys/productminds/surveys/922376/115631) |

**Importante (disparadores por evento):** con el Unified Script por CDN, `engagement.plugin()` no le pasa los eventos de `amplitude.track()` al motor de Guides & Surveys, así que una encuesta con disparador «analytics event» nunca aparecía. El helper `ampTrack()` llama además a `engagement.forwardEvent({ event_type, event_properties })` en cada evento. Esto también hace funcionar los campos ocultos que leen propiedades del evento (`beneficiary_bank_name`, `error_code`).

**Caché:** GitHub Pages sirve la página con hasta 10 minutos de caché. Después de un cambio, abrir la demo con `?v=<algo nuevo>` o recargar con Cmd+Shift+R. La versión cargada se ve en el badge de estado (abajo, `v1.7` = simulador de búsqueda sin resultados y encuesta de rebote por inactividad; `v1.6` = init() en el <head> (sin carrera con el cargador); `v1.5` = autocapture acotado sin config remota; `v1.4` = autocapture acotado (pisado por la config remota); `v1.3` = reenvío de eventos a G&S).

Toda zona clickeable tiene un id estable `z-{PANTALLA}-{ZONA}` (por ejemplo `#z-T05-continue`, `#z-T01-contact2`) para anclar nuevas guías o disparadores `element_clicked`.

**Guion sugerido para la demo:** activar «Clave incorrecta» → login → aparece la encuesta de fricción. Login correcto → home: aparece la guía de «Transferir» → transferencia completa → CSAT. Volver al home → NPS.

**Guion de casos de uso de research:** Transferir → menú de un contacto → «Agregar a favoritos» → encuesta de intención. Activar «Búsqueda sin resultados» → buscar en Transferir → encuesta de búsqueda. Elegir un contacto → cerrar (X) en el monto → encuesta de abandono. Quedarse 20 s en el home sin tocar → encuesta de rebote.

## Eventos trackeados (40 eventos del Criterio 2)
Todos llevan las propiedades obligatorias `app_country` (`BF_CL`) y `view_type` (`native`, como en el visor); `Platform` la completa la SDK (`Web`). `user_id` va solo como User ID de la SDK. Los valores de diseño del visor se reemplazan por valores vivos de la sesión: `flow_instance_id` (UUID nuevo en cada `{flujo}_started`), `home_view_id` (UUID por visita al home), `previous_screen`, banco del contacto elegido, cuenta de origen, `has_comment`, `transaction_id`, productos visibles y saldos visibles.

| Evento | Capa | Trigger + descripción | Pantallas | Propiedades (además de las obligatorias) |
|---|---|---|---|---|
| `home_viewed` | Capa 1 · Vistas de pantalla | Se dispara cada vez que el home termina de cargar y queda listo para interactuar, también al volver. Mide alcance y frecuencia del home; lleva home_view_id (une impresiones y clics de esa visita), los productos visibles y si los saldos están visibles. | H01, H02 | `home_view_id`, `is_balance_visible`, `previous_screen`, `screen_name`, `screen_type`, `visible_products` |
| `first_launch_viewed` | Capa 1 · Vistas de pantalla | Se dispara cuando se muestra el primer inicio de la app, solo en la primera instalación y antes del login. Mide la entrada de usuarios nuevos. | L01 | `screen_name`, `screen_type` |
| `login_viewed` | Capa 1 · Vistas de pantalla | Se dispara cuando se muestra la pantalla de login con el ingreso del documento (RUT en Chile; DNI o CC en otros países). Es la entrada del flujo login, no su inicio: no lleva contexto Flow. | L03 | `previous_screen`, `screen_name`, `screen_type` |
| `login_known_user_viewed` | Capa 1 · Vistas de pantalla | Se dispara cuando se muestra el saludo al usuario enrolado en el dispositivo. Es la entrada del flujo login para enrolados: no lleva contexto Flow. | L05 | `screen_name`, `screen_type` |
| `login_password_viewed` | Capa 1 · Vistas de pantalla | Se dispara cuando se muestra el ingreso de la Clave Internet, dentro del flujo login (también como fallback de la biometría). Mide la llegada al paso de autenticación. | L04, L07b, L08 | `flow_instance_id`, `flow_name`, `flow_stage`, `flow_step_name`, `flow_step_number`, `previous_screen`, `screen_name`, `screen_type`, `user_status` |
| `login_biometric_prompt_viewed` | Capa 1 · Vistas de pantalla | Se dispara cuando la app invoca el prompt biométrico del sistema (Face ID o huella), con screen_type: system_prompt. | L06, L06p | `auth_type`, `flow_instance_id`, `flow_name`, `flow_stage`, `flow_step_name`, `flow_step_number`, `previous_screen`, `screen_name`, `screen_type` |
| `login_dynamic_key_info_viewed` | Capa 1 · Vistas de pantalla | Se dispara cuando se muestra el modal «Activa tu Clave Dinámica», al tocar Clave Dinámica en la bandeja sin tenerla activada. | E1 | `previous_screen`, `screen_name`, `screen_type` |
| `login_password_recovery_prompt_viewed` | Capa 1 · Vistas de pantalla | Se dispara cuando se muestra el modal «Recupera tu Clave Internet». | E4 | `flow_instance_id`, `flow_name`, `flow_stage`, `flow_step_name`, `flow_step_number`, `previous_screen`, `screen_name`, `screen_type` |
| `app_welcome_intro_viewed` | Capa 1 · Vistas de pantalla | Se dispara cada vez que se muestra una slide del carrusel de bienvenida, en la primera entrada a la app. La slide 1 se ve antes del inicio del flujo. | W1, W2, W3 | `flow_instance_id`, `flow_name`, `flow_stage`, `flow_step_name`, `flow_step_number`, `previous_screen`, `screen_name`, `screen_type` |
| `app_welcome_dynamic_key_viewed` | Capa 1 · Vistas de pantalla | Se dispara cuando se muestra el paso para habilitar la Clave Dinámica en la bienvenida. | W4 | `flow_instance_id`, `flow_name`, `flow_stage`, `flow_step_name`, `flow_step_number`, `previous_screen`, `screen_name`, `screen_type` |
| `app_welcome_dynamic_key_faq_viewed` | Capa 1 · Vistas de pantalla | Se dispara cuando se muestran las preguntas frecuentes de la Clave Dinámica («Más información»). | W5 | `flow_instance_id`, `flow_name`, `flow_stage`, `flow_step_name`, `flow_step_number`, `previous_screen`, `screen_name`, `screen_type` |
| `transfer_contacts_viewed` | Capa 1 · Vistas de pantalla | Se dispara cuando se muestra la lista de contactos. Es la entrada del flujo transfer, no su inicio (también entra quien solo gestiona contactos): no lleva contexto Flow. | T01 | `previous_screen`, `saved_contacts_count`, `screen_name`, `screen_type` |
| `transfer_contact_options_viewed` | Capa 1 · Vistas de pantalla | Se dispara cuando se abre el bottom sheet de opciones de un contacto («⋮»). | T02 | `previous_screen`, `screen_name`, `screen_type` |
| `transfer_amount_viewed` | Capa 1 · Vistas de pantalla | Se dispara cuando se muestra el ingreso del monto, paso 2 del flujo transfer. | T03 | `beneficiary_bank_name`, `contact_type`, `flow_instance_id`, `flow_name`, `flow_stage`, `flow_step_name`, `flow_step_number`, `origin_account_type`, `previous_screen`, `screen_name`, `screen_type` |
| `transfer_origin_account_viewed` | Capa 1 · Vistas de pantalla | Se dispara cuando se abre el bottom sheet «Transferir desde» para elegir la cuenta de origen. | T06 | `flow_instance_id`, `flow_name`, `flow_stage`, `flow_step_name`, `flow_step_number`, `previous_screen`, `screen_name`, `screen_type` |
| `transfer_confirmation_viewed` | Capa 1 · Vistas de pantalla | Se dispara cuando se muestra el modal de confirmación con Clave Dinámica, paso 3 del flujo transfer, con el monto. | T09 | `auth_type`, `beneficiary_bank_name`, `currency`, `flow_instance_id`, `flow_name`, `flow_stage`, `flow_step_name`, `flow_step_number`, `previous_screen`, `screen_name`, `screen_type`, `transfer_amount` |
| `login_started` | Capa 2 · Flujos y resultados | Se dispara al tocar «Continuar» con el documento cargado (usuario desconocido) o «Entrar» (enrolado): el primer compromiso del usuario, una vez por intento. Nace el flow_instance_id y viaja entry_point. | L03b, L05, L05b | `available_auth_types`, `document_input_method`, `document_type`, `entry_point`, `flow_instance_id`, `flow_name`, `flow_stage`, `flow_step_name`, `flow_step_number`, `screen_name`, `user_status` |
| `login_submitted` | Capa 2 · Flujos y resultados | Se dispara cuando la credencial sale hacia el backend: «Entrar» con la clave o biometría reconocida. Es el intento; el resultado llega con user_logged_in o error_triggered. | L04, L06, L06p, L07b, L08 | `auth_type`, `flow_instance_id`, `flow_name`, `flow_stage`, `flow_step_name`, `flow_step_number`, `screen_name` |
| `user_logged_in` | Capa 2 · Flujos y resultados | Se dispara cuando el backend valida las credenciales. Resultado exitoso del flujo login; fija el User ID de la SDK (user_id nunca como propiedad). | L04, L06, L06p, L07b, L08 | `auth_type`, `flow_instance_id`, `flow_name`, `flow_stage`, `flow_step_name`, `flow_step_number`, `login_attempts_count`, `screen_name`, `user_status` |
| `user_logged_out` | Capa 2 · Flujos y resultados | Se dispara cuando el usuario cierra sesión; después se limpia el User ID. No aparece en estos mockups. | Botón «Cerrar sesión» | — |
| `app_welcome_started` | Capa 2 · Flujos y resultados | Se dispara al tocar «Continuar» en la primera slide: el usuario empieza la bienvenida, que lanza el sistema. Nace el flow_instance_id. | W1 | `entry_point`, `flow_instance_id`, `flow_name`, `flow_stage`, `flow_step_name`, `flow_step_number`, `screen_name` |
| `app_welcome_step_completed` | Capa 2 · Flujos y resultados | Se dispara al tocar «Continuar» en un paso de la bienvenida, con el paso completado. | W2, W3 | `flow_instance_id`, `flow_name`, `flow_stage`, `flow_step_name`, `flow_step_number`, `screen_name` |
| `app_welcome_submitted` | Capa 2 · Flujos y resultados | Se dispara cuando se pide al backend activar la Clave Dinámica (el intento). | W4 | `flow_instance_id`, `flow_name`, `flow_stage`, `flow_step_name`, `flow_step_number`, `screen_name` |
| `dynamic_key_enabled` | Capa 2 · Flujos y resultados | Se dispara cuando el backend confirma la activación de la Clave Dinámica. Resultado del flujo app_welcome (la pantalla de éxito no tiene otra vista). | W6 | `flow_instance_id`, `flow_name`, `flow_stage`, `flow_step_name`, `flow_step_number`, `screen_name` |
| `transfer_started` | Capa 2 · Flujos y resultados | Se dispara cuando el usuario elige el contacto destino: el primer compromiso, una vez por intento. Nace el flow_instance_id; lleva entry_point y from_placement_name (el elemento exacto que abrió el flujo), transfer_mode, el tipo de contacto y el banco (sin identificadores del destinatario). | T01 | `beneficiary_bank_name`, `contact_type`, `entry_point`, `flow_instance_id`, `flow_name`, `flow_stage`, `flow_step_name`, `flow_step_number`, `from_placement_name`, `is_favorite_contact`, `screen_name`, `transfer_mode` |
| `transfer_step_completed` | Capa 2 · Flujos y resultados | Se dispara al tocar «Continuar» con el paso validado (monto). Lleva el paso y lo elegido en él: monto, moneda y cuenta de origen. | T04, T05 | `currency`, `flow_instance_id`, `flow_name`, `flow_stage`, `flow_step_name`, `flow_step_number`, `origin_account_type`, `screen_name`, `transfer_amount` |
| `transfer_submitted` | Capa 2 · Flujos y resultados | Se dispara cuando la orden sale hacia el backend con la Clave Dinámica (tap en «Transferir»). Es el intento: el resultado llega con transfer_completed o transfer_failed. | T09 | `auth_type`, `currency`, `flow_instance_id`, `flow_name`, `flow_stage`, `flow_step_name`, `flow_step_number`, `screen_name`, `transfer_amount` |
| `transfer_completed` | Capa 2 · Flujos y resultados | Se dispara cuando el backend confirma la ejecución de la transferencia, no al mostrar el comprobante. Lleva las variables de negocio y transaction_id. | T11 | `auth_type`, `beneficiary_bank_name`, `contact_type`, `currency`, `flow_instance_id`, `flow_name`, `flow_stage`, `flow_step_name`, `flow_step_number`, `has_comment`, `is_favorite_contact`, `origin_account_type`, `screen_name`, `transaction_id`, `transfer_amount`, `transfer_mode`, `transfer_type` |
| `transfer_failed` | Capa 2 · Flujos y resultados | Se dispara una vez por intento cuando el backend llega a un rechazo definitivo de la transferencia (saldo insuficiente, límite superado, banco destino, timeout). Resultado negativo del flujo transfer, con failure_reason y error_code; no lleva además error_triggered. | T10 | `currency`, `error_code`, `failure_reason`, `flow_instance_id`, `flow_name`, `flow_stage`, `flow_step_name`, `flow_step_number`, `screen_name`, `transfer_amount` |
| `contact_updated` | Capa 2 · Flujos y resultados | Se dispara cuando el backend confirma un cambio en un contacto: agregado o quitado de favoritos, o eliminado. | T02 | `contact_type`, `contact_update_type`, `screen_name` |
| `navbar_item_clicked` | Capa 3 · Interacciones | Se dispara al tocar un ítem del navbar superior: puntos, ayuda, notificaciones u ocultar saldos. Lleva las propiedades de clic comunes. | H01, H02 | `action`, `destination_screen`, `element`, `element_position`, `element_type`, `location`, `location_items_count`, `screen_name` |
| `tab_bar_item_clicked` | Capa 3 · Interacciones | Se dispara al tocar un ítem de la tab bar inferior. | H01, H02 | `action`, `destination_screen`, `element`, `element_position`, `element_type`, `location`, `location_items_count`, `screen_name` |
| `quick_action_clicked` | Capa 3 · Interacciones | Se dispara al tocar un acceso rápido del home o de la bandeja del login. | H01, H02, L03, L03b, L04, L05, L05b, L07b | `action`, `destination_screen`, `element`, `element_position`, `element_type`, `flow_instance_id`, `flow_name`, `flow_stage`, `flow_step_name`, `flow_step_number`, `location`, `location_items_count`, `screen_name` |
| `product_card_clicked` | Capa 3 · Interacciones | Se dispara al tocar una tarjeta de producto del home. Suma product_name. | H01, H02 | `action`, `destination_screen`, `element`, `element_position`, `element_type`, `location`, `location_items_count`, `product_name`, `screen_name` |
| `filter_applied` | Capa 3 · Interacciones | Se dispara al tocar un filtro. Suma filter_name, filter_value y filter_action. | T01 | `action`, `element`, `element_position`, `element_type`, `filter_action`, `filter_name`, `filter_value`, `location`, `location_items_count`, `screen_name` |
| `search_performed` | Capa 3 · Interacciones | Se dispara cuando el usuario confirma una búsqueda (con debounce). Lleva results_count; nunca el término si puede ser un dato personal. | T01 | `results_count`, `screen_name` |
| `element_interacted` | Capa 3 · Interacciones | Se dispara al tocar un elemento que no tiene evento de componente ni hace avanzar un flujo: volver, cerrar, links secundarios, compartir. | E1, E2, E3, E4, H01, H02, L01, L03, L03b, L04, L05, L05b, L06p, L07, L07b, T01, T02, T03, T05, T06, T09, T11, W4, W6 | `(+ banner: open_consumer_loan_offer)`, `action`, `destination_screen`, `element`, `element_position`, `element_type`, `flow_instance_id`, `flow_name`, `flow_stage`, `flow_step_name`, `flow_step_number`, `location`, `location_items_count`, `origin_account_type`, `product_name`, `screen_name` |
| `item_list_viewed` | Listas (impresiones) | Se dispara cuando ítems de una lista quedan visibles (≥ 50 % durante 1 s): un evento por lista y por tanda, sin repetidos en la misma vista del home. | H01, H02 | `home_view_id`, `list_id`, `list_position`, `products`, `ranking_model`, `screen_name` |
| `item_selected` | Listas (impresiones) | Se dispara al tocar un ítem de una lista. Lleva los campos de la impresión y las propiedades de clic. | H01, H02 | `action`, `element`, `element_type`, `home_view_id`, `list_id`, `list_position`, `location`, `products`, `ranking_model`, `screen_name` |
| `error_triggered` | Errores | Se dispara cuando aparece un error visible que no es el resultado de un flujo (carga, conexión, validación, credenciales). Es el evento de ese momento (los errores no tienen vista), con error_code y el contexto del flujo. El rechazo final de una transferencia es transfer_failed. | E2, E3, H01, H02, L07 | `auth_type`, `error_code`, `error_message`, `error_service_name`, `error_severity`, `error_type`, `flow_instance_id`, `flow_name`, `flow_stage`, `flow_step_name`, `flow_step_number`, `screen_name` |

**Propiedades de usuario** (Identify al `user_logged_in`): `customer_segment`, `owned_products`, `cmr_variant`, `has_direct_deposit`, `customer_tenure_months`, `user_type`, `biometric_login_enabled`, `has_dynamic_key` (se actualiza con `dynamic_key_enabled`). User ID de demo: `demo_nuevo_xxxxxx` o `demo_enrolado_xxxxxx` (uno por navegador y escenario). «Cerrar sesión» envía `user_logged_out` y hace `amplitude.reset()`.

## Estructura de la web
- **Columna izquierda — controles**: escenario (usuario nuevo → primer inicio, RUT, clave, bienvenida; o enrolado → Face ID), variante del home (Cuenta + Tarjeta / Cuenta + Ahorro), errores simulados (sin conexión, clave incorrecta, Face ID no reconoce, falla la carga de saldos, transferencia rechazada), reinicio, cerrar sesión, mostrar/ocultar zonas y mapa de pantallas.
- **Centro — teléfono**: 33 capturas del visor con sus zonas. Las zonas de escritura (RUT, clave, monto, teclados) no envían evento —«escribir no se trackea»— y solo avanzan la pantalla. Las listas del home envían `item_list_viewed` cuando quedan visibles ≥ 50 % durante 1 s (IntersectionObserver) e `item_selected` al tocarlas.
- **Columna derecha — eventos en vivo**: cada evento enviado con su capa, propiedades y la pregunta de negocio, más User ID, Device ID y Session ID (para buscar la sesión en Session Replay).
- **Badge inferior**: estado de los 5 productos.

Flujos navegables: Login (L01-L08, E1-E4), Bienvenida (W1-W6), Home (H01/H02) y Transferencias (T01-T11).

## Marca
Los logos originales del banco y de su tarjeta en las capturas se reemplazaron por la marca ficticia **Banco Lumen** / **Lumen card** (`tools/rebrand.py`), incluidos los títulos «Bienvenido a tu App Banco …» de la bienvenida. Quedan, como texto de las capturas, menciones menores en textos de las capturas (marketplace, programa de puntos y tarjeta).

## Cómo regenerar
```bash
python3 tools/build.py --visor "<ruta>/Taxonomia/Analisis Minders/visor_fuentes"
```
Requiere PyMuPDF, Pillow y numpy. Renderiza las capturas desde los PDF de mockups, aplica el rebranding, guarda `img/*.jpg` e inyecta pantallas, zonas y eventos del Criterio 2 en `index.html`. Si cambia `datos.py` del visor, basta con volver a correrlo.

## Cómo activar lo que falta
1. **Guides & Surveys**: abrir cada borrador (links arriba), revisar y **Publish**. Si el proyecto no tiene Guides & Surveys habilitado: Settings → Projects → [Demo] Cristian Bancaria → Guides & Surveys.
2. **Web Experiment**: Experiment → Web Experiment → New, URL `https://10xtian10.github.io/app-bancaria-demo/#/H01`, editar `#home-promo-banner`.
