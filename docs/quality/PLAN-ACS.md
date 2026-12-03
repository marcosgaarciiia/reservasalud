# Plan de ACS · ReservaSalud · citas-api · v0.1

<!--
Estructura de las diapositivas 3.8.3 (contenido mínimo de cada sección) y 3.8.4
(extracto del plan v3.2 de ReservaSalud) del Tema 3.
Este documento explica el QUÉ y el PORQUÉ. El CÓMO ejecutable vive en el repositorio:
.github/workflows/, .pre-commit-config.yaml, pyproject.toml, sonar-project.properties...
Cada cambio de este plan se hace por Pull Request, como el código.
-->

| Versión | Fecha | Autor | Cambios |
|---|---|---|---|
| 0.0 | — | — | Plantilla vacía |
| 0.1 | 2026-12-01 | Autor (E025) | Primera versión para citas-api: alcance con la línea base de la Parte C, requisitos RC-1 a RC-6, normativa, roles, DoD, inicio de la estrategia de pruebas, gates G0–G6, seguridad, métricas, riesgos y revisión |
| 0.1.1 | 2026-12-03 | Autor (E025) | Cierre del Lab 2: G0–G3 implantados con evidencias (§7) y columna v1.0.0 medida (§12) |

## 1. Propósito, alcance y contexto  ·  Lab 2

**Producto.** `citas-api`, el servicio de reservas de ReservaSalud (SaaS de citas médicas para clínicas privadas en España). Expone cinco rutas HTTP: especialidades, reservar, cancelar, historial de un paciente y salud. Guarda las citas en PostgreSQL y avisa al paciente por SMS a través de una pasarela que convierte correos en mensajes.

**Usuarios.** Pacientes (a través de la web de la clínica), personal de recepción de las clínicas y, de forma indirecta, el equipo de producto que evoluciona el servicio. Los datos que trata (nombre, teléfono, especialidad y fecha de la cita) son **datos de salud**.

**Alcance de este plan.** Solo `citas-api` (repositorio `marcosgaarciiia/reservasalud`). Los servicios de pagos, portal y asistente de IA entran en el Lab 3.

**Línea base medida (Parte C, versión 0.9, commit de `lab2-inicio`).**

| Medida | Valor | Fuente |
|---|---|---|
| Líneas de código | 622 (todo el repositorio: Python, scripts, plantillas, `compose.yaml` y `Dockerfile`; el análisis automático no se limita a `src/`) | SonarQube Cloud, E4 |
| Deuda técnica | 36 min | SonarQube Cloud, E4 |
| Ratio de deuda técnica | 0,2 % → calificación A | SonarQube Cloud, E4 (y cálculo propio en la bitácora) |
| Vulnerabilidades / security hotspots | 9 (Security rating E; la más grave, `pythonsecurity:S3649` BLOCKER, la inyección SQL) / 0 | SonarQube Cloud, E4 |
| Duplicación | 0,0 % | SonarQube Cloud, E4 |
| V(G) máxima | 13 (`ServicioCitas.reservar`); `cancelar` 5 | Ruff C901, E5 |
| Hotspot | `servicio_citas.py`: 10 cambios × V(G) 24 = 240, frente a 15 de `main.py` (16 veces más) | Git × Ruff, E5 |
| Bus factor | 8 de los 10 cambios de `servicio_citas.py` (80 %) son de una sola persona | `git shortlog`, E5 |
| Pruebas automáticas | 1 (la de ejemplo) | `tests/` |
| Vulnerabilidad conocida | Inyección SQL en el historial (CWE-89, alta) | ataque propio (C.5), aviso de seguridad privado |

**Características críticas (ISO/IEC 25010:2023).** El plan de ReservaSalud (Tema 3, §3.8.4) marca seguridad, fiabilidad e interacción como críticas. Para `citas-api` añadimos **mantenibilidad**, porque es lo que el diagnóstico muestra que falla: un archivo que nadie se atreve a tocar, sin pruebas y con el 80 % del conocimiento en una persona.

**Requisitos de calidad medibles (GQM).**

| ID | Característica · subcaracterística (ISO/IEC 25010:2023) | Objetivo → pregunta | Requisito medible | Cómo se mide (evidencia) |
|---|---|---|---|---|
| RC-1 | Seguridad · Confidencialidad | Proteger los datos de salud → ¿hay vulnerabilidades altas abiertas? | 0 vulnerabilidades altas o críticas abiertas más allá del plazo de §8 | Semgrep y Trivy en G1, SonarQube Cloud en G2; avisos de seguridad privados |
| RC-2 | Mantenibilidad · Modularidad | Que la arquitectura no se degrade → ¿algún módulo depende de lo que no debe? | 0 contratos de arquitectura rotos en `main` | import-linter en G0 y G1 (E11b) |
| RC-3 | Mantenibilidad · Modificabilidad | No añadir deuda al cambiar → ¿el código nuevo empeora la base? | Ratio de deuda del **código nuevo** ≤ 5 % (A) y ninguna función nueva con V(G) > 10 | SonarQube Cloud («Sonar way») en G2; Ruff C901 con `max-complexity=10` en la revisión (§12) |
| RC-4 | Mantenibilidad · Capacidad para ser probado | Probar las reglas sin el mundo real → ¿se pueden probar sin servicios externos? | Toda regla de negocio tiene pruebas unitarias que se ejecutan **sin Docker**; la suite unitaria tarda < 5 s; cobertura del código nuevo ≥ 80 % | E10b (Docker parado), E10a (tiempo), G2 (cobertura) |
| RC-5 | Adecuación funcional · Corrección funcional | No romper lo que funciona → ¿se conserva el comportamiento al refactorizar? | 100 % de las pruebas de caracterización en verde en cada PR a `main` | G1 (job de pruebas), E6 y E9 |
| RC-6 | Fiabilidad · Disponibilidad | Que reservar funcione cuando el paciente lo necesita → ¿qué proporción de reservas válidas termina bien y a tiempo? | **Borrador, no medible todavía:** ≥ 99,5 % de las reservas válidas responden 201 en < 800 ms (p95), en ventanas de 30 días | SLO de «Reservar cita»; se medirá en el **Lab 5** con observabilidad |

Los umbrales salen de nuestra línea base, no del plan v3.2 de un producto maduro: el ratio actual ya es A y no debe empeorar; V(G) ≤ 10 porque la peor función tiene 13; y hoy hay 0 pruebas, así que el umbral de cobertura se aplica solo al código nuevo («Clean as You Code»).

## 2. Marco normativo  ·  Lab 2

- **RGPD (Reglamento (UE) 2016/679).** Los datos de citas médicas son de **categoría especial** (art. 9): requieren base jurídica reforzada, minimización, registro de actividades y, por el volumen y la sensibilidad, una evaluación de impacto (art. 35). Consecuencias para la calidad: **solo datos ficticios** en pruebas, capturas, evidencias e Issues; ningún dato personal en los registros (los SMS no se registran con su texto); y ningún dato real en los *prompts* a asistentes de IA. La inyección SQL de la Parte C habría sido una brecha notificable a la AEPD en 72 h (art. 33).
- **NIS2 (Directiva (UE) 2022/2555) y CRA (Reglamento (UE) 2024/2847).** Como en la Práctica 2: el CRA se aplica a productos con elementos digitales que se comercializan; un SaaS puro queda en general fuera, salvo que sea la solución de tratamiento remoto de un producto. En cambio, nuestros clientes son prestadores sanitarios (sector de alta criticidad de NIS2), así que ReservaSalud forma parte de **su cadena de suministro**: nos exigirán gestión de vulnerabilidades, plazos de corrección y evidencias. Este plan las cubre (§8, gates G1–G2 y aviso de seguridad privado).
- **AI Act (Reglamento (UE) 2024/1689).** La función del producto que **sugiere huecos** para citas la clasifica el plan del Tema 3 como de **riesgo mínimo**; si se presenta al paciente como un asistente conversacional, aplica la obligación de transparencia del art. 50. Esa clasificación se revisa en el Lab 3. Distinto de esa función es el **uso de asistentes de IA para desarrollar** (revisión de código, generación de pruebas): no es una función del producto; lo regula la política de la asignatura y se documenta en `docs/lab2-ia.md`.

## 3. Organización y roles  ·  Lab 2

| Actividad | Autor (E025) | Revisor asignado (Tonsete, code owner) | Profesor (Tech Lead) |
|---|---|---|---|
| Escribir el cambio y abrir el PR | **R / A** | I | — |
| Revisar y aprobar el PR (G3) | C | **R / A** | I |
| Fusionar en `main` | **R** | C | **A** |
| Cambiar el plan, los gates o los umbrales | **R** | C | **A** |
| Autorizar una excepción a un gate (break-glass) | R | I | **A** |
| Gestionar un aviso de seguridad (advisory) | **R** | I | **A** |

R = responsable, A = aprueba/rinde cuentas, C = consultado, I = informado. La propiedad del código la fija `.github/CODEOWNERS` (Parte I).

## 4. Objetivos de calidad (SLI, SLO y presupuesto de error)  ·  Lab 5
<!-- Se completa en el Lab 5. -->

## 5. Estándares y Definition of Done  ·  Lab 2

Un PR está terminado cuando:
1. Nace de un **Issue** enlazado (`Closes #N` o `Refs #N`) y trata **un solo motivo** (idealmente < 400 líneas).
2. El título y los commits siguen **Conventional Commits** (`feat`, `fix`, `refactor`, `test`, `docs`, `ci`, `build`, `chore`), en español o inglés pero coherentes.
3. La **plantilla de PR** está rellena: gates, impacto en la arquitectura, seguridad y evidencias.
4. **G0–G2 en verde**: pre-commit local, pipeline (pruebas, Ruff, import-linter, Semgrep, Trivy) y quality gate «Sonar way».
5. La **caracterización sigue en verde**, o el cambio de comportamiento es intencionado, está explicado y tiene su prueba.
6. Lo ha **aprobado un code owner** distinto del autor (G3), con las conversaciones resueltas.
7. El autor ha **verificado** el cambio (diff revisado, pruebas ejecutadas) **con independencia de la herramienta utilizada**: un cambio propuesto por un asistente de IA se integra con los mismos controles que uno escrito a mano.
8. Las decisiones de arquitectura tienen su **ADR** y las evidencias se guardan con `scripts/evidencia.sh`.

## 6. Estrategia de pruebas  ·  Lab 2 (inicio) y Lab 3

Objetivo: una **pirámide** (Tema 4, §4.2.5 y §4.2.6). La mayoría de las pruebas, **unitarias** de dominio y casos de uso con dobles (rápidas y deterministas, sin Docker); por encima, pruebas de **integración** de los adaptadores y de **caracterización** de la API contra PostgreSQL y Mailpit reales; y muy pocas de extremo a extremo. Hoy el punto de partida es una pirámide invertida: solo existen pruebas de caracterización, porque el código heredado no se puede probar de otra forma. Al terminar la refactorización (Parte G) se miden las dos suites (E10a) y se fija la proporción objetivo. Datos de prueba siempre ficticios y generados en cada prueba (la fixture vacía la base de datos). Cobertura y mutación se completan en el Lab 3.

## 7. Quality Gates  ·  Lab 2 (G0–G3), Lab 3 (G5), Lab 4 (G4), Lab 5 (G6)

Cada gate con sus cinco elementos (Tema 3, §3.4.2). Estado al cierre del Lab 2 (v1.0.0).

| Gate | Criterio | Umbral | Acción | Responsable | Evidencia | Estado |
|---|---|---|---|---|---|---|
| **G0** · pre-commit | Estilo y errores comunes, secretos y arquitectura antes de cada commit | Ruff sin errores y formato aplicado; 0 secretos (Gitleaks 8.30.1); 3/3 contratos de import-linter | Hard: el commit no se crea (`--no-verify` solo por break-glass) | Autor del cambio | `.pre-commit-config.yaml` (revs por SHA); E12a (Gitleaks bloquea un token), E12b (import-linter bloquea un import prohibido) | **Implantado** |
| **G1** · pipeline en cada PR | Build, Ruff, import-linter, pruebas con cobertura, SAST y SCA | Todas las pruebas en verde; 0 hallazgos de Semgrep (`p/python` + regla propia `sql-construida-con-cadenas`); 0 CVE altas o críticas con corrección en `requirements.txt` (Trivy 0.76.2) | Hard: check obligatorio del ruleset | Autor; el revisor comprueba | `.github/workflows/calidad.yml` (acciones por SHA); checks «G1 · Build, estilo, arquitectura y pruebas», «G1 · SAST (Semgrep)», «G1 · SCA (Trivy)»; E13a (Trivy en rojo), E13b (verde), E14a (Semgrep bloquea SQL con f-string) | **Implantado** |
| **G2** · SonarQube Cloud | Calidad del código nuevo («Clean as You Code») | Quality gate «Sonar way»: 0 issues nuevos, 100 % de hotspots nuevos revisados, cobertura del código nuevo ≥ 80 %, duplicación ≤ 3 % | Hard: `sonar.qualitygate.wait=true` hace fallar el check obligatorio | Autor; Tech Lead si se pide excepción | `sonar-project.properties`; check «G2 · SonarQube Cloud (Sonar way)»; E13b | **Implantado** |
| **G3** · revisión | Aprobación de un propietario del código distinto del autor | ≥ 1 aprobación de CODEOWNERS sobre el último push; conversaciones resueltas; rama al día; 4 checks en verde | Hard: ruleset «main protegida» sin bypass | Revisor asignado (code owner) | `.github/CODEOWNERS`; ruleset (E2b); E14b (fusión rechazada sin aprobación), E14c (`REVIEW_REQUIRED`) | **Implantado** |
| G4 · imagen y despliegue | Imagen firmada, SBOM y escaneo de la imagen | 0 CVE críticas en la imagen; firma verificada | Hard en el despliegue | Responsable de plataforma | — (Lab 4) | Planificado |
| G5 · pruebas avanzadas | Mutación y pruebas de extremo a extremo | Mutation score a definir con la línea base del Lab 3 | Soft al principio, hard después | Responsable de calidad | — (Lab 3) | Planificado |
| G6 · producción | SLO y presupuesto de error de «Reservar cita» | Disponibilidad y latencia del borrador de SLO (RC-6) | Congelación de cambios si se agota el presupuesto | Responsable de servicio | — (Lab 5) | Planificado |

**Procedimiento de excepción (break-glass):** solo el Tech Lead puede autorizar saltarse un gate, con un Issue que diga qué gate, por qué y hasta cuándo; el ruleset no tiene bypass, así que la excepción exige cambiar el ruleset y queda registrada en su historial.

## 8. Seguridad y cadena de suministro  ·  Lab 2 y Lab 4

**Plazos de corrección** (plan de ReservaSalud, Tema 3, §3.8.4): **crítica, 48 h**; **alta, 7 días**. Para media y baja proponemos 30 y 90 días, a confirmar por el Tech Lead.

**Divulgación.** Una vulnerabilidad nunca se describe en un Issue público: se documenta en un **aviso de seguridad privado** (GitHub Security Advisories) y se publica cuando está corregida. La inyección SQL del historial (CWE-89, alta, CVSS 7,5) se gestionó así.

**Controles al terminar el Lab 2:**
- Secretos: Gitleaks en G0; ningún secreto en el código (el token de SonarQube solo como secreto del repositorio).
- SAST: Semgrep (`p/python` y la regla propia `sql-construida-con-cadenas`) en G1; SonarQube Cloud en G2.
- SCA: Trivy en G1 (bloquea CVE altas y críticas con corrección) y Dependabot vigilando las dependencias y las acciones de forma continua.
- Cadena de suministro: versiones fijadas en `requirements.txt`, `requirements-dev.txt` y `compose.yaml`; acciones del pipeline y hooks de pre-commit fijados por **SHA**.
- Acceso: ruleset en `main` sin bypass, CODEOWNERS y mínimo privilegio en el `GITHUB_TOKEN` (`contents: read`).

## 9. Despliegue y gestión de cambios  ·  Lab 4

## 10. Observabilidad e incidentes  ·  Lab 5

## 11. Fiabilidad y resiliencia  ·  Lab 5

## 12. Métricas e informes  ·  Lab 2 (línea base) y Lab 5

Línea base de la Parte C (versión 0.9, código heredado) y valores medidos en el repositorio al cierre del Lab 2 (v1.0.0). Fuentes: SonarQube Cloud (API pública del proyecto `marcosgaarciiia/reservasalud`), Ruff, pytest, import-linter y Trivy.

| Métrica | Herramienta | Línea base 0.9 (E4, E5) | v1.0.0 (cierre del Lab 2) |
|---|---|---|---|
| Líneas de código | SonarQube Cloud | 622 | 388 |
| Deuda técnica (min) | SonarQube Cloud | 36 | 0 |
| Ratio de deuda técnica | SonarQube Cloud | 0.2 % (A) | 0.0 % (A) |
| Vulnerabilidades | SonarQube Cloud | 9 | 1 |
| Security hotspots | SonarQube Cloud | 0 | 0 |
| Duplicación | SonarQube Cloud | 0.0 % | 0.0 % |
| Cobertura | SonarQube Cloud (pytest-cov desde G1) | sin pruebas (0 %) | 99.3 % |
| V(G) máxima de una función | Ruff C901 | 13 (`reservar`) | 8 |
| Pruebas automáticas | pytest | 1 (ejemplo) | 50 (34 de caracterización, 16 unitarias) |
| Tiempo por prueba unitaria | `scripts/medir_suites.sh` (E10a) | — | 4.9 ms (113.2 ms las de caracterización) |
| Contratos de arquitectura | import-linter | no existían | 3 kept, 0 broken |
| CVE altas o críticas en dependencias | Trivy (G1) | 4 (CVE-2024-53981, CVE-2026-24486, CVE-2026-42561, CVE-2026-53539) en python-multipart 0.0.17 | 0 (E13b) |
| Hotspot del historial | Git × Ruff (E5) | `servicio_citas.py`: 10 × 24 = 240 | archivo eliminado; la lógica está repartida en dominio, aplicación y adaptadores |

Informe: los valores se actualizan en cada laboratorio en esta tabla, por PR, con la evidencia que los respalda.

## 13. Riesgos  ·  Lab 2

| # | Riesgo | Probabilidad | Impacto | Mitigación |
|---|---|---|---|---|
| R1 | **Bus factor 1**: Marta Ruiz hizo el 80 % de los cambios de `servicio_citas.py` y está a punto de irse; nadie más entiende el servicio | Alta | Alto | Pruebas de caracterización que fijan su comportamiento (Parte E); refactorización documentada en ADR; CODEOWNERS con dos propietarios y revisión obligatoria (G3) |
| R2 | **Romper el comportamiento al refactorizar** un código sin pruebas | Media | Alto | Caracterización antes de tocar nada; un commit por paso con la suite en verde; RC-5 en G1 |
| R3 | **Vulnerabilidad en una dependencia** publicada después de fusionar | Media | Alto | Dependabot continuo + Trivy en cada PR (G1); plazos de §8 |
| R4 | **Datos personales reales** en pruebas, evidencias, Issues o *prompts* a una IA (RGPD, datos de salud) | Baja | Muy alto | Solo datos ficticios (fixture `solicitud()`); Gitleaks en G0; revisión de evidencias antes de cada PR; nunca pegar datos reales en un asistente |
| R5 | **Reglas de negocio dudosas fijadas por la caracterización** (dos citas de cardiología solapadas van a la misma profesional; la última cita termina después del horario) | Alta (ya ocurre) | Medio | Issue abierto; se corrige en un PR aparte con su prueba (Lab 3), nunca durante la refactorización |

## 14. Mejora continua y revisión  ·  Lab 2

- **Frecuencia:** el plan se revisa al final de cada laboratorio (Labs 2 a 5) y siempre que cambie un gate o un umbral.
- **Quién aprueba:** el Tech Lead (profesor), con la revisión del code owner asignado.
- **Dónde queda el historial:** en este archivo, por PR (`git log -- docs/quality/PLAN-ACS.md`), con la tabla de versiones de arriba; las decisiones de arquitectura, en `docs/adr/`.
- **Revisión de umbrales:** los de RC-3 y RC-4 son un punto de partida; se ajustarán en el Lab 3 con las mediciones reales de la suite.
