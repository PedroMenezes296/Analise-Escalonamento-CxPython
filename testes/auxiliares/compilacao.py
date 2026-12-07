"""Compilacao explicita das CLIs; nenhum binario antigo substitui uma falha."""

from pathlib import Path
import shutil
import subprocess


RAIZ = Path(__file__).resolve().parents[2]
FLAGS = ["-std=c11", "-Wall", "-Wextra", "-Wpedantic", "-Wconversion", "-Werror"]
FONTES = ["C/main.c", "C/utils/utils.c", "C/rr_adaptativo/rr_adaptativo.c", "C/branch_bound/branch_bound.c", "C/relogio/relogio.c"]


def localizar_gcc():
    compilador = shutil.which("gcc")
    if compilador is None:
        raise FileNotFoundError("GCC indisponivel: a validacao C nao pode ser omitida.")
    subprocess.run([compilador, "--version"], capture_output=True, check=True, timeout=15)
    return compilador


def executar_compilacao(argumentos):
    processo = subprocess.run(argumentos, cwd=RAIZ, capture_output=True, text=True, timeout=60)
    if processo.returncode:
        raise RuntimeError(f"Falha ao compilar CLI:\n{processo.stdout}\n{processo.stderr}")


def compilar_clis(controlada=True, otimizar=False):
    compilador = localizar_gcc()
    (RAIZ / "build").mkdir(exist_ok=True)
    nome = "escalonamento_experimentos.exe" if otimizar else "escalonamento.exe"
    executavel = RAIZ / "build" / nome
    flags = [compilador] + FLAGS + (["-O2"] if otimizar else [])
    executar_compilacao(flags + FONTES + ["-o", str(executavel)])
    teste = RAIZ / "build/test_cli.exe"
    if controlada:
        objeto = RAIZ / "build/main_cli_test.o"
        executar_compilacao(flags + [
            "-include", "testes/auxiliares/alocacao.h", "-DTESTE_CLI",
            "-Drr_adaptativo=teste_rr_adaptativo", "-Dler_instancia=teste_ler_instancia",
            "-Dvalidar_solucao=teste_validar_solucao", "-c", "C/main.c", "-o", str(objeto),
        ])
        executar_compilacao(flags + [
            "-include", "testes/auxiliares/alocacao.h", "testes/auxiliares/alocacao.c", "testes/cli/controle_cli.c",
            "testes/auxiliares/relogio_controlado.c", "C/utils/utils.c", "C/rr_adaptativo/rr_adaptativo.c",
            "C/branch_bound/branch_bound.c", str(objeto), "-o", str(teste),
        ])
    return executavel, teste
