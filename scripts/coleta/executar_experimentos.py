"""Coleta sequencial com dados brutos imutaveis e diagnosticos por amostra."""

import argparse
import csv
from datetime import datetime, timezone
import json
from math import isfinite
import os
from pathlib import Path
import platform
import subprocess
import sys
from time import get_clock_info
from uuid import uuid4

from Python.utils.utils import ler_instancia
from scripts.geracao.gerar_instancias import VERSAO_GERADOR, sha256, validar_manifesto
from testes.auxiliares.compilacao import compilar_clis, FLAGS, FONTES, localizar_gcc, RAIZ
from testes.auxiliares.conferencia import conferir_saida, ler_json


CAMPOS = [
    "rodada", "ordem", "id", "caminho", "sha256", "classe", "familia", "linguagem",
    "algoritmo", "n", "m", "q", "repeticao", "limite_segundos", "codigo_saida", "status",
    "amostra_valida", "tempo_segundos", "atribuicoes", "cargas", "makespan", "limite_inferior",
    "otimo_comprovado", "erro", "diagnostico",
]
VERSAO_COLETOR = "1.1"


def quantuns(n):
    return sorted(q for q in {1, 2, n // 2, n - 1, n} if 1 <= q <= n)


def registrar_ambiente(executavel):
    compilador = localizar_gcc()
    gcc = subprocess.run([compilador, "--version"], capture_output=True, text=True, check=True).stdout
    fontes = [p for pasta, extensoes in (("C", (".c", ".h")), ("Python", (".py",)))
              for p in (RAIZ / pasta).rglob("*") if p.suffix in extensoes]
    fontes += [Path(__file__).resolve(), RAIZ / "testes/auxiliares/conferencia.py", RAIZ / "scripts/geracao/gerar_instancias.py"]
    ambiente = {
        "sistema": platform.platform(), "processador": platform.processor(), "maquina": platform.machine(),
        "python": sys.version, "executavel_python": sys.executable, "gcc": gcc.strip(),
        "compilador": compilador, "flags": FLAGS + ["-O2"], "fontes_compiladas": FONTES,
        "fontes_sha256": {p.relative_to(RAIZ).as_posix(): sha256(p) for p in fontes},
        "executavel_c_sha256": sha256(executavel), "cpu_logicos": os.cpu_count(),
        "relogio_python": vars(get_clock_info("perf_counter")),
        "relogio_c": "QueryPerformanceCounter no Windows",
        "medicao": "chamada ao algoritmo e preparacao interna; sem leitura, processo, verificacao final ou impressao",
        "concorrencia": "uma CLI por vez; sem aquecimento; ordem de execucao preservada",
    }
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes
        import winreg

        class Memoria(ctypes.Structure):
            _fields_ = [("tamanho", wintypes.DWORD), ("uso", wintypes.DWORD)] + [
                (nome, ctypes.c_ulonglong) for nome in (
                    "total_fisica", "livre_fisica", "total_paginacao", "livre_paginacao",
                    "total_virtual", "livre_virtual", "livre_estendida",
                )
            ]

        memoria = Memoria()
        memoria.tamanho = ctypes.sizeof(memoria)
        if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(memoria)):
            ambiente["memoria_bytes"] = memoria.total_fisica
        frequencia = ctypes.c_longlong()
        if ctypes.windll.kernel32.QueryPerformanceFrequency(ctypes.byref(frequencia)):
            ambiente["resolucao_c_segundos"] = 1 / frequencia.value
        try:
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as chave:
                ambiente["processador"] = winreg.QueryValueEx(chave, "ProcessorNameString")[0].strip()
        except OSError:
            ambiente["processador"] = os.environ.get("PROCESSOR_IDENTIFIER", "nao identificado")
        comando = (
            "$c=Get-CimInstance Win32_ComputerSystem; $p=Get-CimInstance Win32_Processor; "
            "[pscustomobject]@{processador=($p.Name -join ', ');memoria_bytes=$c.TotalPhysicalMemory} | ConvertTo-Json -Compress"
        )
        try:
            info = subprocess.run(["powershell", "-NoProfile", "-Command", comando], capture_output=True, text=True, timeout=20, check=True)
            for chave, valor in json.loads(info.stdout).items():
                if valor:
                    ambiente[chave] = valor
        except (OSError, ValueError, subprocess.SubprocessError) as erro:
            ambiente["limitacao_hardware"] = str(erro)
    return ambiente


def coletar_amostra(programa, argumentos, instancia, algoritmo, q, prazo):
    diagnostico = {"comando": programa + argumentos}
    try:
        processo = subprocess.run(programa + argumentos, cwd=RAIZ, capture_output=True, text=True, timeout=max(60, prazo + 30))
        diagnostico.update(codigo=processo.returncode, stdout=processo.stdout, stderr=processo.stderr)
        dados = ler_json(processo.stdout)
        conferir_saida(dados, processo.returncode, instancia, algoritmo, q)
        return dados, diagnostico, ""
    except subprocess.TimeoutExpired as erro:
        def texto_parcial(valor):
            return valor.decode("utf-8", errors="replace") if isinstance(valor, bytes) else valor or ""

        diagnostico.update(
            erro=str(erro), tipo_erro="prazo_externo", codigo=None,
            stdout=texto_parcial(erro.output), stderr=texto_parcial(erro.stderr),
            prazo_externo_segundos=max(60, prazo + 30),
        )
        return None, diagnostico, str(erro)
    except (OSError, ValueError, subprocess.SubprocessError) as erro:
        diagnostico["erro"] = str(erro)
        diagnostico.setdefault("stdout", "")
        diagnostico.setdefault("stderr", "")
        return None, diagnostico, str(erro)


def executar_rodada(dados, resultados, repeticoes=5, limite=30.0, ids=None, classes=None, familias=None, max_n=None, nome=None):
    if type(repeticoes) is not int or repeticoes < 1 or not isfinite(limite) or limite <= 0:
        raise ValueError("Repeticoes devem ser positivas; prazo deve ser positivo e finito.")
    dados = Path(dados).resolve()
    linhas = validar_manifesto(dados)
    selecionadas = [linha for linha in linhas if
        linha["classe"] != "correcao" and (not ids or linha["id"] in ids)
        and (not classes or linha["classe"] in classes) and (not familias or linha["familia"] in familias)
        and (max_n is None or int(linha["n"]) <= max_n)]
    if not selecionadas or (ids and set(ids) != {linha["id"] for linha in selecionadas}):
        raise ValueError("Selecao vazia ou identificadores solicitados nao encontrados.")
    if nome is not None and (Path(nome).name != nome or nome in (".", "..") or any(c in nome for c in '/\\:')):
        raise ValueError("Nome de rodada invalido.")
    executavel, _ = compilar_clis(controlada=False, otimizar=True)
    nome = nome or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ_") + uuid4().hex[:8]
    pasta = Path(resultados).resolve() / nome
    pasta.mkdir(parents=True, exist_ok=False)
    (pasta / "saidas").mkdir()
    configuracao = {
        "versao_esquema": 1, "versao_coletor": VERSAO_COLETOR,
        "rodada": nome, "inicio_utc": datetime.now(timezone.utc).isoformat(),
        "versao_gerador": VERSAO_GERADOR, "sha256_gerador": sha256(RAIZ / "scripts/geracao/gerar_instancias.py"),
        "dados": str(dados), "manifesto_sha256": sha256(dados / "manifesto.csv"),
        "repeticoes": repeticoes, "limite_segundos": limite, "q_exato": 1, "profundidade_exato": 256,
        "quantuns_rr": "unicos validos de 1, 2, floor(n/2), n-1, n", "aquecimentos": 0,
        "instancias": selecionadas, "ordem": "manifesto; RR-IA quantuns crescentes e depois exato; repeticao; C e Python",
        "amostras_esperadas": sum((len(quantuns(int(i["n"]))) + 1) * repeticoes * 2 for i in selecionadas),
    }
    for arquivo, conteudo in (("configuracao.json", configuracao), ("ambiente.json", registrar_ambiente(executavel))):
        (pasta / arquivo).write_text(json.dumps(conteudo, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    programas = {"C": [str(executavel)], "Python": [sys.executable, "-m", "Python.main"]}
    arquivos = {}
    ordem = falhas = 0
    try:
        escritores = {}
        for linguagem in programas:
            arquivo = (pasta / f"resultados_{linguagem.lower()}.csv").open("x", encoding="utf-8", newline="")
            arquivos[linguagem] = arquivo
            escritores[linguagem] = csv.DictWriter(arquivo, fieldnames=CAMPOS, lineterminator="\n")
            escritores[linguagem].writeheader()
        for info in selecionadas:
            caminho = dados / info["caminho"]
            instancia = ler_instancia(caminho)
            configuracoes = [("rr-ia", q) for q in quantuns(instancia.n)] + [("exato", 1)]
            for algoritmo, q in configuracoes:
                for repeticao in range(1, repeticoes + 1):
                    for linguagem, programa in programas.items():
                        if sha256(caminho) != info["sha256"]:
                            raise ValueError(f"Arquivo alterado durante a coleta: {info['id']}")
                        ordem += 1
                        argumentos = ["--entrada", str(caminho), "--algoritmo", algoritmo, "--quantum", str(q)]
                        if algoritmo == "exato":
                            argumentos += ["--limite-segundos", str(limite)]
                        saida, diagnostico, erro = coletar_amostra(programa, argumentos, instancia, algoritmo, q, limite)
                        if sha256(caminho) != info["sha256"]:
                            raise ValueError(f"Arquivo modificado pela execucao: {info['id']}")
                        diag_nome = f"saidas/{ordem:06d}.json"
                        (pasta / diag_nome).write_text(json.dumps(diagnostico, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
                        linha = {k: "" for k in CAMPOS}
                        linha.update({k: info[k] for k in ("id", "caminho", "sha256", "classe", "familia")})
                        linha.update(rodada=nome, ordem=ordem, linguagem=linguagem, algoritmo=algoritmo,
                                     n=instancia.n, m=instancia.m, q=q, repeticao=repeticao,
                                     limite_segundos=limite if algoritmo == "exato" else "",
                                     codigo_saida=diagnostico.get("codigo", ""), status="falha", amostra_valida=0,
                                     erro=erro, diagnostico=diag_nome)
                        if saida is not None:
                            linha.update({k: saida[k] for k in ("status", "tempo_segundos", "makespan", "limite_inferior")})
                            linha.update(amostra_valida=1, otimo_comprovado=int(saida["otimo_comprovado"]))
                            for k in ("atribuicoes", "cargas"):
                                linha[k] = json.dumps(saida[k], separators=(",", ":"))
                            if linha["makespan"] is None:
                                linha["makespan"] = ""
                        else:
                            falhas += 1
                        escritores[linguagem].writerow(linha)
                        arquivos[linguagem].flush()
                        if algoritmo == "exato" or ordem % 50 == 0:
                            print(f"{ordem}/{configuracao['amostras_esperadas']} {info['id']} {linguagem} {algoritmo} q={q} rep={repeticao} {linha['status']}", flush=True)
    except BaseException as erro:
        (pasta / "interrupcao.json").write_text(json.dumps({"erro": str(erro), "amostras_gravadas": ordem - 1}, ensure_ascii=False, indent=2), encoding="utf-8")
        raise
    finally:
        for arquivo in arquivos.values():
            arquivo.close()
    fim = {"fim_utc": datetime.now(timezone.utc).isoformat(), "amostras": ordem, "falhas": falhas,
           "csv_sha256": {f"resultados_{l.lower()}.csv": sha256(pasta / f"resultados_{l.lower()}.csv") for l in programas}}
    (pasta / "conclusao.json").write_text(json.dumps(fim, indent=2) + "\n", encoding="utf-8")
    print(f"Rodada salva em {pasta}; amostras={ordem}; falhas={falhas}", flush=True)
    return pasta, falhas


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dados", type=Path, default=Path("data"))
    parser.add_argument("--resultados", type=Path, default=Path("output/rodadas"))
    parser.add_argument("--repeticoes", type=int, default=5)
    parser.add_argument("--limite-segundos", type=float, default=30.0)
    parser.add_argument("--ids", nargs="+")
    parser.add_argument("--classes", nargs="+", choices=["pequenas", "medias", "grandes"])
    parser.add_argument("--familias", nargs="+", choices=["proximas", "dispersas", "dominante"])
    parser.add_argument("--max-n", type=int)
    parser.add_argument("--rodada")
    args = parser.parse_args()
    try:
        _, falhas = executar_rodada(args.dados, args.resultados, args.repeticoes, args.limite_segundos,
                                   args.ids, args.classes, args.familias, args.max_n, args.rodada)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as erro:
        parser.exit(1, f"Erro: {erro}\n")
    return 1 if falhas else 0


if __name__ == "__main__":
    sys.exit(main())
