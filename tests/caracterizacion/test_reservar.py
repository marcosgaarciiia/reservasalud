"""Caracterización de la reserva (Parte E.2): fija lo que citas-api HACE hoy, sea o no correcto."""

from datetime import timedelta

import pytest

from tests.caracterizacion.conftest import dia_laborable, solicitud


def test_cardiologia_dura_45_minutos(cliente):
    inicio = dia_laborable(hora=9)

    r = cliente.post(
        "/citas", json=solicitud(especialidad="cardiologia", inicio=inicio.isoformat())
    )

    assert r.status_code == 201
    assert r.json()["fin"] == inicio.replace(minute=45).isoformat()
    assert r.json()["profesional"] == "Dra. Lucía Ferrer"


def test_otras_especialidades_duran_30_minutos(cliente):
    inicio = dia_laborable(hora=11)

    r = cliente.post(
        "/citas", json=solicitud(especialidad="medicina_general", inicio=inicio.isoformat())
    )

    assert r.status_code == 201
    assert r.json()["fin"] == inicio.replace(minute=30).isoformat()
    assert r.json()["profesional"] == "Dr. Javier Ortega"


def test_hora_ocupada_asigna_el_siguiente_profesional(cliente):
    inicio = dia_laborable(hora=10).isoformat()

    primera = cliente.post("/citas", json=solicitud(inicio=inicio, telefono="600111001"))
    segunda = cliente.post("/citas", json=solicitud(inicio=inicio, telefono="600111002"))

    assert (primera.status_code, segunda.status_code) == (201, 201)
    assert [primera.json()["profesional"], segunda.json()["profesional"]] == [
        "Dr. Pablo Santos",
        "Dra. Elena Vidal",
    ]


def test_todos_ocupados_devuelve_409_sin_sms(cliente, buzon_sms):
    inicio = dia_laborable(hora=10).isoformat()
    for tel in ("600111001", "600111002"):
        cliente.post("/citas", json=solicitud(inicio=inicio, telefono=tel))
    buzon_sms.limpiar()

    r = cliente.post("/citas", json=solicitud(inicio=inicio, telefono="600111003"))

    assert r.status_code == 409
    assert r.json() == {"detail": "No hay profesionales libres"}
    assert buzon_sms.mensajes() == []


def test_telefono_con_espacios_se_normaliza(cliente, buzon_sms):
    r = cliente.post("/citas", json=solicitud(telefono="+34 600 111 222"))

    assert r.status_code == 201
    assert buzon_sms.mensajes()[0]["para"] == "34600111222@sms.reservasalud.test"


def test_texto_exacto_del_sms_de_confirmacion(cliente, buzon_sms):
    inicio = dia_laborable(hora=12, minuto=15)

    r = cliente.post("/citas", json=solicitud(inicio=inicio.isoformat()))

    assert r.status_code == 201
    assert buzon_sms.mensajes() == [
        {
            "para": "34600111222@sms.reservasalud.test",
            "asunto": "Cita confirmada",
            "texto": f"ReservaSalud: cita de dermatologia el {inicio:%d/%m/%Y} a las 12:15"
            f" con Dr. Pablo Santos. Ref. {r.json()['id']}",
        }
    ]


@pytest.mark.parametrize(
    ("cambios", "detalle"),
    [
        ({"especialidad": "traumatologia"}, "Especialidad desconocida"),
        ({"paciente": ""}, "Faltan datos del paciente"),
        ({"telefono": "60011"}, "Teléfono no válido"),
        ({"telefono": "600-111-222"}, "Teléfono no válido"),
        ({"inicio": "el lunes a las diez"}, "Fecha no válida"),
        ({"inicio": "2020-01-06T10:00:00"}, "No se puede reservar en el pasado"),
    ],
    ids=[
        "especialidad-desconocida",
        "paciente-vacio",
        "telefono-corto",
        "telefono-con-guiones",
        "fecha-ilegible",
        "fecha-pasada",
    ],
)
def test_datos_no_validos_devuelven_422_sin_sms(cliente, buzon_sms, cambios, detalle):
    r = cliente.post("/citas", json=solicitud(**cambios))

    assert r.status_code == 422
    assert r.json() == {"detail": detalle}
    assert buzon_sms.mensajes() == []


def test_cardiologia_a_las_10_y_a_las_10_15_van_a_la_misma_profesional(cliente):
    # COMPORTAMIENTO SOSPECHOSO, fijado a propósito (Issue #9):
    # la cita de las 10:00 dura 45 min (hasta las 10:45), pero la de las 10:15 se asigna
    # a la MISMA profesional, porque el sistema solo comprueba si coincide la hora de inicio,
    # no si los intervalos se solapan. No se corrige en el Lab 2: aquí se caracteriza.
    diez = dia_laborable(hora=10)
    diez_y_cuarto = diez + timedelta(minutes=15)

    a = cliente.post("/citas", json=solicitud(especialidad="cardiologia", inicio=diez.isoformat()))
    b = cliente.post(
        "/citas",
        json=solicitud(
            especialidad="cardiologia", inicio=diez_y_cuarto.isoformat(), telefono="600111999"
        ),
    )

    assert (a.status_code, b.status_code) == (201, 201)
    assert a.json()["profesional"] == "Dra. Lucía Ferrer"
    assert b.json()["profesional"] == "Dra. Lucía Ferrer"
