"""Executa CLI e busca reais com um unico relogio simulado, em subprocesso."""

import os
import sys
from unittest.mock import patch

from Python import main
from testes.auxiliares.relogio_python import RelogioControlado


def executar():
    corte = os.environ.get("TESTE_CLI_CORTE")
    relogio = RelogioControlado(None if corte is None else int(corte))
    with patch("Python.main.perf_counter", side_effect=relogio):
        with patch("Python.branch_bound.branch_bound.perf_counter", side_effect=relogio):
            return main.executar()


if __name__ == "__main__":
    sys.exit(executar())
