He leído la política de uso de IA de la asignatura.

# Declaración de uso de IA · Lab 2 · E025

Este archivo es voluntario (guía, §4.5). Lo uso como cuaderno de lo que hice con el asistente.

## Entrada 1

- **Herramienta:** Claude (Anthropic), en claude.ai, como agente con acceso a mi carpeta del laboratorio y a un navegador; los comandos se ejecutaron en mi Ubuntu (WSL2) mediante un script que preparó el agente.
- **Prompt (literal, copiado tal cual):** «realiza la práctica teniendo en cuenta los requisitos de entrega, la rubrica, si hay que ir haciendo capturas, etc, hazla en los menos pasos posibles, usa scripts si es necesario para no tener que ir paso a paso»
- **Código recibido (el fragmento, o la ruta del archivo donde está):** las pruebas de `tests/caracterizacion/` y `tests/unit/`, la refactorización de `src/citas_api/` (dominio, aplicación, adaptadores y api), la regla `.semgrep/reservasalud.yml` y los textos de `docs/` (plan, ADR, revisión estructural y bitácora). Partió de los fragmentos de la guía.
- **Dónde lo usé (parte, archivo o pregunta):** Partes B a J.
- **Propósito (para qué lo necesitaba):** hacer el laboratorio en pocos pasos, con un script que sigue el orden de la guía (Issue → rama → commit → PR) y guarda cada evidencia con `scripts/evidencia.sh`.
- **Qué hace (con mis palabras; línea a línea si es corto):** las pruebas de caracterización fijan lo que hacía la API heredada (respuestas y SMS); la refactorización separa reglas puras, casos de uso y adaptadores sin cambiar ese comportamiento; los dobles (fake, spy y stub) permiten probar la regla de las 24 horas sin reloj real ni Docker.
- **Evidencia de ejecución:** E6, E7a, E7b, E9, E10a, E10b, E11a y E11b en `docs/evidencias/lab2/`, y las ejecuciones del pipeline enlazadas en `INDICE.md`.

## Entrada 2

- **Herramienta:** Claude (Anthropic), en el chat de claude.ai.
- **Prompt (literal, copiado tal cual):** la instrucción del Paso F.2, copiada en la primera parte de `docs/evidencias/lab2/E8_revision-ia.md`.
- **Código recibido (el fragmento, o la ruta del archivo donde está):** no aplica (es una revisión, no código).
- **Dónde lo usé (parte, archivo o pregunta):** Parte F, segunda revisión.
- **Propósito (para qué lo necesitaba):** obtener la revisión de un asistente para auditarla.
- **Qué hace (con mis palabras; línea a línea si es corto):** 17 comentarios con línea, principio, gravedad y propuesta; los clasifiqué con pruebas en `docs/revision-estructural.md`.
- **Evidencia de ejecución:** E8 y la tabla de auditoría.
