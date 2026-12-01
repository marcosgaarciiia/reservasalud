Herramienta: Claude (Anthropic, modelo Claude Opus 5.5) · Fecha: 2026-12-01 · Medio: chat (no PR) · Archivo revisado: src/citas_api/servicio_citas.py en la etiqueta lab2-inicio (versión 0.9 heredada)

**Instrucción enviada (literal, Paso F.2):**

> Actúa como revisor senior de código Python. Revisa este archivo como si fuera un Pull Request.
> Para cada problema indica: línea, principio o regla que incumple, gravedad (alta, media, baja)
> y una propuesta concreta de cambio. Incluye diseño (SOLID), seguridad, pruebas y estilo.

---

**Respuesta íntegra del asistente (sin editar):**

# Revisión de `servicio_citas.py`

Resumen: el archivo funciona, pero concentra en una sola clase la validación, la persistencia, la asignación de profesionales, el envío de SMS y la traducción a HTTP. Hay una inyección SQL explotable en `historial` y varias decisiones que hacen el código difícil de probar. Ordeno los comentarios por gravedad.

## 1. Inyección SQL en `historial` — líneas 179-183 — Seguridad (CWE-89, OWASP A03) — **Alta**
La consulta se construye con un f-string: `f" WHERE telefono = '{tel}' ORDER BY inicio"`. El teléfono viene de la ruta `/pacientes/{telefono}/citas` sin validar, así que `x' OR '1'='1` devuelve las citas de todos los pacientes. Son datos de salud.
**Propuesta:** `text("... WHERE telefono = :t ORDER BY inicio")` con `{"t": tel}`, como el resto de consultas del archivo, y una prueba de regresión que envíe la cadena maliciosa.

## 2. La clase hace demasiadas cosas — `ServicioCitas` (líneas 29-200) — SRP — **Alta**
Valida datos, crea tablas, decide qué profesional atiende, guarda en PostgreSQL, compone y envía SMS y genera respuestas HTTP. Tiene al menos cinco motivos para cambiar.
**Propuesta:** separar reglas de negocio puras (validación, duración, asignación), casos de uso (reservar, cancelar, historial) y adaptadores (repositorio SQL, notificador SMTP).

## 3. Dependencias creadas dentro del constructor — líneas 31-38 — DIP — **Alta**
`create_engine(...)`, los parámetros SMTP y `crear_tablas()` se ejecutan en `__init__`. Además `main.py` instancia el servicio al importarse, así que importar la aplicación ya exige una base de datos viva. No hay forma de sustituir la base de datos ni el SMTP en una prueba.
**Propuesta:** inyectar por el constructor un repositorio y un notificador (interfaces/`Protocol`) y construir los concretos en una raíz de composición.

## 4. La lógica de negocio lanza `HTTPException` — líneas 70-111, 150-158 — separación de capas / DIP — **Media**
El servicio sabe que vive detrás de FastAPI: los códigos 404, 409 y 422 están dentro de las reglas. No se puede reutilizar la lógica desde otro canal (una cola, un CLI) ni probarla sin FastAPI.
**Propuesta:** excepciones de dominio (`DatosNoValidos`, `SinDisponibilidad`, `CitaNoEncontrada`…) y un único traductor a HTTP en la capa web.

## 5. Dependencia del reloj del sistema — líneas 80, 153 y 155 — DIP / capacidad de prueba — **Media**
`datetime.now()` aparece en `reservar` y dos veces en `cancelar`. La regla de las 24 horas no se puede probar de forma determinista: el resultado depende de la hora a la que se ejecute la prueba. Además las dos llamadas de `cancelar` pueden devolver instantes distintos.
**Propuesta:** un puerto `Reloj` inyectado (en pruebas, un reloj fijo) y leer la hora una sola vez por operación.

## 6. Dos fuentes de verdad para la duración — líneas 15 y 88-91 — DRY / OCP — **Media**
`DURACIONES` dice cuánto dura cada especialidad, pero `reservar` vuelve a decidirlo con un `if esp == "cardiologia"`. Si mañana se añade una especialidad de 60 minutos y solo se toca el diccionario, `/especialidades` diría 60 y la cita duraría 30.
**Propuesta:** `fin = inicio + timedelta(minutes=DURACIONES[esp])`.

## 7. Código de SMS duplicado — líneas 121-133 y 163-174 — DRY — **Media**
La construcción del `EmailMessage`, el dominio `@sms.reservasalud.test` y la secuencia `SMTP/send_message/quit` están copiados en `reservar` y `cancelar`.
**Propuesta:** un único `Notificador.enviar(telefono, asunto, texto)`.

## 8. La conexión SMTP no se cierra si falla el envío — líneas 131-133 y 172-174 — gestión de recursos — **Media**
Si `send_message` lanza una excepción, `s.quit()` no se ejecuta y la conexión queda abierta.
**Propuesta:** `with smtplib.SMTP(host, puerto, timeout=10) as s: s.send_message(msg)`.

## 9. El SMS se envía después de confirmar la transacción — líneas 93-133 — consistencia — **Media**
La cita se guarda (fin del `with self.engine.begin()`) y después se envía el SMS. Si el SMTP falla, el cliente recibe un 500 aunque la cita sí se ha creado; un reintento crearía una cita duplicada.
**Propuesta:** decidir explícitamente la política (por ejemplo, registrar el aviso en una tabla *outbox* y enviarlo de forma asíncrona) y documentarla.

## 10. Condición de carrera en la asignación de profesional — líneas 99-119 — concurrencia — **Media**
Se comprueba si el profesional está libre con un `SELECT count(*)` y después se inserta, sin bloqueo ni restricción única. Dos peticiones simultáneas a la misma hora pueden obtener el mismo profesional.
**Propuesta:** restricción `UNIQUE (profesional_id, inicio)` parcial para citas activas, o `SELECT ... FOR UPDATE` sobre el profesional.

## 11. La disponibilidad solo compara la hora de inicio — líneas 100-106 — corrección funcional — **Media**
`inicio = :i` no detecta solapamientos: una cita de cardiología a las 10:00 (45 min) y otra a las 10:15 se asignan al mismo profesional.
**Propuesta:** comprobar solapamiento de intervalos: `inicio < :fin AND fin > :inicio`.

## 12. Consultas N+1 en `historial` — líneas 186-190 — rendimiento — **Baja**
Por cada cita se lanza otra consulta para obtener el nombre del profesional.
**Propuesta:** un `JOIN` con `profesionales` en la consulta principal.

## 13. `raise` sin `from` dentro de `except` — línea 79 — Ruff B904 — **Baja**
Se pierde la cadena de excepciones (`ValueError` original).
**Propuesta:** `raise HTTPException(...) from exc`.

## 14. Fechas sin zona horaria — líneas 77, 80 y columnas `TIMESTAMP` — corrección / estilo — **Baja**
`datetime.fromisoformat` acepta fechas con y sin zona, y `datetime.now()` es local. Una solicitud con `+01:00` provocaría `TypeError` al compararla con un `datetime` sin zona (500).
**Propuesta:** normalizar a fechas con zona (`zoneinfo("Europe/Madrid")`) o rechazar explícitamente las fechas con zona; usar `TIMESTAMPTZ`.

## 15. Sin anotaciones de tipo y `datos` como `dict` — líneas 67, 143 y 176 — estilo / mantenibilidad — **Baja**
`reservar(self, datos)` recibe un diccionario sin tipo; los errores de clave solo aparecen en ejecución.
**Propuesta:** anotar los métodos y recibir los campos (o un modelo) en lugar de un `dict`.

## 16. Concatenación de cadenas para componer mensajes — líneas 127-129 y 168-170 — estilo — **Baja**
**Propuesta:** f-strings, más legibles: `f"ReservaSalud: cita de {esp} el {inicio:%d/%m/%Y} a las {inicio:%H:%M} ..."`.

## 17. `crear_tablas` en tiempo de arranque — líneas 40-65 — operaciones — **Baja**
Crear el esquema desde la aplicación impide versionar migraciones y da problemas si arrancan varias réplicas a la vez.
**Propuesta:** migraciones con Alembic ejecutadas en el despliegue.

## Pruebas
No hay ninguna prueba automática del servicio. Antes de aplicar cualquiera de estos cambios recomiendo pruebas de caracterización de `reservar`, `cancelar` e `historial` contra PostgreSQL y Mailpit, y, tras inyectar dependencias, pruebas unitarias con dobles (repositorio en memoria, notificador espía, reloj fijo).
