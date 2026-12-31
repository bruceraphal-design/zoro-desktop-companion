"""Compatibilidade: encaminha chamadas ao observador oficial."""
from pathlib import Path
import importlib
import sys

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

_observador = importlib.import_module("01_sistema.agentes.observador")
verificar = _observador.verificar
registrar = _observador.registrar
