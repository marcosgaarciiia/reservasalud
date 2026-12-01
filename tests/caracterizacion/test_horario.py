"""Horario de consulta (Parte E.3): partición de equivalencia y valores límite."""

from datetime import timedelta

import pytest

from tests.caracterizacion.conftest import dia_laborable, solicitud

FUERA = "Fuera del horario de consulta"

# (hora, minuto, código esperado, detalle esperado o None si se acepta)
CASOS = [
    # Partición de equivalencia: un representante por clase
    (7, 0, 422, FUERA),  # antes de la apertura
    (12, 0, 201, None),  # dentro del horario, múltiplo de 15
    (20, 0, 422, FUERA),  # después del último inicio
    (10, 10, 422, "Las citas empiezan cada 15 minutos"),  # minuto no múltiplo de 15
    # Valores límite de la apertura (08:00, paso de 15 min)
    (7, 45, 422, FUERA),
    (8, 0, 201, None),
    (8, 15, 201, None),
    # Valores límite del último inicio (19:30, paso de 15 min)
    (19, 15, 201, None),
    (19, 30, 201, None),
    (19, 45, 422, FUERA),
]


@pytest.mark.parametrize(
    ("hora", "minuto", "codigo", "detalle"),
    CASOS,
    ids=[
        "EP-07:00-antes",
        "EP-12:00-dentro",
        "EP-20:00-despues",
        "EP-10:10-no-multiplo",
        "BVA-07:45",
        "BVA-08:00",
        "BVA-08:15",
        "BVA-19:15",
        "BVA-19:30",
        "BVA-19:45",
    ],
)
def test_horario_de_inicio(cliente, hora, minuto, codigo, detalle):
    inicio = dia_laborable(hora=hora, minuto=minuto)

    r = cliente.post("/citas", json=solicitud(inicio=inicio.isoformat()))

    assert r.status_code == codigo
    if detalle is not None:
        assert r.json() == {"detail": detalle}


def test_sabado_no_se_atiende(cliente):
    d = dia_laborable(dias_vista=14)
    sabado = d + timedelta(days=5 - d.weekday())

    r = cliente.post("/citas", json=solicitud(inicio=sabado.isoformat()))

    assert sabado.weekday() == 5
    assert r.status_code == 422
    assert r.json() == {"detail": "La consulta no abre en fin de semana"}


def test_cardiologia_a_las_19_30_termina_a_las_20_15_y_se_acepta(cliente):
    # Pregunta incómoda: el último inicio es 19:30, pero el horario no limita el FIN.
    # Una cita de cardiología (45 min) a las 19:30 termina a las 20:15 y la API la acepta.
    inicio = dia_laborable(hora=19, minuto=30)

    r = cliente.post(
        "/citas", json=solicitud(especialidad="cardiologia", inicio=inicio.isoformat())
    )

    assert r.status_code == 201
    assert r.json()["fin"] == inicio.replace(hour=20, minute=15).isoformat()
