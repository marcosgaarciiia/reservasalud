# ADR-0001: Refactorizar citas-api a puertos y adaptadores

- **Estado:** aceptada
- **Fecha:** 2026-12-01
- **Decisores:** responsable de calidad de citas-api (autor), revisor asignado (code owner) y Tech Lead

## Contexto
`citas-api` 0.9 tiene toda la lógica en una clase, `ServicioCitas` (`src/citas_api/servicio_citas.py`, 201 líneas), que valida, persiste, asigna profesional, envía SMS y devuelve errores HTTP. Los datos de la Parte C:
- **Hotspot:** 10 de los 15 commits del repositorio tocan ese archivo, con una V(G) total de 24 → puntuación 240, 16 veces la de `main.py` (3 × 5 = 15) (E5).
- **Complejidad:** `reservar` tiene V(G) = 13 (Ruff C901, E5): harían falta al menos 13 pruebas para recorrerla.
- **Bus factor:** 8 de esos 10 cambios (80 %) son de una sola persona, que deja la empresa (E5).
- **Capacidad para ser probado:** el servicio crea su motor de PostgreSQL y su cliente SMTP y llama a `datetime.now()`; importar la aplicación ya exige una base de datos. No hay ni una prueba, y la regla de cancelar con 24 h de antelación no se puede probar de forma determinista.
- **SonarQube Cloud** le da un ratio de deuda de 0,2 % (calificación A, E4): el ratio no ve ninguno de los problemas anteriores, que son de diseño.

## Opciones consideradas
1. **Puertos y adaptadores (arquitectura hexagonal):** dominio puro (reglas y errores sin HTTP), casos de uso que reciben sus dependencias por el constructor, adaptadores para PostgreSQL, SMTP y el reloj, y una raíz de composición.
2. **Capas clásicas sin inversión de dependencias** (rutas → servicio → repositorio): separa responsabilidades, pero el servicio seguiría creando o importando su repositorio y su cliente SMTP; seguiríamos necesitando Docker para probar las reglas.
3. **No refactorizar y probar solo de extremo a extremo:** la red de caracterización basta para no romper nada, pero cada prueba cuesta lo que cuesta levantar PostgreSQL y Mailpit, la regla de las 24 h sigue sin poder probarse y el hotspot sigue concentrando todo el cambio.
4. **Reescribir desde cero:** riesgo alto de perder reglas implícitas (orden de las validaciones, textos de SMS, asignación por orden de id) que solo conoce quien se va.

## Decisión
Elegimos la opción 1, con la red de seguridad de la Parte E antes de tocar nada y en pasos pequeños (Feathers): dominio, casos de uso, adaptadores, raíz de composición y, por último, retirar el heredado, con la caracterización en verde después de cada paso. Es la D de SOLID aplicada a toda la aplicación: las reglas dependen de abstracciones (`RepositorioCitas`, `Notificador`, `Reloj`) y la tecnología se elige en un único sitio.

## Consecuencias
- **Positivas:** las reglas se prueban con dobles en milisegundos y sin Docker (RC-4); la regla de las 24 h pasa a ser determinista con un reloj fijo; cambiar de pasarela de SMS o de base de datos toca un adaptador; la arquitectura se puede convertir en una prueba (ADR-0002).
- **Negativas (lo que aceptamos pagar):** más archivos e indirección (de 2 módulos a 4 capas); el equipo tiene que aprender el patrón; durante la migración conviven dos implementaciones.
- **Cómo sabremos si nos equivocamos (indicadores y umbrales):** (a) si la suite unitaria no cumple RC-4 (< 5 s y sin Docker) o las pruebas de caracterización dejan de pasar tras el paso G.6; (b) si en los Labs 3 a 5 hace falta romper un contrato de arquitectura o añadir excepciones `ignore_imports` para entregar una funcionalidad; (c) si la V(G) máxima no baja de 13. Cualquiera de los tres nos obliga a revisar esta ADR.
