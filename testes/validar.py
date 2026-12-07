"""Entrada unica: python -m testes.validar. Nao omite verificacoes obrigatorias."""

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import unittest

from testes.auxiliares.compilacao import localizar_gcc


def codigo_resultado(resultado):
    if (resultado.failures or resultado.errors or resultado.expectedFailures
            or resultado.unexpectedSuccesses):
        return 1
    if resultado.testsRun == 0 or resultado.skipped:
        return 3
    return 0


def executar(suite=None, stream=None, verificar_gcc=True, verbosidade=1, destino_json=None):
    stream = stream or sys.stderr
    if verificar_gcc:
        try:
            localizar_gcc()
        except (OSError, subprocess.SubprocessError) as erro:
            print(f"Compilador indisponivel: {erro}", file=stream)
            return 2
    if suite is None:
        raiz = Path(__file__).resolve().parents[1]
        suite = unittest.defaultTestLoader.discover(str(raiz / "testes"), top_level_dir=str(raiz))
    resultado = unittest.TextTestRunner(stream=stream, verbosity=verbosidade).run(suite)
    codigo = codigo_resultado(resultado)
    resumo = {
        "testes": resultado.testsRun, "falhas": len(resultado.failures), "erros": len(resultado.errors),
        "ignorados": len(resultado.skipped), "falhas_esperadas": len(resultado.expectedFailures),
        "sucessos_inesperados": len(resultado.unexpectedSuccesses), "codigo": codigo,
    }
    if destino_json is not None:
        raiz = Path(__file__).resolve().parents[1]
        fontes = [p for pasta in ("C", "Python", "scripts", "testes")
                  for p in (raiz / pasta).rglob("*") if p.suffix in (".py", ".c", ".h", ".ps1")]
        resumo.update(
            concluido_utc=datetime.now(timezone.utc).isoformat(), python=sys.version,
            fontes_sha256={p.relative_to(raiz).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in fontes},
        )
        destino = Path(destino_json)
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(json.dumps(resumo, indent=2) + "\n", encoding="utf-8")
    print(
        f"Validacao: testes={resultado.testsRun}; falhas={len(resultado.failures)}; "
        f"erros={len(resultado.errors)}; ignorados={len(resultado.skipped)}; "
        f"falhas_esperadas={len(resultado.expectedFailures)}; codigo={codigo}", file=stream,
    )
    return codigo


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("-v", "--verbose", action="store_true")
    parser.add_argument("--saida-json", type=Path, help="salvar contagens reais da validacao")
    opcoes = parser.parse_args()
    sys.exit(executar(verbosidade=2 if opcoes.verbose else 1, destino_json=opcoes.saida_json))
