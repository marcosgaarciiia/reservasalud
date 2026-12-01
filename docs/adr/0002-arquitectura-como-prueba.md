# ADR-0002: Convertir la arquitectura en una prueba con import-linter

- **Estado:** aceptada
- **Fecha:** 2026-12-01
- **Decisores:** responsable de calidad de citas-api (autor) y revisor asignado (code owner)

## Contexto
La ADR-0001 decidió que el dominio no depende de la tecnología y que las dependencias apuntan hacia dentro (api → adaptadores → aplicación → dominio). Una decisión así se degrada sola: basta un `from sqlalchemy import text` en `dominio/` para que vuelva el acoplamiento que nos impedía probar sin Docker. En el código heredado, `servicio_citas.py` importaba a la vez FastAPI, SQLAlchemy y `smtplib` (líneas 8 a 13). La revisión manual no basta: en el historial, 8 de los 10 cambios del hotspot los hizo una sola persona (E5), sin revisión.

## Opciones consideradas
1. **Revisión manual en cada PR**: el revisor comprueba los imports. Coste cero de herramientas, pero depende de que alguien se fije y no detecta imports transitivos.
2. **Una prueba propia con el módulo `ast`** que recorra `src/` y falle ante imports prohibidos. Sin dependencias nuevas, pero hay que mantener nuestro propio analizador, que tampoco resolvería las dependencias transitivas sin construir el grafo completo.
3. **import-linter 2.17 con tres contratos** (capas, dominio sin frameworks, casos de uso sin tecnología), ejecutado en G0 (pre-commit) y en G1 (pipeline).
4. No hacer nada y confiar en la ADR-0001.

## Decisión
Elegimos la opción 3. import-linter construye el grafo completo de imports, incluidos los externos (`include_external_packages = true`), y por eso detecta las dependencias **transitivas**: en la prueba de fuego (E11a) añadimos `smtplib` y `sqlalchemy` solo en `dominio/modelos.py` y se rompieron dos contratos, también el de `aplicacion`, que no habíamos tocado, porque `aplicacion` importa `dominio.modelos`. Es configuración declarativa en `pyproject.toml`, revisable en un PR, y existe un equivalente conocido en Java (ArchUnit).

## Consecuencias
- **Positivas:** una dependencia prohibida falla en segundos en el commit (G0, E12b) y en el PR (G1), antes de llegar a la revisión; los contratos documentan la arquitectura de forma ejecutable.
- **Negativas (lo que aceptamos pagar):** una dependencia de desarrollo más; los contratos se pueden debilitar con `ignore_imports` o borrando un contrato, y eso no lo impide la herramienta.
- **Mitigación del riesgo anterior:** `pyproject.toml` está en CODEOWNERS (G3); toda excepción con `ignore_imports` exige una ADR que la justifique.
- **Cómo sabremos si nos equivocamos:** si en los Labs 3 a 5 aparece más de una excepción `ignore_imports` o hace falta desactivar un contrato para entregar, revisaremos la división en capas. Indicador: número de `ignore_imports` en `pyproject.toml` (umbral: 0 sin ADR).
