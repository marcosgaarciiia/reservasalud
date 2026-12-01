"""Pruebas unitarias de los casos de uso: sin base de datos, sin red, sin reloj real."""

from datetime import datetime, timedelta

import pytest

from citas_api.aplicacion.citas import CancelarCita, ConsultarHistorial, ReservarCita
from citas_api.dominio.errores import (
    CitaNoEncontrada,
    DatosNoValidos,
    OperacionNoPermitida,
    SinDisponibilidad,
)
from citas_api.dominio.modelos import Cita
from tests.unit.dobles import PROFESIONALES, NotificadorEspia, RelojFijo, RepositorioEnMemoria

AHORA = datetime(2026, 11, 23, 9, 0)  # lunes
LUNES_10 = "2026-11-30T10:00:00"


@pytest.fixture
def repo():
    return RepositorioEnMemoria()


@pytest.fixture
def espia():
    return NotificadorEspia()


@pytest.fixture
def reservar(repo, espia):
    return ReservarCita(repo, espia, RelojFijo(AHORA))


def _cita_que_empieza(repo: RepositorioEnMemoria, inicio: datetime) -> Cita:
    """Guarda directamente en el fake una cita activa que empieza en `inicio`."""
    return repo.guardar(
        Cita(
            None,
            PROFESIONALES[2],
            "Paciente Uno",
            "600111222",
            "dermatologia",
            inicio,
            inicio + timedelta(minutes=30),
        )
    )


def test_reserva_asigna_primer_profesional_libre_y_notifica(reservar, espia):
    cita = reservar("Paciente Uno", "600 111 222", "dermatologia", LUNES_10)
    assert (cita.id, cita.profesional.nombre) == (1, "Dr. Pablo Santos")
    assert cita.fin == datetime(2026, 11, 30, 10, 30)
    assert espia.enviados == [
        (
            "600111222",
            "Cita confirmada",
            "ReservaSalud: cita de dermatologia el 30/11/2026 a las 10:00"
            " con Dr. Pablo Santos. Ref. 1",
        )
    ]


def test_segunda_reserva_a_la_misma_hora_va_al_siguiente(reservar):
    reservar("A", "600111222", "dermatologia", LUNES_10)
    assert reservar("B", "600111333", "dermatologia", LUNES_10).profesional.id == 5


def test_sin_profesionales_libres_lanza_sin_disponibilidad_y_no_envia_sms(reservar, espia):
    reservar("A", "600111222", "dermatologia", LUNES_10)
    reservar("B", "600111333", "dermatologia", LUNES_10)
    espia.enviados.clear()

    with pytest.raises(SinDisponibilidad, match="No hay profesionales libres"):
        reservar("C", "600111444", "dermatologia", LUNES_10)
    assert espia.enviados == []


def test_reservar_en_el_pasado_respecto_al_reloj_se_rechaza(reservar, espia):
    with pytest.raises(DatosNoValidos, match="No se puede reservar en el pasado"):
        reservar("A", "600111222", "dermatologia", "2026-11-20T10:00:00")
    assert espia.enviados == []


def test_cancelar_una_cita_inexistente_lanza_cita_no_encontrada(repo, espia):
    cancelar = CancelarCita(repo, espia, RelojFijo(AHORA))

    with pytest.raises(CitaNoEncontrada, match="La cita no existe"):
        cancelar(99)
    assert espia.enviados == []


def test_cancelar_una_cita_pasada_se_rechaza(repo, espia):
    cita = _cita_que_empieza(repo, AHORA - timedelta(hours=1))
    cancelar = CancelarCita(repo, espia, RelojFijo(AHORA))

    with pytest.raises(OperacionNoPermitida, match="La cita ya ha pasado"):
        cancelar(cita.id)
    assert repo.obtener(cita.id).estado == "activa"


def test_cancelar_dos_veces_se_rechaza(repo, espia):
    cita = _cita_que_empieza(repo, AHORA + timedelta(days=3))
    cancelar = CancelarCita(repo, espia, RelojFijo(AHORA))
    cancelar(cita.id)

    with pytest.raises(OperacionNoPermitida, match="La cita ya estaba cancelada"):
        cancelar(cita.id)
    assert len(espia.enviados) == 1


# La regla de las 24 horas, por fin determinista: valores límite alrededor de 24 h.
# La regla es «inicio - ahora < 24 h → se rechaza», así que exactamente 24 h SE PERMITE.
@pytest.mark.parametrize(
    ("antelacion", "se_permite"),
    [
        (timedelta(hours=24, minutes=1), True),
        (timedelta(hours=24), True),
        (timedelta(hours=23, minutes=59), False),
    ],
    ids=["24h01m-se-permite", "24h00m-se-permite", "23h59m-se-rechaza"],
)
def test_regla_de_las_24_horas_valores_limite(repo, espia, antelacion, se_permite):
    cita = _cita_que_empieza(repo, AHORA + antelacion)
    cancelar = CancelarCita(repo, espia, RelojFijo(AHORA))

    if se_permite:
        cancelar(cita.id)
        assert repo.obtener(cita.id).estado == "cancelada"
        assert espia.enviados[0][1] == "Cita cancelada"
    else:
        with pytest.raises(OperacionNoPermitida, match="24 horas de antelación"):
            cancelar(cita.id)
        assert repo.obtener(cita.id).estado == "activa"
        assert espia.enviados == []


def test_cancelar_envia_el_mismo_sms_que_el_heredado(repo, espia):
    cita = _cita_que_empieza(repo, datetime(2026, 11, 30, 10, 0))
    CancelarCita(repo, espia, RelojFijo(AHORA))(cita.id)

    assert espia.enviados == [
        (
            "600111222",
            "Cita cancelada",
            "ReservaSalud: se ha cancelado su cita de dermatologia del 30/11/2026"
            " a las 10:00. Ref. 1",
        )
    ]


def test_historial_normaliza_los_espacios_del_telefono(repo, reservar):
    reservar("A", "600111222", "dermatologia", LUNES_10)

    citas = ConsultarHistorial(repo)("600 111 222")

    assert [c.id for c in citas] == [1]
