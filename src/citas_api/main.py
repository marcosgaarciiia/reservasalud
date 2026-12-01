"""Punto de entrada de uvicorn: `uvicorn citas_api.main:app`."""

from citas_api.api.app import crear_app, dependencias_de_produccion

app = crear_app(dependencias_de_produccion())
