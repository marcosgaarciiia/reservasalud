# Bitácora del Lab 2 · ReservaSalud

Una entrada por sesión: qué hice, qué medí, qué me bloqueó y cómo lo resolví.
Las cifras que pide la guía se copian aquí; el anexo de evidencias las referencia.

## Sesión 1 (Partes 0 a C)

**Qué hice:** comprobé el equipo, publiqué ReservaSalud con su historial en `marcosgaarciiia/reservasalud`, activé la plantilla de PR y Dependabot (cada uno con su Issue y su PR), invité a mi revisor, protegí `main` con un ruleset y guardé las primeras evidencias. Después arranqué el servicio, reservé una cita, vi el SMS en Mailpit y medí el punto de partida con cuatro instrumentos: SonarQube Cloud, Ruff, el historial de Git y mi propio ataque.

### Parte 0 · Versiones (✎, evidencia E1)
```
Python 3.12.16
git version 2.53.0
Docker version 29.9.2, build a82e528
Docker Compose version v5.6.1
GNU Make 4.4.1
```
`docker ps -a --filter name=oralab-26ai`:
```
CONTAINER ID   IMAGE                                                COMMAND                  CREATED       STATUS                      PORTS                    NAMES
2aaaadf41294   container-registry.oracle.com/database/free:latest   "/bin/bash -c $SCRIP…"   5 weeks ago   Exited (255) 26 hours ago   0.0.0.0:1521->1521/tcp   oralab-26ai
```
Tengo **Docker Compose v5.6.1**. La guía pide la 2.x o posterior porque desde la v2 Compose es un *plugin* de Docker (`docker compose`, sin guion) y es la que entiende lo que usa `compose.yaml` y el Makefile: `depends_on` con `condition: service_healthy` (la API no arranca hasta que PostgreSQL pasa su *healthcheck*) y `up --wait`. El antiguo `docker-compose` 1.x (Python) dejó de mantenerse en 2023. Uso Python 3.12 en el entorno virtual (creado con `uv`), la misma versión que el runner `ubuntu-24.04` del pipeline, aunque mi Ubuntu traiga otra: así el lockfile se instala igual que en CI.

### Parte A · Repositorio, ruleset y evidencias
- 15 commits del equipo fundador y la etiqueta `lab2-inicio` subidos con `gh repo create … --push` y `git push origin --tags`.
- PR de la plantilla y PR de Dependabot, cada uno desde su Issue y fusionados con *Squash and merge*.
- Ruleset «main protegida» (Active, sin bypass, *Restrict deletions*, *Block force pushes*, *Require a pull request* con 0 aprobaciones). **E2:** el push directo a `main` termina en `GH013: Repository rule violations found` y código de salida 1; **E2b:** `"name": "main protegida"`, `"enforcement": "active"`.

**✎ Elegid un cambio del repositorio. ¿Cómo comprobasteis que era correcto antes de integrarlo?** El PR `ci: configurar Dependabot para pip y github-actions`. Antes de fusionarlo comprobé en la pestaña *Files changed* que el diff era solo un movimiento (`plantillas/dependabot.yml → .github/dependabot.yml`, 0 líneas cambiadas), que es exactamente la configuración del Lab 1 (pip sin PR rutinarios, `open-pull-requests-limit: 0`, con los parches de seguridad agrupados; github-actions semanal) y que Dependabot solo lee el archivo en `.github/`. Después de fusionarlo, *Insights → Dependency graph → Dependabot* lo muestra como configurado. Todavía no había pipeline, así que la comprobación fue la revisión del diff y del resultado en GitHub.

### Parte B · Ponerlo en marcha (E3)
`make arrancar` (`docker compose up -d --build`) levanta PostgreSQL (healthy), Mailpit y la API en `http://localhost:18000` (los puertos del equipo son los estándar + 10 000). En `compose.yaml`, `depends_on` con `condition: service_healthy` hace que la API espere a que PostgreSQL responda a su *healthcheck* (`pg_isready`).

La primera E3 (19:53) salió vacía porque la imagen de la API todavía se estaba construyendo cuando se lanzaron las peticiones; no la he tocado y la repetí cuando `/salud` respondía (segunda fila de E3, código 0). En la buena:
- Reserva de cardiología del martes 8/12 a las 11:00 → `{"id":2,"profesional":"Dra. Lucía Ferrer",…,"fin":"2026-12-08T11:45:00"}`: **45 minutos** en cardiología (la de dermatología de las 10:00 terminó a las 10:30, 30 minutos).
- El historial de `600111444` devuelve esa cita con `"estado":"activa"`.
- Mailpit tiene un mensaje por reserva, para `600111444@sms.reservasalud.test` y `600111333@sms.reservasalud.test` (el teléfono **sin espacios**), con el texto `ReservaSalud: cita de cardiologia el 08/12/2026 a las 11:00 con Dra. Lucía Ferrer. Ref. 2`.

**✎ Reglas de negocio de `reservar` y `cancelar`** (en el orden en que se comprueban; leídas en `servicio_citas.py` y probadas contra la API):

| Método | Regla | Código | Mensaje (`detail`) |
|---|---|---|---|
| reservar | La especialidad tiene que existir (cardiologia, dermatologia, medicina_general) | 422 | Especialidad desconocida |
| reservar | Paciente y teléfono no vacíos | 422 | Faltan datos del paciente |
| reservar | Teléfono sin espacios: solo dígitos (con `+` opcional) y al menos 9 | 422 | Teléfono no válido |
| reservar | Fecha ISO legible | 422 | Fecha no válida |
| reservar | No en el pasado (`inicio < datetime.now()`) | 422 | No se puede reservar en el pasado |
| reservar | De lunes a viernes | 422 | La consulta no abre en fin de semana |
| reservar | Minutos múltiplos de 15 y segundos a 0 | 422 | Las citas empiezan cada 15 minutos |
| reservar | Inicio entre 08:00 y 19:30, ambos incluidos | 422 | Fuera del horario de consulta |
| reservar | Duración: cardiología 45 min, el resto 30 | — | (campo `fin`) |
| reservar | Primer profesional de la especialidad (por id) sin otra cita activa **a la misma hora de inicio** | 409 si no queda ninguno | No hay profesionales libres |
| reservar | Si se crea: SMS «Cita confirmada» al teléfono normalizado | 201 | — |
| cancelar | La cita tiene que existir | 404 | La cita no existe |
| cancelar | Tiene que estar activa | 409 | La cita ya estaba cancelada |
| cancelar | No puede haber pasado | 409 | La cita ya ha pasado |
| cancelar | Al menos 24 h de antelación (`inicio - now < 24 h` → rechazo) | 409 | Solo se puede cancelar con 24 horas de antelación |
| cancelar | Si se cancela: SMS «Cita cancelada» | 204 | — |

Tres solicitudes rechazadas por motivos distintos (salida en `salidas/B3-rechazos.txt`):
```
{"detail":"Especialidad desconocida"}  [HTTP 422]
{"detail":"Fuera del horario de consulta"}  [HTTP 422]
{"detail":"Teléfono no válido"}  [HTTP 422]
```

**✎ Mapa de componentes (B.4).** curl/navegador → `main.py` (FastAPI) → `ServicioCitas` → { PostgreSQL · servidor SMTP (Mailpit) · reloj del sistema }. Salen **tres flechas rojas** de `ServicioCitas` hacia algo que no es Python puro: `create_engine` (PostgreSQL), `smtplib.SMTP` (Mailpit) y `datetime.now()` (el reloj). Significa que **no se puede probar `reservar` sin arrancar Docker**: el servicio crea sus dependencias dentro, así que no hay forma de pasarle una base de datos de mentira, un SMS falso ni una hora fija. Cualquier prueba es de integración, lenta, y las reglas que dependen de la hora no son deterministas.

### Parte C · Diagnóstico

**C.1 · SonarQube Cloud (análisis automático de `main`, E4)**

| Medida | Valor | Qué os dice |
|---|---|---|
| Lines of Code | 622 | El análisis automático mide todo el repositorio (Python, `scripts/`, `plantillas/`, `compose.yaml`, `Dockerfile`), no solo `src/` |
| Maintainability rating y número de issues | **A**, 18 code smells (27 issues en total con las 9 vulnerabilidades) | Los 18 code smells son `shell:S7688` en los scripts del profesor (`[` en lugar de `[[`); en el código Python, ninguno. La calificación A no ve los problemas de diseño |
| Technical Debt | 36 min | Lo que costaría arreglar esos 18 avisos: muy poco |
| Technical Debt Ratio | 0,2 % | Muy por debajo del 5 % de la A (cálculo en C.4) |
| Security issues y Security Hotspots | 9 vulnerabilidades (**Security rating E**); 0 hotspots | La peor: `pythonsecurity:S3649` (BLOCKER) «SQL Injection via HTTP request in ServicioCitas.historial()», línea 179. Además, contraseñas de PostgreSQL de desarrollo en `compose.yaml` y en la URL por defecto (`secrets:S6698`), `smtplib` sin STARTTLS (`python:S5332`, líneas 131 y 172), dos avisos del `pip install` del Dockerfile y dos `PASSWORD` en YAML |
| Duplications | 0,0 % | No hay bloques duplicados de más de 10 líneas; la duplicación de los SMS es de unas pocas líneas y no llega al umbral |

**C.2 · Ruff y la complejidad ciclomática**
`ruff check src` encuentra **un único problema**: `B904` en la línea 79 (`raise` sin `from` dentro de `except`). Un linter casi limpio en un código que nadie se atreve a tocar.

**✎ Cálculo de V(G) de `cancelar`.**
1. Pregunta: ¿cuántos caminos independientes tiene `cancelar` y cuántas pruebas necesita como mínimo?
2. Datos: el código de `cancelar` (líneas 143 a 174). Unidad: predicados.
3. Fórmula: V(G) = P + 1.
4. Sustitución: hay cuatro `if` (cita inexistente, ya cancelada, ya pasada, menos de 24 h); el `with` y los `raise` no son decisiones. P = 4 → **V(G) = 4 + 1 = 5**.
5. Comprobación: coincide con Ruff, `cancelar is too complex (5 > 1)` (E5).
6. Interpretación: `cancelar` necesita al menos 5 pruebas. **Sin controlar el reloj solo puedo escribir 3 hoy** (inexistente, ya cancelada y la cancelación correcta con antelación); «ya ha pasado» y «menos de 24 h» comparan con `datetime.now()` y dependen de cuándo se ejecute la prueba.

**V(G) de `reservar` según Ruff: 13.** Umbral propuesto para el código nuevo: **V(G) ≤ 10** por función, el umbral clásico de McCabe y el valor por defecto de Ruff (C901). Lo cumplen todas las funciones salvo `reservar`, que es justo la que hay que trocear: un umbral más bajo (5) obligaría a partir funciones de validación lineales que se entienden bien; uno más alto dejaría pasar otra función como `reservar`.

**C.3 · Hotspots y bus factor (E5)**

| Archivo | Cambios (commits) | Suma de V(G) de sus funciones | Cambios × V(G) |
|---|---|---|---|
| `src/citas_api/servicio_citas.py` | 10 | 24 (`__init__` 1 + `crear_tablas` 3 + `reservar` 13 + `cancelar` 5 + `historial` 2) | **240** |
| `src/citas_api/main.py` | 3 | 5 (cinco rutas de V(G) 1) | 15 |

**✎** El hotspot es `servicio_citas.py`, con una puntuación **16 veces** la de `main.py` (240 frente a 15). De sus 10 cambios, **8 son de Marta Ruiz (80 %)** y 2 de Óscar Lema: el conocimiento del archivo más complejo y más cambiado está concentrado en una persona que se va. Es un **bus factor de 1** (Tema 2, §2.2): si se va, nadie sabe por qué las reglas son como son, y eso es lo que hace que nadie se atreva a tocarlo. De los 15 mensajes de commit, **solo 4 siguen Conventional Commits** (`fix: cardiología dura 45 minutos`, `docs: README`, `feat(dominio): módulo agenda…` y `chore: punto de partida del Lab 2`); el resto («hotfix horario hasta 19:30», «wip justificantes», «arreglo cancelar: 24h y SMS»…) no dice el tipo de cambio.

**C.4 · Ratio de deuda técnica (✎)**
1. **Pregunta.** ¿Qué proporción del coste de escribir citas-api habría que invertir para eliminar su deuda técnica, y qué calificación le corresponde?
2. **Datos.** L = 622 líneas (Lines of Code, C.1). D = 36 min (Technical Debt, C.1; ya está en minutos, sin días). c = 30 min/línea.
3. **Fórmula.** Ratio = D / (c × L).
4. **Sustitución.** Ratio = 36 min / (30 min/línea × 622 líneas) = 36 / 18 660 = 0,00193 = **0,19 %**.
5. **Comprobación de sentido.** Está entre 0 % y 100 %, y redondeado (0,2 %) coincide con el `sqale_debt_ratio` de la E4.
6. **Interpretación y decisión.** Calificación de mantenibilidad **A** (≤ 5 %). **No refleja el miedo del equipo a tocar este código.** El modelo SQALE suma minutos de reglas locales (y aquí, casi todos de los scripts de shell), pero no penaliza que una clase hable con tres sistemas externos, que `reservar` tenga V(G) 13, que el archivo sea un hotspot 16 veces mayor que el siguiente ni que el 80 % de sus cambios sea de una persona. Por eso el plan combina métricas (RC-n) en lugar de fiarse de la A.

**C.5 · La inyección SQL**
`historial` construye la consulta con un f-string: `f" WHERE telefono = '{tel}' ORDER BY inicio"` (línea 182). Contra **mi API local** (`salidas/C5-inyeccion.txt`):
- `/pacientes/600111333/citas` → solo la cita de dermatología de ese paciente (id 1).
- `/pacientes/x'%20OR%20'1'='1/citas` → **las dos citas, también la de cardiología de otro paciente (id 2)**. La comilla cierra la cadena del SQL y `OR '1'='1'` hace la condición siempre cierta: cualquiera puede leer el historial médico de todos los pacientes. Es un incidente de protección de datos de categoría especial (RGPD).

Lo documenté en un **aviso de seguridad privado** (no en un Issue público): `GHSA-45hv-8cqg-vwcv`, «Inyección SQL en el historial de pacientes», paquete `citas-api`, versiones afectadas `= 0.9`, CWE-89, sin el ataque detallado.

**✎ Severidad y plazo.** **Alta**, CVSS 3.1 = **7,5** (`AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N`): se explota por red, sin autenticación ni interacción, con una sola petición, y expone datos de salud de todos los pacientes (confidencialidad alta), aunque no permite modificar ni borrar (la consulta es un `SELECT`). Según el plan de ReservaSalud (crítica 48 h · alta 7 días) hay **7 días** para corregirla. **¿La detectó SonarQube en C.1?** Sí: `pythonsecurity:S3649`, **BLOCKER**, de tipo vulnerabilidad, «SQL Injection via HTTP request in ServicioCitas.historial()» en la línea 179, y es la que deja la seguridad en **E**. Pero ni el ratio de deuda (0,2 %, A) ni Ruff la señalan, y entre las 9 vulnerabilidades del panel comparte lista con avisos de configuración de desarrollo: hacía falta leerla y reproducirla para saber que es explotable de verdad.

**Qué me bloqueó:** la primera E3 salió vacía porque lancé las peticiones mientras la imagen de la API se construía. Lo resolví esperando a que `GET /salud` respondiera y repitiendo la evidencia sin editar la anterior. Ubuntu trae Python 3.14; creé el entorno virtual con `uv venv -p 3.12` para que coincida con CI.

## Sesión 2 (Partes D a F)

**Qué hice:** convertí la línea base en el plan de ACS v0.1 (RC-1 a RC-6, gates G0–G6, riesgos) y en la ADR-0001, y lo subí por PR para que lo revise Tonsete. Escribí la red de seguridad de caracterización (34 casos, contando los parametrizados), cerré la inyección SQL con una prueba que pasó de rojo a verde y revisé el servicio heredado con SOLID antes de auditar la revisión de un asistente de IA.

### D · Plan de ACS v0.1
- PR `docs(calidad): plan de ACS v0.1 y ADR-0001`, con revisor asignado. Los umbrales salen de la línea base de la sesión 1, no del plan v3.2 de la diapositiva: por ejemplo, el ratio de deuda del **código nuevo** ≤ 5 % (calificación A) porque el actual ya es A y no debe empeorar, y V(G) ≤ 10 por función nueva porque `reservar` tiene 13.
- Un requisito no se puede medir todavía (RC-6, el SLO de «Reservar cita»): se medirá en el Lab 5.

### E.2 · Caracterización de la reserva
- 8 funciones de prueba en `test_reservar.py` (13 casos con los parametrizados): duración de cardiología (45 min) y del resto (30), asignación al siguiente profesional, 409 sin SMS, normalización del teléfono, texto exacto del SMS y seis entradas no válidas con `parametrize`.
- **Comportamiento raro fijado a propósito:** dos citas de cardiología a las 10:00 y a las 10:15 van a la **misma** profesional (Dra. Lucía Ferrer), aunque la primera dura hasta las 10:45. El sistema solo compara la hora de inicio. Lo dejé fijado en `test_cardiologia_a_las_10_y_a_las_10_15_van_a_la_misma_profesional`, con un comentario y su Issue. No se corrige en este laboratorio: mezclar refactorizar y corregir rompería el orden de Feathers.

### E.3 · Horario: partición de equivalencia y valores límite
La condición del heredado es `inicio.time() < time(8, 0) or inicio.time() > time(19, 30)` → rechazo. Usa `<` y `>` estrictos, así que **08:00 y 19:30 son válidos**.

| Clase de equivalencia de la hora de inicio | ¿Válida o no válida? | Representante elegido |
|---|---|---|
| Antes de la apertura | No válida (422 «Fuera del horario de consulta») | 07:00 |
| Dentro del horario, en múltiplos de 15 minutos | Válida (201) | 12:00 |
| Después del último inicio permitido | No válida (422 «Fuera del horario de consulta») | 20:00 |
| Minuto que no es múltiplo de 15 | No válida (422 «Las citas empiezan cada 15 minutos») | 10:10 |
| Sábado o domingo | No válida (422 «La consulta no abre en fin de semana») | el sábado de dentro de dos semanas |

| Límite | Valor justo debajo | Valor en el límite | Valor justo encima |
|---|---|---|---|
| Apertura (08:00), con paso de 15 min | 07:45 → 422 | 08:00 → 201 | 08:15 → 201 |
| Último inicio (19:30), con paso de 15 min | 19:15 → 201 | 19:30 → 201 | 19:45 → 422 |

Las dos tablas están en `test_horario.py` como una prueba parametrizada con `ids` legibles (`EP-07:00-antes`, `BVA-19:45`…), más la del sábado. **Pregunta incómoda:** una cita de cardiología a las 19:30 termina a las **20:15** y la API **la acepta** (201): la regla limita el inicio, no el fin, así que el último paciente sale 45 minutos después del cierre del horario de inicios. Lo dejo anotado para el plan (§13) y para el Lab 3.

### E.4 · Cancelación e historial
7 pruebas: cancelar con antelación (204 y SMS «Cita cancelada» con su texto exacto), cancelar dos veces (409), cita inexistente (404), cita cancelada libera el hueco, historial ordenado por fecha y con estado, paciente sin citas (`[]`) y `/especialidades`.

**¿Y la regla de las 24 horas?** No la he podido caracterizar. Para que una cita esté a menos de 24 h tendría que empezar mañana, pero `reservar` rechaza el pasado y los fines de semana y exige horario de consulta: si la prueba se ejecuta un viernes por la tarde, «mañana» es sábado y la reserva falla; si se ejecuta a las 20:00, el hueco de mañana a esa hora está fuera de horario. El resultado dependería del día y la hora de ejecución: sería una **prueba no determinista**. La causa es `datetime.now()` dentro del servicio (líneas 80, 153 y 155). Se resolverá en la Parte G con un reloj inyectable.

### E.5 · La inyección SQL, de rojo a verde
- `test_historial_no_es_vulnerable_a_inyeccion_sql`: reserva una cita para `+34600111222` y pide `/pacientes/x' OR '1'='1/citas`. **E7a:** falla (la API devuelve la cita de otro paciente) y la evidencia termina con código 1.
- Corrección: `text("... WHERE telefono = :t ORDER BY inicio")` con `{"t": tel}`, como el resto de consultas del archivo. **E7b:** la prueba pasa. **E6:** la suite completa de caracterización sigue en verde: solo ha cambiado ese comportamiento, a propósito.
- El borrador del aviso de seguridad privado se ha actualizado con la versión corregida (1.0.0) y se ha cerrado.

### F · Revisión estructural y revisión de IA
- Mi revisión (8 comentarios con Conventional Comments: SRP, DIP, fuga de HTTP en el dominio, OCP con dos fuentes de verdad para la duración, DRY en el SMS, método largo, la inyección y la regla del solapamiento) y la auditoría de la revisión de Claude (17 comentarios: 12 correctos, 5 discutibles, 0 alucinaciones), con la prueba de cada clasificación, están en [`docs/revision-estructural.md`](revision-estructural.md). La respuesta íntegra está en E8.
- Lo más valioso de la IA: un defecto que yo no vi y que comprobé ejecutándolo, una fecha con zona horaria (`+01:00`) provoca un 500 en `reservar`.

**Qué me bloqueó:** nada técnico. La regla de las 24 h quedó sin prueba a propósito (E.4) hasta la Parte G.

## Sesión 3 (Partes G y H)

**Qué hice:** sustituí `ServicioCitas` por puertos y adaptadores en cinco commits (G.2 a G.6), con la caracterización en verde después de cada uno, borré el heredado (E9), escribí pruebas unitarias con dobles que se ejecutan con Docker parado (E10b), medí las dos suites (E10a) y convertí la arquitectura en tres contratos de import-linter que vi romperse a propósito (E11a) y cumplirse (E11b).

### G.2 · Las flechas rojas convertidas en puertos (✎)
Las tres flechas rojas del mapa de la Parte B (de `ServicioCitas` a algo que no es Python puro) son ahora tres puertos de `dominio/puertos.py`:
1. **PostgreSQL** → `RepositorioCitas` (adaptador `RepositorioCitasSQL`).
2. **Servidor SMTP / pasarela de SMS** → `Notificador` (adaptador `NotificadorSMTP`).
3. **Reloj del sistema** → `Reloj` (adaptador `RelojSistema`).

**¿Por qué el reloj es un puerto y no una llamada a `datetime.now()`?** Porque la hora es una entrada del sistema que no controlamos, igual que la base de datos: reglas como «no reservar en el pasado» o «cancelar con 24 h de antelación» dependen de ella. Si el dominio la lee directamente, el resultado de la prueba depende del momento en que se ejecuta (lo que me impidió probar la regla de las 24 h en la Parte E). Como puerto, en producción se inyecta `RelojSistema` y en las pruebas un `RelojFijo` (stub) que dice siempre «lunes 23/11/2026, 09:00», y la regla se prueba con valores límite exactos.

### G.5–G.6 · La red de seguridad decide
La caracterización pasó entera con la aplicación nueva y el heredado todavía en el repositorio, y otra vez después de `git rm src/citas_api/servicio_citas.py` (E9: `No such file or directory` y todos los casos en `passed`). Ruff y `ruff format --check` limpios. La V(G) máxima baja de 13 (`reservar`) a 8 (`validar_solicitud`, una función pura).

### G.7 · Pruebas unitarias con dobles
Fake (`RepositorioEnMemoria`), spy (`NotificadorEspia`) y stub (`RelojFijo`). Además de las dos de ejemplo: sin profesionales libres → `SinDisponibilidad` sin SMS; cancelar inexistente → `CitaNoEncontrada`; cancelar pasada; cancelar dos veces; el texto del SMS de cancelación; el historial normaliza espacios; y la **regla de las 24 h con valores límite**: 24 h 1 min (se permite), **exactamente 24 h (se permite, porque la regla es `inicio - ahora < 24 h` → rechazo, con `<` estricto)** y 23 h 59 min (se rechaza). `test_api.py` monta la app con `crear_app(Dependencias(...dobles...))` y comprueba la traducción a 404, 409 y 422. Todas pasan con Docker parado (E10b).

### G.8 · Tiempo de las suites (✎)
Medido con `scripts/medir_suites.sh` (cinco ejecuciones de cada suite, E10a):

| Suite | Pruebas | Media de las 5 ejecuciones | Tiempo por prueba |
|---|---|---|---|
| Caracterización (PostgreSQL + Mailpit) | 34 | 3.847 s | t_c = 113.2 ms |
| Unitarias (dobles, sin Docker) | 16 | 0.079 s | t_u = 4.9 ms |

**Cálculo paso a paso**
1. **Pregunta.** Con 400 pruebas, ¿cuánto tardaría la suite si todas fueran de caracterización y cuánto con una pirámide del 90 % de unitarias?
2. **Datos.** t_c = 113.2 ms/prueba; t_u = 4.9 ms/prueba; N = 400; f = 0,9.
3. **Fórmula.** T_todas = N × t_c. T_pirámide = f × N × t_u + (1 − f) × N × t_c.
4. **Sustitución.** T_todas = 400 × 113.2 ms = **45.28 s**. T_pirámide = 0,9 × 400 × 4.9 ms + 0,1 × 400 × 113.2 ms = 1.76 s + 4.53 s = **6.29 s**. Cociente = 45.28 / 6.29 = **7.2**.
5. **Comprobación de sentido.** El cociente está entre 1 (f = 0) y t_c / t_u ≈ 23 (f = 1), como debe.
6. **Interpretación y decisión.** Por tanto, una suite en pirámide es unas 7.2 veces más rápida, y el coste lo marcan las pocas pruebas de integración que quedan. La suite unitaria cumple el requisito de capacidad para ser probado del plan (RC-4: la suite unitaria se ejecuta sin servicios externos y en menos de 5 s): 16 pruebas en 0.079 s. Y la prueba de las 24 horas **ahora es determinista**: usa `RelojFijo`, no la hora real.

### H · Arquitectura como prueba (✎)
- `lint-imports` → `Contracts: 3 kept, 0 broken` (E11b).
- Prueba de fuego (E11a): añadí `import smtplib` y `from sqlalchemy import text` al principio de `dominio/modelos.py` y se rompieron **dos** contratos, código de salida 1.
- **¿Por qué se rompe también el de los casos de uso si no toqué `aplicacion/`?** Porque el contrato `forbidden` prohíbe los imports **directos e indirectos**: `citas_api.aplicacion.citas` importa `citas_api.dominio.modelos`, y `modelos` ahora importa `smtplib` y `sqlalchemy`; import-linter enseña la cadena completa `aplicacion.citas → dominio.modelos → smtplib`. Las dependencias transitivas son tan reales como las directas: un import en una capa interior contamina a todas las que dependen de ella, aunque nadie las haya tocado. Por eso la regla se comprueba sobre el grafo, no archivo por archivo.
- La decisión, sus alternativas (revisión manual, prueba propia con `ast`) y el riesgo de las excepciones con `ignore_imports` están en la ADR-0002.

**Qué me bloqueó:** nada. El punto delicado era conservar exactamente el orden de las validaciones y los textos de los SMS del heredado: las pruebas de caracterización comparan los mensajes literales, así que cualquier diferencia habría salido en rojo.

## Sesión 4 (Partes I y J)

**Qué hice:** puse en marcha G0 (pre-commit), G1 (pipeline con pytest, Semgrep y Trivy, acciones fijadas por SHA), G2 (SonarQube Cloud desde CI, con cobertura) y G3 (CODEOWNERS y el ruleset endurecido), demostré que cada uno bloquea lo que debe y cerré el plan v0.1 con la versión 1.0.0.

### I.1 · G0
`pre-commit install` y `pre-commit run --all-files` hasta dejar todos los hooks en «Passed». Cada `rev` está fijado por el SHA de 40 caracteres, con la versión en `# frozen:`: una etiqueta se puede mover, un SHA no.

### I.2–I.3 · G2 y G1
- Automatic Analysis desactivado; token `reservasalud-ci` (uno por proyecto, revocable por separado) guardado solo como secreto `SONAR_TOKEN`.
- Regla propia `.semgrep/reservasalud.yml`: `sqlalchemy.text($CONSULTA, ...)` salvo `sqlalchemy.text("...", ...)`. Convierte la inyección de la Parte E.5 en algo que no puede volver.
- **E13a:** el primer PR con el pipeline salió con tres jobs en verde y «G1 · SCA (Trivy)» en rojo por python-multipart 0.0.17: CVE-2024-53981, CVE-2026-24486, CVE-2026-42561, CVE-2026-53539.

### I.4 · La CVE que bloquea G1
`grep` no encontró ningún uso (`Form(`, `UploadFile`, `multipart`) en `src/`; entró en el commit `af6ec61` «wip justificantes» para una funcionalidad aplazada, y ningún paquete la requiere. La eliminé de `requirements.in`, regeneré el lockfile con `pip-compile --strip-extras`, la desinstalé y `pytest -q` siguió en verde. ADR-0003. Los cuatro checks pasaron a verde (E13b). El PR de Dependabot que la actualizaba, si estaba abierto, se cerró con un comentario que enlaza la ADR-0003.

**✎ Trivy frente a Dependabot.** Trivy en el pipeline avisa **en el momento del cambio** y **bloquea**: ningún PR con una CVE alta conocida entra en `main`, y el autor lo ve antes de pedir revisión. Pero solo mira cuando hay un PR o un push. Dependabot vigila **continuamente**: si mañana se publica una CVE de una dependencia que hoy está limpia, Trivy no dirá nada hasta el siguiente PR (que de repente fallará por algo que no ha tocado), mientras que Dependabot abre la alerta ese mismo día y propone el PR de actualización. Uno es una puerta; el otro, una guardia. Hacen falta los dos, y la decisión (actualizar, eliminar o aceptar) la toma el ingeniero.

### I.5 · G3 y la regla definitiva de main
CODEOWNERS con los dos propietarios y el ruleset «main protegida» endurecido: 1 aprobación, descartar aprobaciones obsoletas, revisión de code owner, aprobación del último push, conversaciones resueltas y los cuatro checks obligatorios con la rama al día.

### I.6 · Cada gate visto en rojo
| Gate | Prueba de fuego | Resultado | Evidencia |
|---|---|---|---|
| G0 | Token falso `ghp_…` generado al momento y añadido con `git add` | Gitleaks bloquea el commit (código ≠ 0) | E12a |
| G0 | `from sqlalchemy import text` en `dominio/modelos.py` | import-linter bloquea el commit (código ≠ 0) | E12b |
| G1 | `historial` con un f-string que mete el teléfono en el SQL, en un PR | «G1 · SAST (Semgrep)» falla con `sql-construida-con-cadenas` | E14a |
| G3 | PR inocuo sin aprobación | `gh pr merge` rechazado; `"reviewDecision": "REVIEW_REQUIRED"` | E14b, E14c |

Detalle de la prueba de G0 con el import: el import lleva `# noqa: F401` para que el hook de Ruff (`--fix`) no lo borre por estar sin usar; sin esa marca, Ruff lo habría eliminado antes de que import-linter lo viera y la prueba no demostraría el contrato. Los PR de prueba se cerraron sin fusionar y sus ramas se borraron.

### J · Cierre del plan y Release
- §7 del plan: G0 a G3 «Implantado» con su evidencia; §12 con la columna v1.0.0 medida: ratio de deuda 0.0 % (A), cobertura 99.3 %, V(G) máxima 8, 50 pruebas, contratos 3 kept, 0 broken y 0 CVE altas.
- `pyproject.toml` en 1.0.0; `bash scripts/verificar_lab2.sh` sin líneas FALTA salvo la E15, que por diseño se guarda después de publicar la Release.
- Release `v1.0.0` con notas generadas y el paquete `evidencias-lab2-E025.tar.gz` con su `.sha256` (E15).

**Qué me bloqueó:** nada que no estuviera previsto: el rojo de Trivy era el objetivo del Paso I.3.
