# ADR-0003: Eliminar python-multipart, sin uso y con cuatro CVE altas

- **Estado:** aceptada
- **Fecha:** 2026-12-01
- **Decisores:** responsable de calidad de citas-api (autor) y revisor asignado (code owner)

## Contexto
En el primer PR con el pipeline (Paso I.3), el job «G1 · SCA (Trivy)» bloqueó la fusión: `python-multipart 0.0.17` tiene cuatro vulnerabilidades altas con corrección disponible, la más antigua CVE-2024-53981 (evidencia E13a). Según el plan (§8), una vulnerabilidad alta se corrige en 7 días.

Antes de decidir comprobamos si el código la usa (Paso I.4):
- `grep -rn "multipart\|Form(\|UploadFile" src/` no encuentra nada: ninguna ruta usa formularios ni subidas de archivos.
- `git log -- requirements.in` muestra que entró en el commit `af6ec61` «wip justificantes» (Marta Ruiz, 2026-02-09), para una funcionalidad de justificantes médicos que se aplazó y nunca llegó al código; el propio `requirements.in` lo anota.
- `pip show python-multipart` no lista ningún paquete que la requiera.

## Opciones consideradas
1. **Actualizarla** a una versión corregida (lo que propone Dependabot). Cierra las CVE, pero mantiene una dependencia que no usamos y que seguirá generando avisos.
2. **Eliminarla** de `requirements.in` y regenerar el lockfile con `pip-compile --strip-extras`.
3. **Aceptar el riesgo** documentándolo (VEX `not_affected`, «vulnerable_code_not_in_execute_path»), porque ningún endpoint procesa multipart.

## Decisión
Elegimos la opción 2. Una dependencia que no se usa solo aporta superficie de ataque y trabajo de mantenimiento; eliminarla corrige la causa y no el síntoma. No había ningún PR de Dependabot abierto para esta dependencia, así que no hubo que cerrar nada: la herramienta propone y el ingeniero decide.

## Consecuencias
- **Positivas:** G1 vuelve a verde (E13b); el lockfile pierde un paquete; las alertas de Dependabot se cierran solas al fusionar, porque la dependencia ya no está en `requirements.txt`.
- **Negativas (lo que aceptamos pagar):** si se retoma la funcionalidad de justificantes, habrá que volver a añadir la dependencia en una versión corregida, con su revisión de SCA.
- **Cómo sabremos si nos equivocamos:** si alguna prueba o ruta falla al desinstalarla (`pip uninstall` + `pytest -q` en verde en el Paso I.4 dice que no), o si un PR futuro necesita `Form(` o `UploadFile`; en ese caso, nueva ADR.
