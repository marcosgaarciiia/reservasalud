"""Adaptador de persistencia con SQLAlchemy Core sobre PostgreSQL."""

from dataclasses import replace

from sqlalchemy import Engine, Row, text

from citas_api.dominio.modelos import Cita, Profesional

PROFESIONALES = [
    ("Dra. Lucía Ferrer", "cardiologia"),
    ("Dr. Andrés Molina", "cardiologia"),
    ("Dra. Carmen Ibáñez", "cardiologia"),
    ("Dr. Pablo Santos", "dermatologia"),
    ("Dra. Elena Vidal", "dermatologia"),
    ("Dr. Javier Ortega", "medicina_general"),
    ("Dra. Nuria Campos", "medicina_general"),
    ("Dr. Sergio Prieto", "medicina_general"),
]

# Consultas como literales fijos: los valores externos viajan siempre como parámetros (:v).
_CITAS_ACTIVAS_DE = text(
    "SELECT c.id, c.paciente, c.telefono, c.especialidad, c.inicio, c.fin, c.estado,"
    " p.id AS pid, p.nombre AS pnombre, p.especialidad AS pesp"
    " FROM citas c JOIN profesionales p ON p.id = c.profesional_id"
    " WHERE c.profesional_id = :v AND c.estado = 'activa' ORDER BY c.inicio, c.id"
)
_CITA_POR_ID = text(
    "SELECT c.id, c.paciente, c.telefono, c.especialidad, c.inicio, c.fin, c.estado,"
    " p.id AS pid, p.nombre AS pnombre, p.especialidad AS pesp"
    " FROM citas c JOIN profesionales p ON p.id = c.profesional_id WHERE c.id = :v"
)


def _cita_de_fila(f: Row) -> Cita:
    return Cita(
        f.id,
        Profesional(f.pid, f.pnombre, f.pesp),
        f.paciente,
        f.telefono,
        f.especialidad,
        f.inicio,
        f.fin,
        f.estado,
    )


class RepositorioCitasSQL:
    def __init__(self, engine: Engine):
        self._engine = engine

    def crear_esquema(self) -> None:
        """Crea las tablas y los profesionales si no existen (el mismo SQL que el heredado)."""
        with self._engine.begin() as conn:
            conn.execute(
                text(
                    "CREATE TABLE IF NOT EXISTS profesionales ("
                    " id SERIAL PRIMARY KEY, nombre TEXT NOT NULL,"
                    " especialidad TEXT NOT NULL)"
                )
            )
            conn.execute(
                text(
                    "CREATE TABLE IF NOT EXISTS citas ("
                    " id SERIAL PRIMARY KEY,"
                    " profesional_id INTEGER NOT NULL REFERENCES profesionales(id),"
                    " paciente TEXT NOT NULL, telefono TEXT NOT NULL,"
                    " especialidad TEXT NOT NULL, inicio TIMESTAMP NOT NULL,"
                    " fin TIMESTAMP NOT NULL, estado TEXT NOT NULL DEFAULT 'activa')"
                )
            )
            n = conn.execute(text("SELECT count(*) FROM profesionales")).scalar()
            if n == 0:
                for nombre, esp in PROFESIONALES:
                    conn.execute(
                        text("INSERT INTO profesionales (nombre, especialidad) VALUES (:n, :e)"),
                        {"n": nombre, "e": esp},
                    )

    def profesionales_de(self, especialidad: str) -> list[Profesional]:
        with self._engine.connect() as conn:
            filas = conn.execute(
                text(
                    "SELECT id, nombre, especialidad FROM profesionales"
                    " WHERE especialidad = :e ORDER BY id"
                ),
                {"e": especialidad},
            ).all()
        return [Profesional(f.id, f.nombre, f.especialidad) for f in filas]

    def citas_activas_de(self, profesional_id: int) -> list[Cita]:
        with self._engine.connect() as conn:
            filas = conn.execute(_CITAS_ACTIVAS_DE, {"v": profesional_id}).all()
        return [_cita_de_fila(f) for f in filas]

    def guardar(self, cita: Cita) -> Cita:
        with self._engine.begin() as conn:
            nuevo_id = conn.execute(
                text(
                    "INSERT INTO citas (profesional_id, paciente, telefono, especialidad,"
                    " inicio, fin, estado) VALUES (:p, :pa, :t, :e, :i, :f, :s) RETURNING id"
                ),
                {
                    "p": cita.profesional.id,
                    "pa": cita.paciente,
                    "t": cita.telefono,
                    "e": cita.especialidad,
                    "i": cita.inicio,
                    "f": cita.fin,
                    "s": cita.estado,
                },
            ).scalar_one()
        return replace(cita, id=nuevo_id)

    def obtener(self, cita_id: int) -> Cita | None:
        with self._engine.connect() as conn:
            fila = conn.execute(_CITA_POR_ID, {"v": cita_id}).first()
        return None if fila is None else _cita_de_fila(fila)

    def actualizar(self, cita: Cita) -> None:
        with self._engine.begin() as conn:
            conn.execute(
                text("UPDATE citas SET estado = :s WHERE id = :id"),
                {"s": cita.estado, "id": cita.id},
            )

    def historial(self, telefono: str) -> list[Cita]:
        # Consulta parametrizada: el teléfono viaja como dato (:t), nunca como parte del SQL.
        # Se conserva la forma de la versión heredada: una consulta por cita para el profesional.
        with self._engine.connect() as conn:
            filas = conn.execute(
                text(
                    "SELECT id, profesional_id, paciente, telefono, especialidad, inicio, fin,"
                    " estado FROM citas WHERE telefono = :t ORDER BY inicio"
                ),
                {"t": telefono},
            ).all()
            resultado = []
            for f in filas:
                p = conn.execute(
                    text("SELECT id, nombre, especialidad FROM profesionales WHERE id = :id"),
                    {"id": f.profesional_id},
                ).one()
                resultado.append(
                    Cita(
                        f.id,
                        Profesional(p.id, p.nombre, p.especialidad),
                        f.paciente,
                        f.telefono,
                        f.especialidad,
                        f.inicio,
                        f.fin,
                        f.estado,
                    )
                )
        return resultado
