"""VAL: quatro CLIs, oraculo, adulteracoes, erros e interrupcoes."""

from io import StringIO
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from time import time_ns
import unittest
from unittest.mock import patch

from Python.utils.utils import Instancia, LIMITE_INTEIRO
from testes.auxiliares.compilacao import compilar_clis, RAIZ
from testes.auxiliares.conferencia import conferir_saida, ler_json
from testes.auxiliares.oraculo import casos_pequenos, oraculo_exaustivo
from testes import validar


def exemplo():
    return {
        "algoritmo": "rr-ia", "status": "concluido", "n": 5, "m": 2, "q": 2,
        "atribuicoes": [[1, 4, 5], [2, 3]], "cargas": [17, 13], "makespan": 17,
        "limite_inferior": 15, "tempo_segundos": 0.01, "otimo_comprovado": False,
    }


class TestConferencia(unittest.TestCase):
    def test_adulteracoes_e_tipos_estritos(self):
        instancia = Instancia(5, 2, [8, 7, 6, 5, 4])
        conferir_saida(exemplo(), 0, instancia, "rr-ia", 2)
        for nome, valor in (
            ("atribuicoes", [[1, 4, 5], [2, 2]]), ("atribuicoes", [[True, 4, 5], [2, 3]]),
            ("cargas", [18, 13]), ("makespan", 18), ("limite_inferior", 14),
            ("n", True), ("q", 1), ("otimo_comprovado", True), ("otimo_comprovado", 0),
            ("tempo_segundos", float("nan")), ("tempo_segundos", -1),
            ("status", "otimo"), ("cargas", None),
        ):
            with self.subTest(campo=nome, valor=valor):
                dados = exemplo()
                dados[nome] = valor
                with self.assertRaises(ValueError):
                    conferir_saida(dados, 0, instancia, "rr-ia", 2)
        repetidas = Instancia(3, 2, [3, 3, 3])
        dados = dict(exemplo(), n=3, atribuicoes=[[1, 1], [3]], cargas=[6, 3], makespan=6, limite_inferior=5)
        with self.assertRaisesRegex(ValueError, "repetida"):
            conferir_saida(dados, 0, repetidas, "rr-ia", 2)

    def test_interrupcoes_diferentes_e_prova_por_lb(self):
        instancia = Instancia(5, 2, [8, 7, 6, 5, 4])
        dados = dict(exemplo(), algoritmo="exato", status="tempo_limite")
        conferir_saida(dados, 3, instancia, "exato", 2)
        dados.update(atribuicoes=[[1, 2], [3, 4, 5]], cargas=[15, 15], makespan=15, otimo_comprovado=True)
        conferir_saida(dados, 3, instancia, "exato", 2)
        dados.update(atribuicoes=None, cargas=None, makespan=None, otimo_comprovado=False)
        conferir_saida(dados, 3, instancia, "exato", 2)
        with self.assertRaises(ValueError):
            conferir_saida(dados, 0, instancia, "exato", 2)

    def test_json_duplicado_nao_finito_ou_contaminado(self):
        for texto in ('{"n":1,"n":2}', '{"tempo":NaN}', '{}\nprogresso', '{}\n{}'):
            with self.subTest(texto=texto), self.assertRaises(ValueError):
                ler_json(texto)


class TestComandoValidar(unittest.TestCase):
    def test_codigos_sem_executar_suite_recursivamente(self):
        class Mini(unittest.TestCase):
            def sucesso(self):
                pass

            def falha(self):
                self.fail("falha intencional")

            def erro(self):
                raise ValueError("erro intencional")

            @unittest.skip("verificacao obrigatoria omitida")
            def ignorado(self):
                pass

            @unittest.expectedFailure
            def esperado(self):
                self.fail("nao pode mascarar falha obrigatoria")

        for metodo, codigo in (("sucesso", 0), ("falha", 1), ("erro", 1), ("ignorado", 3), ("esperado", 1)):
            with self.subTest(metodo=metodo):
                suite = unittest.TestSuite([Mini(metodo)])
                self.assertEqual(validar.executar(suite, StringIO(), False), codigo)
        self.assertEqual(validar.executar(unittest.TestSuite(), StringIO(), False), 3)
        with tempfile.TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "resumo.json"
            self.assertEqual(validar.executar(unittest.TestSuite([Mini("sucesso")]), StringIO(), False, destino_json=caminho), 0)
            self.assertEqual(json.loads(caminho.read_text(encoding="utf-8"))["testes"], 1)
        with patch("testes.validar.localizar_gcc", side_effect=FileNotFoundError("ausente")):
            self.assertEqual(validar.executar(unittest.TestSuite(), StringIO()), 2)


class TestQuatroImplementacoes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        executavel, cls.controlado = compilar_clis()
        cls.programas = {"C": [str(executavel)], "Python": [sys.executable, "-m", "Python.main"]}

    def executar_caso(self, caminho, instancia, q, otimo, identificador):
        original = caminho.read_bytes()
        for algoritmo in ("rr-ia", "exato"):
            saidas = []
            for linguagem, programa in self.programas.items():
                argumentos = ["--entrada", str(caminho), "--algoritmo", algoritmo, "--quantum", str(q)]
                contexto = f"{identificador}; linguagem={linguagem}; algoritmo={algoritmo}; n={instancia.n}; m={instancia.m}; q={q}"
                processo = None
                try:
                    processo = subprocess.run(programa + argumentos, cwd=RAIZ, capture_output=True, text=True, timeout=15)
                    contexto += f"; codigo={processo.returncode}"
                    dados = ler_json(processo.stdout)
                    conferir_saida(dados, processo.returncode, instancia, algoritmo, q)
                    self.assertEqual(processo.returncode, 0)
                    self.assertEqual(processo.stderr, "")
                    self.assertEqual(caminho.read_bytes(), original)
                    if algoritmo == "exato":
                        self.assertEqual(dados["makespan"], otimo)
                    else:
                        self.assertGreaterEqual(dados["makespan"], otimo)
                    sem_tempo = {k: v for k, v in dados.items() if k != "tempo_segundos"}
                    if saidas:
                        self.assertEqual(saidas[0], sem_tempo, "Distribuicao divergente entre C e Python.")
                    saidas.append(sem_tempo)
                except (ValueError, AssertionError, OSError, subprocess.SubprocessError) as erro:
                    pasta = RAIZ / "build/validacao/falhas" / str(time_ns())
                    pasta.mkdir(parents=True)
                    (pasta / "entrada.txt").write_bytes(original)
                    # O operador & e as aspas simples tambem protegem caminhos com &.
                    comando = "& " + " ".join("'" + str(item).replace("'", "''") + "'" for item in programa + argumentos)
                    stdout = processo.stdout if processo is not None else getattr(erro, "output", "")
                    stderr = processo.stderr if processo is not None else getattr(erro, "stderr", "")
                    (pasta / "diagnostico.txt").write_text(
                        f"{contexto}\n{erro}\nComando PowerShell: {comando}\nstdout: {stdout}\nstderr: {stderr}", encoding="utf-8",
                    )
                    self.fail(f"{contexto}: {erro}; diagnostico em {pasta}")

    def test_matriz_103_configuracoes_412_execucoes(self):
        manuais = [
            ([8, 7, 6, 5, 4], 2, [1, 2, 5]), ([8, 7, 6, 5, 4, 3, 2], 2, [3]),
            ([3, 3, 3], 2, [1, 2, 3]), ([4, 5, 6, 7, 8], 2, [1, 2, 5]),
            ([3, 3, 3, 3, 3], 3, [2]), ([8, 7, 6, 5, 4], 1, [1, 2, 5]),
            ([8, 7], 4, [1, 2]), ([7], 1, [1]), ([LIMITE_INTEIRO - 10, 5, 5], 2, [1, 3]),
        ]
        casos = [(i, list(range(1, i.n + 1))) for i in casos_pequenos()]
        casos += [(Instancia(len(p), m, p), qs) for p, m, qs in manuais]
        configuracoes = 0
        with tempfile.TemporaryDirectory() as pasta:
            for numero, (instancia, quantuns) in enumerate(casos):
                caminho = Path(pasta) / f"caso_{numero}.txt"
                caminho.write_text(f"{instancia.n} {instancia.m}\n" + " ".join(map(str, instancia.duracoes)) + "\n", encoding="utf-8")
                otimo = oraculo_exaustivo(instancia)
                for q in quantuns:
                    self.executar_caso(caminho, instancia, q, otimo, f"caso_{numero}")
                    configuracoes += 1
        self.assertEqual(configuracoes, 103)

    def test_entradas_invalidas_nas_quatro_implementacoes(self):
        from testes.contratos.test_utils import ler_manifesto
        for caso in ler_manifesto():
            if caso["resultado"] not in ("entrada_invalida", "erro_arquivo"):
                continue
            for linguagem, programa in self.programas.items():
                for algoritmo in ("rr-ia", "exato"):
                    with self.subTest(caso=caso["arquivo"], linguagem=linguagem, algoritmo=algoritmo):
                        processo = subprocess.run(programa + [
                            "--entrada", str(RAIZ / "testes/casos" / caso["arquivo"]),
                            "--algoritmo", algoritmo, "--quantum", "1",
                        ], cwd=RAIZ, capture_output=True, text=True, timeout=15)
                        self.assertEqual(processo.returncode, 2)
                        self.assertEqual(processo.stdout, "")
                        self.assertTrue(processo.stderr)

    def test_relogios_e_recursos_por_subprocesso(self):
        instancia = Instancia(5, 2, [8, 7, 6, 5, 4])
        programas = [[str(self.controlado)], [sys.executable, "-m", "testes.cli.controle_cli_python"]]
        for programa in programas:
            for corte in (2, 3):
                ambiente = {k: v for k, v in os.environ.items() if not k.startswith("TESTE_CLI_")}
                ambiente["TESTE_CLI_CORTE"] = str(corte)
                processo = subprocess.run(programa + [
                    "--entrada", str(RAIZ / "testes/casos/exemplo.txt"), "--algoritmo", "exato", "--limite-segundos", "1",
                ], cwd=RAIZ, env=ambiente, capture_output=True, text=True, timeout=15)
                dados = ler_json(processo.stdout)
                conferir_saida(dados, processo.returncode, instancia, "exato", 1)
                self.assertEqual(processo.returncode, 3)
                self.assertEqual(dados["makespan"], None if corte == 2 else 17)
        with tempfile.TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "recurso.txt"
            caminho.write_text(f"1 {LIMITE_INTEIRO}\n7\n", encoding="utf-8")
            for programa in self.programas.values():
                processo = subprocess.run(programa + ["--entrada", str(caminho), "--algoritmo", "exato"], cwd=RAIZ, capture_output=True, text=True, timeout=15)
                conferir_saida(ler_json(processo.stdout), processo.returncode, Instancia(1, LIMITE_INTEIRO, [7]), "exato", 1)
                self.assertEqual(processo.returncode, 4)
