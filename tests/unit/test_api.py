"""La capa HTTP montada con dobles: traduce los errores de dominio a códigos HTTP."""

from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from citas_api.api.app import Dependencias, crear_app
from tests.unit.dobles import NotificadorEspia, RelojFijo, RepositorioEnMemoria

AHORA = datetime(2026, 11, 23, 9, 0)  # lunes


@pytest.fixture
def cliente():
    deps = Dependencias(RepositorioEnMemoria(), NotificadorEspia(), RelojFijo(AHORA))
    return TestClient(crear_app(deps))


def _solicitud(**cambios) -> dict:
    base = {
        "paciente": "Paciente Prueba",
        "telefono": "600111222",
        "especialidad": "dermatologia",
        "inicio": "2026-11-30T10:00:00",
    }
    return base | cambios


def test_reserva_valida_devuelve_201(cliente):
    r = cliente.post("/citas", json=_solicitud())

    assert r.status_code == 201
    assert r.json()["profesional"] == "Dr. Pablo Santos"


def test_cita_inexistente_se_traduce_a_404(cliente):
    r = cliente.delete("/citas/42")

    assert r.status_code == 404
    assert r.json() == {"detail": "La cita no existe"}


def test_datos_no_validos_se_traducen_a_422(cliente):
    r = cliente.post("/citas", json=_solicitud(especialidad="traumatologia"))

    assert r.status_code == 422
    assert r.json() == {"detail": "Especialidad desconocida"}


def test_sin_disponibilidad_se_traduce_a_409(cliente):
    for tel in ("600111001", "600111002"):
        cliente.post("/citas", json=_solicitud(telefono=tel))

    r = cliente.post("/citas", json=_solicitud(telefono="600111003"))

    assert r.status_code == 409
    assert r.json() == {"detail": "No hay profesionales libres"}
