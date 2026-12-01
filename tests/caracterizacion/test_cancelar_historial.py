"""Caracterización de la cancelación, el historial y las especialidades (Parte E.4)."""

from tests.caracterizacion.conftest import dia_laborable, solicitud


def _reservar(cliente, **cambios) -> dict:
    r = cliente.post("/citas", json=solicitud(**cambios))
    assert r.status_code == 201
    return r.json()


def test_cancelar_con_antelacion_devuelve_204_y_envia_sms(cliente, buzon_sms):
    inicio = dia_laborable(hora=10)
    cita = _reservar(cliente, inicio=inicio.isoformat())
    buzon_sms.limpiar()

    r = cliente.delete(f"/citas/{cita['id']}")

    assert r.status_code == 204
    assert buzon_sms.mensajes() == [
        {
            "para": "34600111222@sms.reservasalud.test",
            "asunto": "Cita cancelada",
            "texto": f"ReservaSalud: se ha cancelado su cita de dermatologia del"
            f" {inicio:%d/%m/%Y} a las 10:00. Ref. {cita['id']}",
        }
    ]


def test_cancelar_dos_veces_devuelve_409(cliente):
    cita = _reservar(cliente)
    cliente.delete(f"/citas/{cita['id']}")

    r = cliente.delete(f"/citas/{cita['id']}")

    assert r.status_code == 409
    assert r.json() == {"detail": "La cita ya estaba cancelada"}


def test_cancelar_cita_inexistente_devuelve_404(cliente):
    r = cliente.delete("/citas/999")

    assert r.status_code == 404
    assert r.json() == {"detail": "La cita no existe"}


def test_cita_cancelada_libera_el_hueco(cliente):
    inicio = dia_laborable(hora=16).isoformat()
    primera = _reservar(cliente, inicio=inicio, telefono="600111001")
    cliente.delete(f"/citas/{primera['id']}")

    nueva = _reservar(cliente, inicio=inicio, telefono="600111002")

    assert nueva["profesional"] == primera["profesional"] == "Dr. Pablo Santos"


def test_historial_ordenado_por_fecha_y_con_estado(cliente):
    tarde = _reservar(cliente, inicio=dia_laborable(dias_vista=10, hora=17).isoformat())
    pronto = _reservar(
        cliente, especialidad="cardiologia", inicio=dia_laborable(hora=9).isoformat()
    )
    cliente.delete(f"/citas/{tarde['id']}")

    r = cliente.get("/pacientes/+34 600 111 222/citas")

    assert r.status_code == 200
    assert r.json() == [
        {**pronto, "estado": "activa"},
        {**tarde, "estado": "cancelada"},
    ]


def test_paciente_sin_citas_recibe_lista_vacia(cliente):
    r = cliente.get("/pacientes/600999999/citas")

    assert r.status_code == 200
    assert r.json() == []


def test_especialidades_con_su_duracion(cliente):
    r = cliente.get("/especialidades")

    assert r.status_code == 200
    assert r.json() == [
        {"especialidad": "cardiologia", "duracion_min": 45},
        {"especialidad": "dermatologia", "duracion_min": 30},
        {"especialidad": "medicina_general", "duracion_min": 30},
    ]
