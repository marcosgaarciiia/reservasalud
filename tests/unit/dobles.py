"""Dobles de prueba (diapositivas 4.3, «dobles de prueba»).

- RepositorioEnMemoria: un FAKE, una implementación real pero simplificada (un dict).
- NotificadorEspia: un SPY, registra las llamadas para comprobarlas después.
- RelojFijo: un STUB, devuelve siempre la hora que le digamos.
"""

from dataclasses import replace
from datetime import datetime

from citas_api.dominio.modelos import Cita, Profesional

PROFESIONALES = [
    Profesional(1, "Dra. Lucía Ferrer", "cardiologia"),
    Profesional(2, "Dr. Andrés Molina", "cardiologia"),
    Profesional(4, "Dr. Pablo Santos", "dermatologia"),
    Profesional(5, "Dra. Elena Vidal", "dermatologia"),
]


class RepositorioEnMemoria:
    def __init__(self, profesionales: list[Profesional] | None = None):
        self._profesionales = profesionales or PROFESIONALES
        self._citas: dict[int, Cita] = {}

    def profesionales_de(self, especialidad: str) -> list[Profesional]:
        return [p for p in self._profesionales if p.especialidad == especialidad]

    def citas_activas_de(self, profesional_id: int) -> list[Cita]:
        return [
            c
            for c in self._citas.values()
            if c.profesional.id == profesional_id and c.estado == "activa"
        ]

    def guardar(self, cita: Cita) -> Cita:
        guardada = replace(cita, id=len(self._citas) + 1)
        self._citas[guardada.id] = guardada
        return guardada

    def obtener(self, cita_id: int) -> Cita | None:
        return self._citas.get(cita_id)

    def actualizar(self, cita: Cita) -> None:
        self._citas[cita.id] = cita

    def historial(self, telefono: str) -> list[Cita]:
        return sorted(
            (c for c in self._citas.values() if c.telefono == telefono), key=lambda c: c.inicio
        )


class NotificadorEspia:
    def __init__(self) -> None:
        self.enviados: list[tuple[str, str, str]] = []

    def enviar(self, telefono: str, asunto: str, texto: str) -> None:
        self.enviados.append((telefono, asunto, texto))


class RelojFijo:
    def __init__(self, momento: datetime):
        self.momento = momento

    def ahora(self) -> datetime:
        return self.momento
