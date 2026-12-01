"""Errores de negocio. No saben nada de HTTP: la capa api los traduce a códigos de estado."""


class ErrorDeDominio(Exception):
    """Base de los errores de negocio."""


class DatosNoValidos(ErrorDeDominio):
    """La solicitud incumple una regla de validación (la API responde 422)."""


class SinDisponibilidad(ErrorDeDominio):
    """No queda ningún profesional libre en esa franja (409)."""


class CitaNoEncontrada(ErrorDeDominio):
    """La cita pedida no existe (404)."""


class OperacionNoPermitida(ErrorDeDominio):
    """La operación choca con el estado actual de la cita (409)."""
