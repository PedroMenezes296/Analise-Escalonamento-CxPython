"""Contratos da CLI por subprocessos e testes controlados da regiao medida."""

from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from math import isfinite
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from testes.auxiliares.compilacao import compilar_clis
from Python import main as cli
from Python.rr_adaptativo.rr_adaptativo import rr_adaptativo
from Python.utils.utils import Instancia, Resultado


RAIZ = Path(__file__).resolve().parents[2]
EXEMPLO = RAIZ / "testes" / "casos" / "exemplo.txt"
CAMPOS_JSON = {
    "algoritmo", "status", "n", "m", "q", "atribuicoes", "cargas", "makespan",
    "limite_inferior", "tempo_segundos", "otimo_comprovado",
}


class TestCLIPython(unittest.TestCase):
    def argumentos(self, algoritmo="rr-ia"):
        argumentos = ["--entrada", str(EXEMPLO), "--algoritmo", algoritmo]
        if algoritmo == "rr-ia":
            argumentos += ["--quantum", "2"]
        return argumentos

    def chamar(self, algoritmo="rr-ia"):
        saida, erros = StringIO(), StringIO()
        with redirect_stdout(saida), redirect_stderr(erros):
            codigo = cli.executar(self.argumentos(algoritmo))
        return codigo, saida.getvalue(), erros.getvalue()

    def test_tempo_exclui_leitura_e_verificacao(self):
        tempo = [0.0]
        ler = cli.ler_instancia
        algoritmo = cli.rr_adaptativo
        verificar = cli.validar_solucao

        def leitura(caminho):
            tempo[0] += 100
            return ler(caminho)

        def calcular(instancia, q):
            tempo[0] += 7
            return algoritmo(instancia, q)

        def conferir(instancia, resultado):
            tempo[0] += 200
            verificar(instancia, resultado)

        with patch.object(cli, "ler_instancia", side_effect=leitura):
            with patch.object(cli, "rr_adaptativo", side_effect=calcular):
                with patch.object(cli, "validar_solucao", side_effect=conferir):
                    with patch.object(cli, "perf_counter", side_effect=lambda: tempo[0]):
                        codigo, saida, erros = self.chamar()
        self.assertEqual(codigo, 0, erros)
        self.assertEqual(json.loads(saida)["tempo_segundos"], 7)
        self.assertEqual(tempo[0], 307)

    def test_timeout_sem_incumbente(self):
        resultado = Resultado(None, None, None, 15, "tempo_limite")
        with patch.object(cli, "branch_bound", return_value=resultado):
            codigo, saida, erros = self.chamar("exato")
        self.assertEqual(codigo, 3)
        self.assertTrue(erros)
        dados = json.loads(saida)
        self.assertIsNone(dados["atribuicoes"])
        self.assertIsNone(dados["cargas"])
        self.assertIsNone(dados["makespan"])
        self.assertFalse(dados["otimo_comprovado"])

    def test_timeout_com_incumbente(self):
        resultado = rr_adaptativo(Instancia(5, 2, [8, 7, 6, 5, 4]), 1)
        resultado.situacao = "tempo_limite"
        with patch.object(cli, "branch_bound", return_value=resultado):
            codigo, saida, _ = self.chamar("exato")
        self.assertEqual(codigo, 3)
        self.assertEqual(json.loads(saida)["makespan"], 17)
        self.assertFalse(json.loads(saida)["otimo_comprovado"])

    def test_igualdade_ao_lb_e_prova_independente_da_situacao(self):
        resultado = Resultado([[1, 2], [3, 4, 5]], [15, 15], 15, 15, "tempo_limite")
        with patch.object(cli, "branch_bound", return_value=resultado):
            codigo, saida, _ = self.chamar("exato")
        dados = json.loads(saida)
        self.assertEqual(codigo, 3)
        self.assertEqual(dados["status"], "tempo_limite")
        self.assertTrue(dados["otimo_comprovado"])

    def test_memoria_no_algoritmo_publica_ausencia_de_solucao(self):
        with patch.object(cli, "rr_adaptativo", side_effect=MemoryError):
            codigo, saida, erros = self.chamar()
        self.assertEqual(codigo, 4)
        self.assertTrue(erros)
        dados = json.loads(saida)
        self.assertEqual(dados["status"], "limite_recursos")
        self.assertIsNone(dados["makespan"])
        self.assertEqual(dados["limite_inferior"], 15)

    def test_recursos_com_solucao_preservada(self):
        resultado = rr_adaptativo(Instancia(5, 2, [8, 7, 6, 5, 4]), 1)
        resultado.situacao = "limite_recursos"
        with patch.object(cli, "branch_bound", return_value=resultado):
            codigo, saida, _ = self.chamar("exato")
        self.assertEqual(codigo, 4)
        self.assertEqual(json.loads(saida)["makespan"], 17)

    def test_resultado_corrompido_nao_e_publicado(self):
        resultado = rr_adaptativo(Instancia(5, 2, [8, 7, 6, 5, 4]), 2)
        resultado.makespan = 18
        with patch.object(cli, "rr_adaptativo", return_value=resultado):
            codigo, saida, erros = self.chamar()
        self.assertEqual(codigo, 1)
        self.assertEqual(saida, "")
        self.assertTrue(erros)

    def test_falha_inesperada_no_algoritmo(self):
        with patch.object(cli, "rr_adaptativo", side_effect=RuntimeError("teste")):
            codigo, saida, erros = self.chamar()
        self.assertEqual(codigo, 1)
        self.assertEqual(saida, "")
        self.assertTrue(erros)

    def test_relogio_indisponivel_ou_regressivo(self):
        for valores in ([OSError("teste")], [0.0, OSError("teste")], [2.0, 1.0]):
            with self.subTest(valores=valores):
                with patch.object(cli, "perf_counter", side_effect=valores):
                    codigo, saida, erros = self.chamar()
                self.assertEqual(codigo, 4)
                self.assertEqual(saida, "")
                self.assertTrue(erros)

    def test_memoria_na_verificacao_nao_publica_solucao(self):
        with patch.object(cli, "validar_solucao", side_effect=MemoryError):
            codigo, saida, erros = self.chamar()
        self.assertEqual(codigo, 4)
        self.assertEqual(saida, "")
        self.assertTrue(erros)

    def test_memoria_na_serializacao_nao_publica_json_parcial(self):
        with patch.object(cli.json, "dumps", side_effect=MemoryError):
            codigo, saida, erros = self.chamar()
        self.assertEqual(codigo, 4)
        self.assertEqual(saida, "")
        self.assertTrue(erros)


class TestCLISubprocessos(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.executavel, cls.controlado = compilar_clis()
        cls.programas = {
            "Python": [sys.executable, str(RAIZ / "Python" / "main.py")],
            "C": [str(cls.executavel)],
        }

    def chamar(self, linguagem, argumentos, ambiente=None, cwd=RAIZ):
        comando = ([str(self.controlado)] if linguagem == "controlado"
                   else self.programas[linguagem])
        env = os.environ.copy()
        for nome in list(env):
            if nome.startswith("TESTE_CLI_"):
                del env[nome]
        if ambiente:
            env.update(ambiente)
        return subprocess.run(
            comando + argumentos, cwd=cwd, env=env, capture_output=True, text=True, timeout=15,
        )

    def argumentos(self, algoritmo="rr-ia", caminho=EXEMPLO):
        argumentos = ["--entrada", str(caminho), "--algoritmo", algoritmo]
        if algoritmo == "rr-ia":
            argumentos += ["--quantum", "2"]
        return argumentos

    def conferir_json(self, processo, codigo=0):
        self.assertEqual(processo.returncode, codigo, processo.stdout + processo.stderr)
        dados = json.loads(processo.stdout)
        self.assertEqual(set(dados), CAMPOS_JSON)
        self.assertTrue(isfinite(dados["tempo_segundos"]))
        self.assertGreaterEqual(dados["tempo_segundos"], 0)
        self.assertIs(type(dados["otimo_comprovado"]), bool)
        if codigo == 0:
            self.assertEqual(processo.stderr, "")
        else:
            self.assertTrue(processo.stderr)
        return dados

    def test_rr_ia_json_equivalente(self):
        resultados = []
        for linguagem in self.programas:
            dados = self.conferir_json(self.chamar(linguagem, self.argumentos()))
            self.assertEqual(dados["atribuicoes"], [[1, 4, 5], [2, 3]])
            self.assertEqual(dados["cargas"], [17, 13])
            self.assertEqual(dados["status"], "concluido")
            self.assertFalse(dados["otimo_comprovado"])
            del dados["tempo_segundos"]
            resultados.append(dados)
        self.assertEqual(*resultados)

    def test_exato_quantum_padrao_e_prova(self):
        resultados = []
        for linguagem in self.programas:
            dados = self.conferir_json(self.chamar(linguagem, self.argumentos("exato")))
            self.assertEqual(dados["q"], 1)
            self.assertEqual(dados["makespan"], 15)
            self.assertEqual(dados["status"], "otimo")
            self.assertTrue(dados["otimo_comprovado"])
            del dados["tempo_segundos"]
            resultados.append(dados)
        self.assertEqual(*resultados)

    def test_exato_com_quantum_e_prazo_cientifico(self):
        for linguagem in self.programas:
            dados = self.conferir_json(self.chamar(
                linguagem, self.argumentos("exato") + ["--quantum=5", "--limite-segundos=3e1"],
            ))
            self.assertEqual(dados["q"], 5)
            self.assertEqual(dados["makespan"], 15)

    def test_prova_rr_ia_por_lb(self):
        for linguagem in self.programas:
            argumentos = self.argumentos(caminho=RAIZ / "testes" / "casos" / "mais_processadores.txt")
            dados = self.conferir_json(self.chamar(linguagem, argumentos))
            self.assertEqual(dados["status"], "concluido")
            self.assertTrue(dados["otimo_comprovado"])
            self.assertEqual(dados["cargas"], [8, 7, 0, 0])

    def test_prova_exata_com_lb_nao_atingivel(self):
        for linguagem in self.programas:
            argumentos = self.argumentos("exato", RAIZ / "testes" / "casos" / "repetidas.txt")
            dados = self.conferir_json(self.chamar(linguagem, argumentos))
            self.assertEqual(dados["makespan"], 6)
            self.assertEqual(dados["limite_inferior"], 5)
            self.assertTrue(dados["otimo_comprovado"])

    def test_json_preserva_inteiros_no_limite(self):
        caminho = RAIZ / "testes" / "casos" / "limite_individual.txt"
        for linguagem in self.programas:
            for algoritmo in ("rr-ia", "exato"):
                with self.subTest(linguagem=linguagem, algoritmo=algoritmo):
                    argumentos = self.argumentos(algoritmo, caminho)
                    if algoritmo == "rr-ia":
                        argumentos[-1] = "1"
                    dados = self.conferir_json(self.chamar(linguagem, argumentos))
                    self.assertEqual(dados["makespan"], 9223372036854775807)
                    self.assertEqual(dados["limite_inferior"], 9223372036854775807)
                    self.assertEqual(dados["cargas"], [9223372036854775807])
                    self.assertTrue(dados["otimo_comprovado"])

    def test_ajuda(self):
        for linguagem in self.programas:
            processo = self.chamar(linguagem, ["--help"])
            self.assertEqual(processo.returncode, 0)
            self.assertEqual(processo.stderr, "")
            for texto in ("--entrada", "--algoritmo", "--quantum", "--limite-segundos",
                          "tarefas por ciclo", "preempcao", "rr-ia", "exato"):
                self.assertIn(texto, processo.stdout)

    def test_argumentos_obrigatorios_e_desconhecidos(self):
        casos = [
            [], ["--entrada"], ["--algoritmo", "exato"],
            ["--entrada", str(EXEMPLO)], ["--entrada", str(EXEMPLO), "--algoritmo", "outro"],
            ["--entrada", str(EXEMPLO), "--algoritmo", "rr-ia"],
            self.argumentos() + ["--limite-segundos", "1"],
            self.argumentos() + ["--desconhecida", "1"],
            ["--ent", str(EXEMPLO), "--algoritmo", "exato"],
            self.argumentos() + ["--quantum"],
            self.argumentos() + ["--help=1"],
        ]
        for linguagem in self.programas:
            for argumentos in casos:
                with self.subTest(linguagem=linguagem, argumentos=argumentos):
                    processo = self.chamar(linguagem, argumentos)
                    self.assertEqual(processo.returncode, 2)
                    self.assertEqual(processo.stdout, "")
                    self.assertTrue(processo.stderr)

    def test_quantum_invalido(self):
        for linguagem in self.programas:
            for q in ("0", "-1", "1.5", "6", "abc", "9223372036854775808", ""):
                with self.subTest(linguagem=linguagem, q=q):
                    processo = self.chamar(linguagem, self.argumentos("exato") + ["--quantum=" + q])
                    self.assertEqual(processo.returncode, 2)
                    self.assertEqual(processo.stdout, "")
                    self.assertTrue(processo.stderr)

    def test_prazo_invalido(self):
        for linguagem in self.programas:
            for prazo in ("0", "-1", "nan", "inf", "0x1p0", "1_0", "1,5", "1e9999", "1e-9999", ""):
                with self.subTest(linguagem=linguagem, prazo=prazo):
                    processo = self.chamar(
                        linguagem, self.argumentos("exato") + ["--limite-segundos=" + prazo],
                    )
                    self.assertEqual(processo.returncode, 2)
                    self.assertEqual(processo.stdout, "")
                    self.assertTrue(processo.stderr)

    def test_arquivos_invalidos_e_ausente(self):
        for linguagem in self.programas:
            for nome in ("vazio.txt", "cabecalho_extra.txt", "sobram_tarefas.txt",
                         "fracionario.txt", "estouro_soma.txt", "inexistente.txt"):
                with self.subTest(linguagem=linguagem, arquivo=nome):
                    processo = self.chamar(
                        linguagem, self.argumentos(caminho=RAIZ / "testes" / "casos" / nome),
                    )
                    self.assertEqual(processo.returncode, 2)
                    self.assertEqual(processo.stdout, "")
                    self.assertTrue(processo.stderr)

    def test_espacos_ordem_igualdade_e_ultima_opcao(self):
        caminho = RAIZ / "testes" / "casos" / "caminho com espacos.txt"
        argumentos = ["--quantum=1", "--algoritmo=rr-ia", "--entrada=" + str(caminho),
                      "--quantum", "2"]
        for linguagem in self.programas:
            dados = self.conferir_json(self.chamar(linguagem, argumentos))
            self.assertEqual(dados["q"], 2)
            self.assertEqual(dados["makespan"], 17)

    def test_execucao_fora_da_raiz(self):
        with tempfile.TemporaryDirectory() as pasta:
            for linguagem in self.programas:
                dados = self.conferir_json(self.chamar(linguagem, self.argumentos(), cwd=pasta))
                self.assertEqual(dados["makespan"], 17)

    def test_entrada_python_por_modulo(self):
        processo = subprocess.run(
            [sys.executable, "-m", "Python.main"] + self.argumentos("exato"),
            cwd=RAIZ, capture_output=True, text=True, timeout=15,
        )
        self.assertEqual(self.conferir_json(processo)["makespan"], 15)

    def test_recursos_reais_sem_tentar_alocacao_gigante(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "limite.txt"
            caminho.write_text("1 9223372036854775807\n7\n", encoding="utf-8")
            for linguagem in self.programas:
                for algoritmo in ("rr-ia", "exato"):
                    with self.subTest(linguagem=linguagem, algoritmo=algoritmo):
                        argumentos = self.argumentos(algoritmo, caminho)
                        if algoritmo == "rr-ia":
                            argumentos[-1] = "1"
                        dados = self.conferir_json(self.chamar(linguagem, argumentos), 4)
                        self.assertEqual(dados["status"], "limite_recursos")
                        self.assertIsNone(dados["makespan"])
                        self.assertIsNone(dados["atribuicoes"])
                        self.assertEqual(dados["limite_inferior"], 7)
                        self.assertFalse(dados["otimo_comprovado"])

    def test_c_timeout_controlado_com_e_sem_incumbente(self):
        for corte in ("2", "3"):
            with self.subTest(corte=corte):
                processo = self.chamar(
                    "controlado", self.argumentos("exato") + ["--limite-segundos", "1"],
                    {"TESTE_CLI_CORTE": corte},
                )
                dados = self.conferir_json(processo, 3)
                self.assertEqual(dados["status"], "tempo_limite")
                self.assertEqual(dados["tempo_segundos"], 2)
                self.assertEqual(dados["makespan"], None if corte == "2" else 17)

    def test_c_regiao_medida_exclui_leitura_e_verificacao(self):
        for flag in ("TESTE_CLI_AVANCAR_LEITURA", "TESTE_CLI_AVANCAR_VERIFICACAO"):
            with self.subTest(flag=flag):
                processo = self.chamar("controlado", self.argumentos(), {flag: "1"})
                self.assertEqual(self.conferir_json(processo)["tempo_segundos"], 0)

    def test_c_memoria_no_algoritmo_e_fora_da_medicao(self):
        for posicao, possui_json in (("0", False), ("1", True), ("6", False)):
            with self.subTest(posicao=posicao):
                processo = self.chamar(
                    "controlado", self.argumentos(), {"TESTE_CLI_FALHA_ALOCACAO": posicao},
                )
                self.assertEqual(processo.returncode, 4, processo.stdout + processo.stderr)
                self.assertTrue(processo.stderr)
                if possui_json:
                    dados = self.conferir_json(processo, 4)
                    self.assertIsNone(dados["makespan"])
                else:
                    self.assertEqual(processo.stdout, "")
        processo = self.chamar(
            "controlado", self.argumentos("exato"), {"TESTE_CLI_FALHA_ALOCACAO": "6"},
        )
        dados = self.conferir_json(processo, 4)
        self.assertEqual(dados["status"], "limite_recursos")
        self.assertEqual(dados["makespan"], 17)
        self.assertFalse(dados["otimo_comprovado"])

    def test_c_rejeita_corrupcao_e_falha_inesperada(self):
        for flag in ("TESTE_CLI_CORROMPER", "TESTE_CLI_FALHA_ALGORITMO"):
            with self.subTest(flag=flag):
                processo = self.chamar("controlado", self.argumentos(), {flag: "1"})
                self.assertEqual(processo.returncode, 1)
                self.assertEqual(processo.stdout, "")
                self.assertTrue(processo.stderr)

    def test_c_falha_de_relogio(self):
        processo = self.chamar(
            "controlado", self.argumentos(), {"TESTE_CLI_FALHA_RELOGIO": "0"},
        )
        self.assertEqual(processo.returncode, 4)
        self.assertEqual(processo.stdout, "")
        self.assertTrue(processo.stderr)


if __name__ == "__main__":
    unittest.main()
