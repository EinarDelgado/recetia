"""Prueba mínima de humo: los paquetes se importan y exponen su versión."""

import app
import mcp_server


def test_paquetes_importan():
    assert app.__version__ == "1.0.0"
    assert mcp_server.__doc__
