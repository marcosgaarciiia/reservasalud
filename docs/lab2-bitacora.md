# Bitácora del Lab 2 · ReservaSalud

Una entrada por sesión: qué hice, qué medí, qué me bloqueó y cómo lo resolví.
Aquí apunto las cifras que pide la guía; las evidencias están en `docs/evidencias/lab2/`.

## Sesión 1 (Partes 0 a C)

**Qué hice:** comprobé que tenía todo instalado, subí ReservaSalud con su historial a `marcosgaarciiia/reservasalud`, activé la plantilla de PR y Dependabot (cada uno con su Issue y su PR), invité a Tonsete como revisor, protegí `main` con un ruleset y guardé las primeras evidencias. Luego arranqué el servicio, reservé una cita, vi el SMS en Mailpit y medí cómo estaba el código con SonarQube Cloud, Ruff, el historial de Git y atacando yo mismo la API.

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
Tengo **Docker Compose v5.6.1**. La guía pide la 2.x o más nueva porque a partir de la v2 Compose va como plugin de Docker (`docker compose`, sin guion), y es la que entiende cosas que usa `compose.yaml` y el Makefile, como `depends_on` con `condition: service_healthy` (la API espera a que PostgreSQL esté sano) o `up --wait`. El `docker-compose` 1.x antiguo ya no se mantiene desde 2023. Mi Ubuntu trae otra versión de Python, así que creé el entorno virtual con `uv` y Python 3.12, que es la misma que usa el runner `ubuntu-24.04` del pipeline. Así lo que instalo yo es lo mismo que instala CI.

### Parte A · Repositorio, ruleset y evidencias
- Subí los 15 commits del equipo y la etiqueta `lab2-inicio` con `gh repo create … --push` y `git push origin --tags`.
- El PR de la plantilla y el de Dependabot salieron cada uno de su Issue y los fusioné con *Squash and merge*.
- Ruleset «main protegida»: activo, sin bypass, *Restrict deletions*, *Block force pushes* y *Require a pull request* con 0 aprobaciones de momento. **E2:** el push directo a `main` falla con `GH013: Repository rule violations found` y código de salida 1. **E2b:** sale `"name": "main protegida"` y `"enforcement": "active"`.

**✎ Elegid un cambio del repositorio. ¿Cómo comprobasteis que era correcto antes de integrarlo?** Elegí el PR `ci: configurar Dependabot para pip y github-actions`. Antes de fusionarlo miré en *Files changed* que el cambio era solo mover el archivo (`plantillas/dependabot.yml → .github/dependabot.yml`, 0 líneas cambiadas), que la configuración era la misma que en el Lab 1 (pip sin PR rutinarios con `open-pull-requests-limit: 0` y los parches de seguridad agrupados; github-actions cada semana) y que estaba en `.github/`, que es donde lo busca Dependabot. Después de fusionarlo, en *Insights → Dependency graph → Dependabot* ya aparecía como configurado. Como todavía no había pipeline, la única comprobación posible era mirar bien el diff y el resultado en GitHub.

### Parte B · Ponerlo en marcha (E3)
`make arrancar` (`docker compose up -d --build`) levanta PostgreSQL, Mailpit y la API en `http://localhost:18000` (los puertos son los normales + 10 000). La API no arranca hasta que PostgreSQL pasa su *healthcheck* (`pg_isready`), gracias al `depends_on` con `condition: service_healthy` de `compose.yaml`.

La primera E3 (19:53) salió vacía porque lancé las peticiones cuando la imagen de la API todavía se estaba construyendo. No la borré: esperé a que `/salud` respondiera y la repetí (es la segunda fila de E3 en el índice, con código 0). En la buena se ve que:
- La reserva de cardiología del martes 8/12 a las 11:00 devuelve `{"id":2,"profesional":"Dra. Lucía Ferrer",…,"fin":"2026-12-08T11:45:00"}`, o sea, **45 minutos** en cardiología (la de dermatología de las 10:00 acabó a las 10:30, 30 minutos).
- El historial de `600111444` devuelve esa cita con `"estado":"activa"`.
- En Mailpit hay un mensaje por reserva, para `600111444@sms.reservasalud.test` y `600111333@sms.reservasalud.test` (el teléfono va **sin espacios**), con el texto `ReservaSalud: cita de cardiologia el 08/12/2026 a las 11:00 con Dra. Lucía Ferrer. Ref. 2`.

**✎ Reglas de negocio de `reservar` y `cancelar`** (en el orden en que se comprueban; las saqué leyendo `servicio_citas.py` y probándolas contra la API):

| Método | Regla | Código | Mensaje (`detail`) |
|---|---|---|---|
| reservar | La especialidad tiene que existir (cardiologia, dermatologia, medicina_general) | 422 | Especialidad desconocida |
| reservar | Paciente y teléfono no vacíos | 422 | Faltan datos del paciente |
| reservar | Teléfono sin espacios: solo dígitos (con `+` opcional) y al menos 9 | 422 | Teléfono no válido |
| reservar | Fecha ISO que se pueda leer | 422 | Fecha no válida |
| reservar | No en el pasado (`inicio < datetime.now()`) | 422 | No se puede reservar en el pasado |
| reservar | De lunes a viernes | 422 | La consulta no abre en fin de semana |
| reservar | Minutos múltiplos de 15 y segundos a 0 | 422 | Las citas empiezan cada 15 minutos |
| reservar | Inicio entre 08:00 y 19:30, los dos incluidos | 422 | Fuera del horario de consulta |
| reservar | Duración: cardiología 45 min, el resto 30 | — | (campo `fin`) |
| reservar | Primer profesional de la especialidad (por id) sin otra cita activa **a la misma hora de inicio** | 409 si no queda ninguno | No hay profesionales libres |
| reservar | Si se crea: SMS «Cita confirmada» al teléfono sin espacios | 201 | — |
| cancelar | La cita tiene que existir | 404 | La cita no existe |
| cancelar | Tiene que estar activa | 409 | La cita ya estaba cancelada |
| cancelar | No puede haber pasado | 409 | La cita ya ha pasado |
| cancelar | Al menos 24 h de antelación (`inicio - now < 24 h` → rechazo) | 409 | Solo se puede cancelar con 24 horas de antelación |
| cancelar | Si se cancela: SMS «Cita cancelada» | 204 | — |

Probé tres solicitudes que se rechazan por motivos distintos:
```
{"detail":"Especialidad desconocida"}  [HTTP 422]
{"detail":"Fuera del horario de consulta"}  [HTTP 422]
{"detail":"Teléfono no válido"}  [HTTP 422]
```

**✎ Mapa de componentes (B.4).** curl/navegador → `main.py` (FastAPI) → `ServicioCitas` → { PostgreSQL · servidor SMTP (Mailpit) · reloj del sistema }. De `ServicioCitas` salen **tres flechas rojas** hacia cosas que no son Python puro: `create_engine` (PostgreSQL), `smtplib.SMTP` (Mailpit) y `datetime.now()` (el reloj). Lo que significa es que **no se puede probar `reservar` sin arrancar Docker**: el servicio crea sus dependencias dentro, así que no hay manera de pasarle una base de datos falsa, un SMS de mentira o una hora fija. Todas las pruebas acaban siendo de integración, lentas, y las que dependen de la hora no dan siempre el mismo resultado.

### Parte C · Diagnóstico

**C.1 · SonarQube Cloud (análisis automático de `main`, E4)**

| Medida | Valor | Qué os dice |
|---|---|---|
| Lines of Code | 622 | El análisis automático cuenta todo el repositorio (Python, `scripts/`, `plantillas/`, `compose.yaml`, `Dockerfile`), no solo `src/` |
| Maintainability rating y número de issues | **A**, 18 code smells (27 issues en total contando las 9 vulnerabilidades) | Los 18 code smells son `shell:S7688` en los scripts del profesor (`[` en vez de `[[`); en el Python no hay ninguno. La A no ve los problemas de diseño |
| Technical Debt | 36 min | Lo que costaría arreglar esos 18 avisos: casi nada |
| Technical Debt Ratio | 0,2 % | Muy por debajo del 5 % que marca la A (cálculo en C.4) |
| Security issues y Security Hotspots | 9 vulnerabilidades (**Security rating E**); 0 hotspots | La peor es `pythonsecurity:S3649` (BLOCKER), «SQL Injection via HTTP request in ServicioCitas.historial()», en la línea 179. El resto: contraseñas de PostgreSQL de desarrollo en `compose.yaml` y en la URL por defecto (`secrets:S6698`), `smtplib` sin STARTTLS (`python:S5332`, líneas 131 y 172), dos avisos del `pip install` del Dockerfile y dos `PASSWORD` en YAML |
| Duplications | 0,0 % | No hay bloques repetidos de más de 10 líneas; el código del SMS que se repite es más corto y no llega |

**C.2 · Ruff y la complejidad ciclomática**
`ruff check src` solo encuentra **un problema**: `B904` en la línea 79 (`raise` sin `from` dentro de un `except`). Curioso que el linter casi no se queje de un código que nadie quiere tocar.

**✎ Cálculo de V(G) de `cancelar`.**
1. Pregunta: ¿cuántos caminos independientes tiene `cancelar` y cuántas pruebas hacen falta como mínimo?
2. Datos: el código de `cancelar` (líneas 143 a 174). Cuento predicados.
3. Fórmula: V(G) = P + 1.
4. Sustitución: hay cuatro `if` (no existe, ya cancelada, ya pasada, menos de 24 h); el `with` y los `raise` no cuentan como decisiones. P = 4 → **V(G) = 4 + 1 = 5**.
5. Comprobación: Ruff dice lo mismo, `cancelar is too complex (5 > 1)` (E5).
6. Interpretación: harían falta al menos 5 pruebas para `cancelar`. **Sin poder controlar el reloj, hoy solo puedo escribir 3** (no existe, ya cancelada y cancelar con tiempo de sobra). «Ya ha pasado» y «menos de 24 h» comparan con `datetime.now()`, así que dependen de cuándo se ejecute la prueba.

**V(G) de `reservar` según Ruff: 13.** Para el código nuevo propongo **V(G) ≤ 10** por función, que es el umbral clásico de McCabe y el que trae Ruff por defecto (C901). Todas las funciones lo cumplen menos `reservar`, que es justo la que hay que partir. Con 5 tendría que trocear funciones de validación que se leen bien tal cual, y con algo más alto se colaría otra función como `reservar`.

**C.3 · Hotspots y bus factor (E5)**

| Archivo | Cambios (commits) | Suma de V(G) de sus funciones | Cambios × V(G) |
|---|---|---|---|
| `src/citas_api/servicio_citas.py` | 10 | 24 (`__init__` 1 + `crear_tablas` 3 + `reservar` 13 + `cancelar` 5 + `historial` 2) | **240** |
| `src/citas_api/main.py` | 3 | 5 (cinco rutas de V(G) 1) | 15 |

**✎** El hotspot es claramente `servicio_citas.py`: da **16 veces** más que `main.py` (240 frente a 15). De sus 10 cambios, **8 son de Marta Ruiz (80 %)** y 2 de Óscar Lema, o sea que casi todo lo que se sabe del archivo más complicado y más tocado está en la cabeza de una persona que se va. Eso es un **bus factor de 1** (Tema 2, §2.2): cuando se vaya nadie sabrá por qué las reglas son como son, y por eso nadie se atreve a tocarlo. Además, de los 15 mensajes de commit **solo 4 siguen Conventional Commits** (`fix: cardiología dura 45 minutos`, `docs: README`, `feat(dominio): módulo agenda…` y `chore: punto de partida del Lab 2`); el resto («hotfix horario hasta 19:30», «wip justificantes», «arreglo cancelar: 24h y SMS»…) no dice qué tipo de cambio es.

**C.4 · Ratio de deuda técnica (✎)**
1. **Pregunta.** ¿Qué parte de lo que costó escribir citas-api habría que gastar en quitarle la deuda técnica, y qué nota le corresponde?
2. **Datos.** L = 622 líneas (Lines of Code, C.1). D = 36 min (Technical Debt, C.1; ya viene en minutos). c = 30 min/línea.
3. **Fórmula.** Ratio = D / (c × L).
4. **Sustitución.** Ratio = 36 min / (30 min/línea × 622 líneas) = 36 / 18 660 = 0,00193 = **0,19 %**.
5. **Comprobación.** Está entre 0 % y 100 % y, redondeado (0,2 %), es lo mismo que el `sqale_debt_ratio` de la E4.
6. **Interpretación y decisión.** Sale una **A** (≤ 5 %), pero **no tiene nada que ver con el miedo que le tiene el equipo a este código**. SonarQube solo suma minutos de reglas sueltas (y aquí casi todos vienen de los scripts de shell). No le penaliza que una clase hable con tres sistemas externos, que `reservar` tenga V(G) 13, que el archivo sea un hotspot 16 veces mayor que el siguiente ni que el 80 % de los cambios sean de una persona. Por eso en el plan combino varias métricas (RC-n) en vez de fiarme solo de la A.

**C.5 · La inyección SQL**
`historial` monta la consulta con un f-string: `f" WHERE telefono = '{tel}' ORDER BY inicio"` (línea 182). Lo probé contra **mi API en local**:
- `/pacientes/600111333/citas` → solo la cita de dermatología de ese paciente (id 1).
- `/pacientes/x'%20OR%20'1'='1/citas` → **las dos citas, también la de cardiología de otro paciente (id 2)**. La comilla cierra la cadena del SQL y el `OR '1'='1'` hace que la condición sea siempre verdadera, así que cualquiera puede ver el historial médico de todos los pacientes. Con datos de salud esto es un problema serio de RGPD.

Lo documenté en un **aviso de seguridad privado** y no en un Issue público: `GHSA-45hv-8cqg-vwcv`, «Inyección SQL en el historial de pacientes», paquete `citas-api`, versiones afectadas `= 0.9`, CWE-89, sin explicar el ataque paso a paso.

**✎ Severidad y plazo.** **Alta**, CVSS 3.1 = **7,5** (`AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N`): se puede hacer por red, sin estar autenticado ni que nadie haga nada, con una sola petición, y deja ver datos de salud de todos los pacientes (confidencialidad alta). No permite cambiar ni borrar nada porque la consulta es un `SELECT`. El plan de ReservaSalud da 48 h para las críticas y 7 días para las altas, así que hay **7 días** para arreglarla. **¿La detectó SonarQube en C.1?** Sí: `pythonsecurity:S3649`, **BLOCKER**, «SQL Injection via HTTP request in ServicioCitas.historial()» en la línea 179, y es la que deja la seguridad en **E**. Pero ni el ratio de deuda (0,2 %, A) ni Ruff la señalan, y en el panel aparece mezclada con avisos de configuración de desarrollo. Hasta que no la leí y la reproduje no sabía que se podía explotar de verdad.

**Qué me bloqueó:** la primera E3 salió vacía porque hice las peticiones mientras se construía la imagen de la API. Lo arreglé esperando a que `GET /salud` respondiera y repitiendo la evidencia sin tocar la anterior. También tuve que crear el entorno con `uv venv -p 3.12` porque Ubuntu traía otra versión de Python.

## Sesión 2 (Partes D a F)

**Qué hice:** pasé la línea base al plan de ACS v0.1 (RC-1 a RC-6, gates G0–G6 y riesgos) y a la ADR-0001, y lo subí en un PR para que lo revisara Tonsete. Escribí las pruebas de caracterización (34 casos contando los parametrizados), arreglé la inyección SQL con una prueba que pasó de rojo a verde y revisé el servicio heredado con SOLID antes de auditar la revisión de un asistente de IA.

### D · Plan de ACS v0.1
- PR `docs(calidad): plan de ACS v0.1 y ADR-0001`, con Tonsete como revisor. Los umbrales los saqué de mi línea base de la sesión 1 y no del plan v3.2 de las diapositivas. Por ejemplo, el ratio de deuda del **código nuevo** ≤ 5 % (A) porque ahora ya es A y no tiene que empeorar, y V(G) ≤ 10 por función nueva porque `reservar` tiene 13.
- Hay un requisito que todavía no se puede medir (RC-6, el SLO de «Reservar cita»): se mide en el Lab 5.

### E.2 · Caracterización de la reserva
- 8 funciones de prueba en `test_reservar.py` (13 casos con los parametrizados): duración de cardiología (45 min) y del resto (30), asignación al siguiente profesional, 409 sin SMS, teléfono sin espacios, texto exacto del SMS y seis entradas no válidas con `parametrize`.
- **Comportamiento raro que dejé fijado a propósito:** dos citas de cardiología a las 10:00 y a las 10:15 van a la **misma** profesional (Dra. Lucía Ferrer), aunque la primera dura hasta las 10:45. El sistema solo mira la hora de inicio. Lo fijé en `test_cardiologia_a_las_10_y_a_las_10_15_van_a_la_misma_profesional`, con un comentario y su Issue. No lo arreglo en este laboratorio: si mezclo refactorizar con corregir, me salto el orden de Feathers.

### E.3 · Horario: partición de equivalencia y valores límite
La condición del heredado es `inicio.time() < time(8, 0) or inicio.time() > time(19, 30)` → rechazo. Como usa `<` y `>` estrictos, **las 08:00 y las 19:30 son válidas**.

| Clase de equivalencia de la hora de inicio | ¿Válida o no válida? | Representante elegido |
|---|---|---|
| Antes de abrir | No válida (422 «Fuera del horario de consulta») | 07:00 |
| Dentro del horario, en múltiplos de 15 minutos | Válida (201) | 12:00 |
| Después del último inicio permitido | No válida (422 «Fuera del horario de consulta») | 20:00 |
| Minuto que no es múltiplo de 15 | No válida (422 «Las citas empiezan cada 15 minutos») | 10:10 |
| Sábado o domingo | No válida (422 «La consulta no abre en fin de semana») | el sábado de dentro de dos semanas |

| Límite | Valor justo debajo | Valor en el límite | Valor justo encima |
|---|---|---|---|
| Apertura (08:00), con paso de 15 min | 07:45 → 422 | 08:00 → 201 | 08:15 → 201 |
| Último inicio (19:30), con paso de 15 min | 19:15 → 201 | 19:30 → 201 | 19:45 → 422 |

Las dos tablas están en `test_horario.py` como una prueba parametrizada con `ids` que se entienden (`EP-07:00-antes`, `BVA-19:45`…), más la del sábado. **Pregunta incómoda:** una cita de cardiología a las 19:30 acaba a las **20:15** y la API **la acepta** (201). La regla limita cuándo empieza la cita, no cuándo termina, así que el último paciente sale 45 minutos después de la hora límite. Lo apunto en el plan (§13) para el Lab 3.

### E.4 · Cancelación e historial
7 pruebas: cancelar con tiempo (204 y SMS «Cita cancelada» con su texto exacto), cancelar dos veces (409), cita que no existe (404), una cita cancelada deja libre el hueco, historial ordenado por fecha y con estado, paciente sin citas (`[]`) y `/especialidades`.

**¿Y la regla de las 24 horas?** No pude caracterizarla. Para tener una cita a menos de 24 h tendría que ser mañana, pero `reservar` no deja reservar en el pasado ni en fin de semana y exige horario de consulta. Si la prueba se ejecuta un viernes por la tarde, «mañana» es sábado y la reserva falla; si se ejecuta a las 20:00, mañana a esa hora está fuera de horario. El resultado cambiaría según el día y la hora en que se ejecute, o sea, sería una **prueba no determinista**. El culpable es `datetime.now()` dentro del servicio (líneas 80, 153 y 155). Se arregla en la Parte G con un reloj que se pueda inyectar.

### E.5 · La inyección SQL, de rojo a verde
- `test_historial_no_es_vulnerable_a_inyeccion_sql`: reserva una cita para `+34600111222` y pide `/pacientes/x' OR '1'='1/citas`. **E7a:** falla (la API devuelve la cita de otro paciente) y la evidencia acaba con código 1.
- El arreglo: `text("... WHERE telefono = :t ORDER BY inicio")` con `{"t": tel}`, igual que el resto de consultas del archivo. **E7b:** la prueba pasa. **E6:** toda la caracterización sigue en verde, así que solo ha cambiado ese comportamiento, que era lo que quería.
- Actualicé el aviso de seguridad privado con la versión corregida (1.0.0) y lo cerré.

### F · Revisión estructural y revisión de IA
- Mi revisión (8 comentarios con Conventional Comments: SRP, DIP, HTTP dentro del dominio, OCP con la duración en dos sitios, DRY en el SMS, método largo, la inyección y la regla del solapamiento) y la auditoría de la revisión de Claude (17 comentarios: 12 correctos, 5 discutibles, 0 alucinaciones), con la prueba de cada clasificación, están en [`docs/revision-estructural.md`](revision-estructural.md). La respuesta completa de la IA está en E8.
- Lo mejor que aportó la IA fue un fallo que yo no había visto y que comprobé ejecutándolo: si la fecha lleva zona horaria (`+01:00`), `reservar` devuelve un 500.

**Qué me bloqueó:** nada técnico. La regla de las 24 h se quedó sin prueba a propósito (E.4) hasta la Parte G.

## Sesión 3 (Partes G y H)

**Qué hice:** cambié `ServicioCitas` por puertos y adaptadores en cinco commits (G.2 a G.6), comprobando que la caracterización seguía en verde después de cada uno, y borré el heredado (E9). Después escribí pruebas unitarias con dobles que funcionan con Docker parado (E10b), medí las dos suites (E10a) y pasé la arquitectura a tres contratos de import-linter, que primero rompí a propósito (E11a) y luego dejé cumpliéndose (E11b).

### G.2 · Las flechas rojas convertidas en puertos (✎)
Las tres flechas rojas del mapa de la Parte B ahora son tres puertos en `dominio/puertos.py`:
1. **PostgreSQL** → `RepositorioCitas` (adaptador `RepositorioCitasSQL`).
2. **Servidor SMTP / pasarela de SMS** → `Notificador` (adaptador `NotificadorSMTP`).
3. **Reloj del sistema** → `Reloj` (adaptador `RelojSistema`).

**¿Por qué el reloj es un puerto y no una llamada a `datetime.now()`?** Porque la hora es una entrada que no controlamos, igual que la base de datos, y hay reglas como «no reservar en el pasado» o «cancelar con 24 h de antelación» que dependen de ella. Si el dominio la lee directamente, el resultado de la prueba depende de cuándo la ejecutes (por eso no pude probar la regla de las 24 h en la Parte E). Al hacerlo puerto, en producción se usa `RelojSistema` y en las pruebas un `RelojFijo` (stub) que siempre dice «lunes 23/11/2026, 09:00», y así puedo probar la regla con valores límite exactos.

### G.5–G.6 · La red de seguridad decide
La caracterización pasó entera con la aplicación nueva y el heredado todavía en el repositorio, y otra vez después de `git rm src/citas_api/servicio_citas.py` (E9: `No such file or directory` y todos los casos en `passed`). Ruff y `ruff format --check`, limpios. La V(G) máxima baja de 13 (`reservar`) a 8 (`validar_solicitud`, una función pura).

### G.7 · Pruebas unitarias con dobles
Fake (`RepositorioEnMemoria`), spy (`NotificadorEspia`) y stub (`RelojFijo`). Además de las dos de ejemplo hice: sin profesionales libres → `SinDisponibilidad` y sin SMS; cancelar una cita que no existe → `CitaNoEncontrada`; cancelar una que ya pasó; cancelar dos veces; el texto del SMS de cancelación; que el historial quita los espacios del teléfono; y la **regla de las 24 h con valores límite**: 24 h 1 min (se deja), **justo 24 h (se deja, porque la regla es `inicio - ahora < 24 h` → rechazo, con `<` estricto)** y 23 h 59 min (se rechaza). `test_api.py` monta la app con `crear_app(Dependencias(...dobles...))` y comprueba que los errores se traducen a 404, 409 y 422. Todas pasan con Docker parado (E10b).

### G.8 · Tiempo de las suites (✎)
Lo medí con `scripts/medir_suites.sh` (cinco ejecuciones de cada suite, E10a):

| Suite | Pruebas | Media de las 5 ejecuciones | Tiempo por prueba |
|---|---|---|---|
| Caracterización (PostgreSQL + Mailpit) | 34 | 3,847 s | t_c = 113,2 ms |
| Unitarias (dobles, sin Docker) | 16 | 0,079 s | t_u = 4,9 ms |

**Cálculo paso a paso**
1. **Pregunta.** Con 400 pruebas, ¿cuánto tardaría la suite si todas fueran de caracterización y cuánto con una pirámide del 90 % de unitarias?
2. **Datos.** t_c = 113,2 ms/prueba; t_u = 4,9 ms/prueba; N = 400; f = 0,9.
3. **Fórmula.** T_todas = N × t_c. T_pirámide = f × N × t_u + (1 − f) × N × t_c.
4. **Sustitución.** T_todas = 400 × 113,2 ms = **45,28 s**. T_pirámide = 0,9 × 400 × 4,9 ms + 0,1 × 400 × 113,2 ms = 1,76 s + 4,53 s = **6,29 s**. Cociente = 45,28 / 6,29 = **7,2**.
5. **Comprobación.** El cociente tiene que estar entre 1 (f = 0) y t_c / t_u ≈ 23 (f = 1), y lo está.
6. **Interpretación y decisión.** Con la pirámide la suite va unas 7 veces más rápida, y casi todo el tiempo se lo llevan las pocas pruebas de integración que quedan. La suite unitaria cumple RC-4 del plan (se ejecuta sin servicios externos y en menos de 5 s): 16 pruebas en 0,079 s. Y la prueba de las 24 horas **ya da siempre lo mismo**, porque usa `RelojFijo` y no la hora real.

### H · Arquitectura como prueba (✎)
- `lint-imports` → `Contracts: 3 kept, 0 broken` (E11b).
- Prueba de fuego (E11a): puse `import smtplib` y `from sqlalchemy import text` al principio de `dominio/modelos.py` y se rompieron **dos** contratos, con código de salida 1.
- **¿Por qué se rompe también el de los casos de uso si no toqué `aplicacion/`?** Porque el contrato `forbidden` prohíbe los imports **directos e indirectos**. `citas_api.aplicacion.citas` importa `citas_api.dominio.modelos`, y `modelos` ahora importa `smtplib` y `sqlalchemy`; import-linter enseña la cadena entera `aplicacion.citas → dominio.modelos → smtplib`. Una dependencia indirecta cuenta igual que una directa: si una capa de dentro importa algo prohibido, se contaminan todas las que dependen de ella aunque nadie las haya tocado. Por eso se comprueba sobre el grafo completo y no archivo a archivo.
- La decisión, las alternativas (revisar a mano o hacer una prueba propia con `ast`) y el riesgo de las excepciones con `ignore_imports` están en la ADR-0002.

**Qué me bloqueó:** nada. Lo más delicado fue mantener exactamente el orden de las validaciones y los textos de los SMS del heredado, porque las pruebas de caracterización comparan los mensajes tal cual y cualquier diferencia habría salido en rojo.

## Sesión 4 (Partes I y J)

**Qué hice:** monté G0 (pre-commit), G1 (pipeline con pytest, Semgrep y Trivy, con las acciones fijadas por SHA), G2 (SonarQube Cloud desde CI, con cobertura) y G3 (CODEOWNERS y el ruleset endurecido), comprobé que cada uno bloquea lo que tiene que bloquear y cerré el plan v0.1 con la versión 1.0.0.

### I.1 · G0
`pre-commit install` y `pre-commit run --all-files` hasta tener todos los hooks en «Passed». Cada `rev` está fijado por el SHA de 40 caracteres, con la versión en `# frozen:`, porque una etiqueta se puede mover y un SHA no.

### I.2–I.3 · G2 y G1
- Desactivé el Automatic Analysis y creé el token `reservasalud-ci` (uno por proyecto, para poder revocarlo por separado), guardado solo como secreto `SONAR_TOKEN`.
- Regla propia `.semgrep/reservasalud.yml`: avisa de `sqlalchemy.text($CONSULTA, ...)` salvo que sea `sqlalchemy.text("...", ...)` con un texto fijo. Así la inyección de la Parte E.5 no puede volver a colarse.
- **E13a:** el primer PR con el pipeline salió con tres jobs en verde y «G1 · SCA (Trivy)» en rojo por python-multipart 0.0.17: CVE-2024-53981, CVE-2026-24486, CVE-2026-42561 y CVE-2026-53539.

### I.4 · La CVE que bloquea G1
Con `grep` no encontré ningún uso (`Form(`, `UploadFile`, `multipart`) en `src/`. Entró en el commit `af6ec61` «wip justificantes» para una funcionalidad que se aplazó, y ningún otro paquete la necesita. La quité de `requirements.in`, regeneré el lockfile con `pip-compile --strip-extras`, la desinstalé y `pytest -q` siguió en verde. Lo explico en la ADR-0003. Los cuatro checks pasaron a verde (E13b). No había ningún PR de Dependabot abierto para esta dependencia, así que no hubo que cerrar nada.

**✎ Trivy frente a Dependabot.** Trivy en el pipeline avisa **justo cuando se hace el cambio** y además **bloquea**: ningún PR con una CVE alta conocida entra en `main`, y el autor lo ve antes de pedir la revisión. El problema es que solo mira cuando hay un PR o un push. Dependabot vigila **todo el rato**: si mañana sale una CVE de una dependencia que hoy está bien, Trivy no dirá nada hasta el siguiente PR (que fallará de repente por algo que no ha tocado), mientras que Dependabot abre la alerta ese mismo día y propone el PR para actualizar. Por eso hacen falta los dos, y la decisión (actualizar, quitar o aceptar el riesgo) la tomo yo, no la herramienta.

### I.5 · G3 y la regla definitiva de main
CODEOWNERS con los dos propietarios (Tonsete y yo) y el ruleset «main protegida» endurecido: 1 aprobación, se descartan las aprobaciones antiguas si hay cambios, revisión de code owner, aprobación del último push, conversaciones resueltas y los cuatro checks obligatorios con la rama al día.

### I.6 · Cada gate visto en rojo
| Gate | Prueba de fuego | Resultado | Evidencia |
|---|---|---|---|
| G0 | Token falso `ghp_…` generado en el momento y añadido con `git add` | Gitleaks bloquea el commit (código ≠ 0) | E12a |
| G0 | `from sqlalchemy import text` en `dominio/modelos.py` | import-linter bloquea el commit (código ≠ 0) | E12b |
| G1 | `historial` con un f-string que mete el teléfono en el SQL, en un PR | «G1 · SAST (Semgrep)» falla con `sql-construida-con-cadenas` | E14a |
| G3 | PR sin importancia y sin aprobación | `gh pr merge` rechazado; `"reviewDecision": "REVIEW_REQUIRED"` | E14b, E14c |

En la prueba de G0 con el import tuve que poner `# noqa: F401`, porque si no el hook de Ruff (`--fix`) lo borra por no usarse antes de que llegue import-linter, y la prueba no demostraría nada. Los PR de prueba los cerré sin fusionar y borré sus ramas.

### J · Cierre del plan y Release
- §7 del plan: G0 a G3 pasan a «Implantado» con su evidencia. §12 con la columna v1.0.0 medida: ratio de deuda 0,0 % (A), cobertura 99,3 %, V(G) máxima 8, 50 pruebas, contratos 3 kept, 0 broken y 0 CVE altas.
- `pyproject.toml` en 1.0.0. `bash scripts/verificar_lab2.sh` sin ninguna línea FALTA menos la E15, que se guarda después de publicar la Release (como dice la guía).
- Release `v1.0.0` con las notas generadas y el paquete `evidencias-lab2-E025.tar.gz` con su `.sha256` (E15).

### Revisiones a Tonsete (criterio 7)
Mis comentarios con Conventional Comments en el repositorio de Tonsete:
- https://github.com/Tonsete/reservasalud/pull/10#discussion_r4878523530
- https://github.com/Tonsete/reservasalud/pull/10#discussion_r4878543959
- https://github.com/Tonsete/reservasalud/pull/13#discussion_r4878608598
- https://github.com/Tonsete/reservasalud/pull/16#discussion_r4878889488
- https://github.com/Tonsete/reservasalud/pull/26#discussion_r4880990496
- https://github.com/Tonsete/reservasalud/pull/30#discussion_r4889230338
- https://github.com/Tonsete/reservasalud/pull/32#discussion_r4890887247

**Qué me bloqueó:** el rojo de Trivy estaba previsto (era el objetivo del Paso I.3). Lo que no estaba previsto fue que el 2 de diciembre GitHub Actions tuvo una incidencia y el pipeline del PR de los gates no arrancaba. Además, `gh run list --workflow calidad.yml` daba 404 porque el workflow todavía no estaba en `main`. Lo resolví esperando a que GitHub se recuperara y buscando la ejecución por rama y commit en vez de por nombre de workflow. Las evidencias E13 que habían salido vacías no las guardé. Para que se viera primero el rojo de Trivy y después el verde, quité de la rama el commit que eliminaba python-multipart (lo había subido antes de poder guardar la E13a) y lo volví a subir igual, así que en el PR #23 aparece un force-push (de `9b7c02f` a `0f82295`). Fue antes de que Tonsete lo revisara, y el contenido de ese commit es el mismo que el de `451552d`; lo expliqué en un comentario del PR.
