"""Testes da spec 01. Execute na raiz: python -m unittest discover -s testes -v."""

from copy import deepcopy
import csv
from dataclasses import replace
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from Python.utils.utils import (
    Instancia,
    LIMITE_INTEIRO,
    Resultado,
    SITUACOES,
    calcular_limite_inferior,
    ler_instancia,
    ler_quantum,
    validar_quantum,
    validar_solucao,
)


RAIZ = Path(__file__).resolve().parents[2]
CASOS = RAIZ / "testes" / "casos"


def ler_manifesto():
    with (CASOS / "manifesto.csv").open(encoding="utf-8", newline="") as arquivo:
        return list(csv.DictReader(arquivo, delimiter=";"))


class TestLeitura(unittest.TestCase):
    def test_arquivos_compartilhados(self):
        for caso in ler_manifesto():
            with self.subTest(arquivo=caso["arquivo"]):
                caminho = CASOS / caso["arquivo"]
                if caso["resultado"] == "entrada_invalida":
                    with self.assertRaises(ValueError):
                        ler_instancia(caminho)
                elif caso["resultado"] == "erro_arquivo":
                    with self.assertRaises(OSError):
                        ler_instancia(caminho)
                else:
                    instancia = ler_instancia(caminho)
                    self.assertEqual(instancia.n, int(caso["n"]))
                    self.assertEqual(instancia.m, int(caso["m"]))
                    self.assertEqual(
                        calcular_limite_inferior(instancia),
                        int(caso["limite_inferior"]),
                    )

    def test_duracoes_e_identidades_preservam_ordem(self):
        instancia = ler_instancia(CASOS / "exemplo.txt")
        self.assertEqual(instancia, Instancia(5, 2, [8, 7, 6, 5, 4]))

    def test_mensagens_de_entrada_invalida(self):
        for caso in ler_manifesto():
            if caso["resultado"] == "entrada_invalida":
                with self.subTest(arquivo=caso["arquivo"]):
                    with self.assertRaisesRegex(ValueError, ".+"):
                        ler_instancia(CASOS / caso["arquivo"])

    def test_bytes_invalidos_e_bom_nao_sao_tokens_numericos(self):
        with tempfile.TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "entrada.txt"
            for conteudo in (b"1 1\n\xff\n", b"\xef\xbb\xbf1 1\n3\n", b"1 1\n3\x00\n"):
                with self.subTest(conteudo=conteudo):
                    caminho.write_bytes(conteudo)
                    with self.assertRaises(ValueError):
                        ler_instancia(caminho)

    def test_falha_de_memoria_permanece_explicita(self):
        with patch("builtins.open", side_effect=MemoryError):
            with self.assertRaises(MemoryError):
                ler_instancia(CASOS / "exemplo.txt")


class TestQuantum(unittest.TestCase):
    def test_limites_validos(self):
        for q, n in ((1, 5), (5, 5), (LIMITE_INTEIRO, LIMITE_INTEIRO)):
            with self.subTest(q=q, n=n):
                self.assertIsNone(validar_quantum(q, n))

    def test_quantuns_invalidos(self):
        for q in (0, -1, 6, 1.5, True, False, "1", None, LIMITE_INTEIRO + 1):
            with self.subTest(q=q):
                with self.assertRaises(ValueError):
                    validar_quantum(q, 5)

    def test_quantidade_de_tarefas_invalida(self):
        for n in (0, -1, 1.5, True, "5", None, LIMITE_INTEIRO + 1):
            with self.subTest(n=n):
                with self.assertRaises(ValueError):
                    validar_quantum(1, n)

    def test_quantum_textual(self):
        self.assertEqual(ler_quantum("0002", 5), 2)
        for texto in ("", "0", "-1", "1.5", "6", "2abc", "+1", "1 2",
                      "9223372036854775808", None):
            with self.subTest(texto=texto):
                with self.assertRaises(ValueError):
                    ler_quantum(texto, 5)


class TestLimiteInferior(unittest.TestCase):
    def test_exemplo_e_limite_nao_atingivel(self):
        self.assertEqual(calcular_limite_inferior(Instancia(5, 2, [8, 7, 6, 5, 4])), 15)
        self.assertEqual(calcular_limite_inferior(Instancia(3, 2, [3, 3, 3])), 5)

    def test_arredondamento_no_limite_numerico(self):
        duracoes = [LIMITE_INTEIRO // 2, LIMITE_INTEIRO // 2 + 1]
        self.assertEqual(
            calcular_limite_inferior(Instancia(2, 2, duracoes)),
            LIMITE_INTEIRO // 2 + 1,
        )

    def test_instancias_construidas_diretamente_invalidas(self):
        instancias = [
            None,
            Instancia(0, 2, []),
            Instancia(1, 0, [1]),
            Instancia(True, 2, [1]),
            Instancia(1, False, [1]),
            Instancia(2, 1, [1]),
            Instancia(1, 1, [0]),
            Instancia(1, 1, [-1]),
            Instancia(1, 1, [1.5]),
            Instancia(1, 1, [True]),
            Instancia(1, 1, [LIMITE_INTEIRO + 1]),
            Instancia(2, 1, [LIMITE_INTEIRO, 1]),
            Instancia(1, LIMITE_INTEIRO + 1, [1]),
            Instancia(1, 1, None),
        ]
        for instancia in instancias:
            with self.subTest(instancia=instancia):
                with self.assertRaises(ValueError):
                    calcular_limite_inferior(instancia)

    def test_nao_modifica_instancia(self):
        instancia = Instancia(3, 2, [2, 8, 4])
        copia = deepcopy(instancia)
        calcular_limite_inferior(instancia)
        self.assertEqual(instancia, copia)


class TestSolucao(unittest.TestCase):
    def setUp(self):
        self.instancia = Instancia(5, 2, [8, 7, 6, 5, 4])
        self.resultado = Resultado([[1, 4, 5], [2, 3]], [17, 13], 17, 15)

    def test_solucao_viavel_nao_precisa_ser_otima(self):
        self.assertIsNone(validar_solucao(self.instancia, self.resultado))

    def test_tarefas_repetidas_sao_distintas(self):
        instancia = Instancia(2, 2, [3, 3])
        resultado = Resultado([[1], [2]], [3, 3], 3, 3)
        validar_solucao(instancia, resultado)
        resultado.atribuicoes[1] = [1]
        with self.assertRaisesRegex(ValueError, "mais de uma vez"):
            validar_solucao(instancia, resultado)

    def test_processadores_vazios(self):
        validar_solucao(
            Instancia(2, 4, [8, 7]),
            Resultado([[1], [2], [], []], [8, 7, 0, 0], 8, 8),
        )

    def test_um_processador(self):
        validar_solucao(
            Instancia(3, 1, [8, 7, 6]),
            Resultado([[1, 2, 3]], [21], 21, 21),
        )

    def test_cargas_makespan_limite_e_formato_adulterados(self):
        alteracoes = [
            {"cargas": [18, 13]},
            {"cargas": [-1, 13]},
            {"cargas": [17.0, 13]},
            {"cargas": [17]},
            {"cargas": {}},
            {"makespan": 16},
            {"makespan": 17.0},
            {"limite_inferior": 14},
            {"limite_inferior": 15.0},
            {"situacao": "desconhecida"},
            {"atribuicoes": [[1, 4, 5]]},
            {"atribuicoes": [[], [], []]},
            {"atribuicoes": {}},
            {"atribuicoes": [None, [2, 3]]},
            {"atribuicoes": [[1, 4], [2, 3]], "cargas": [13, 13], "makespan": 13},
        ]
        for alteracao in alteracoes:
            with self.subTest(alteracao=alteracao):
                resultado = replace(self.resultado, **alteracao)
                copia = deepcopy((self.instancia, resultado))
                with self.assertRaises(ValueError):
                    validar_solucao(self.instancia, resultado)
                self.assertEqual((self.instancia, resultado), copia)

    def test_identidades_invalidas(self):
        for identidade in (0, -1, 6, 1.0, True, "1"):
            with self.subTest(identidade=identidade):
                resultado = deepcopy(self.resultado)
                resultado.atribuicoes[0][0] = identidade
                with self.assertRaises(ValueError):
                    validar_solucao(self.instancia, resultado)

    def test_situacoes_com_solucao_preservam_viabilidade(self):
        # O verificador nao afirma que o algoritmo comprovou optimalidade.
        for situacao in SITUACOES:
            with self.subTest(situacao=situacao):
                validar_solucao(self.instancia, replace(self.resultado, situacao=situacao))

    def test_resultado_sem_incumbente_nao_e_solucao(self):
        for situacao in ("tempo_limite", "limite_recursos"):
            with self.subTest(situacao=situacao):
                resultado = Resultado(None, None, None, 15, situacao)
                with self.assertRaises(ValueError):
                    validar_solucao(self.instancia, resultado)

    def test_resultado_ausente(self):
        with self.assertRaises(ValueError):
            validar_solucao(self.instancia, None)

    def test_preserva_instancia_e_resultado_validos(self):
        copia = deepcopy((self.instancia, self.resultado))
        validar_solucao(self.instancia, self.resultado)
        self.assertEqual((self.instancia, self.resultado), copia)

    def test_carga_no_limite_numerico(self):
        validar_solucao(
            Instancia(1, 1, [LIMITE_INTEIRO]),
            Resultado([[1]], [LIMITE_INTEIRO], LIMITE_INTEIRO, LIMITE_INTEIRO),
        )


class TestModuloC(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        compilador = shutil.which("gcc")
        if compilador is None:
            raise RuntimeError("GCC indisponivel: a validacao C nao pode ser omitida.")
        pasta_build = RAIZ / "build"
        pasta_build.mkdir(exist_ok=True)
        cls.executavel = pasta_build / "test_utils.exe"
        cls.flags = [compilador, "-std=c11", "-Wall", "-Wextra", "-Wpedantic",
                     "-Wconversion", "-Werror"]
        comando = cls.flags + [
            "-include", "testes/auxiliares/alocacao.h", "testes/auxiliares/alocacao.c", "C/utils/utils.c", "testes/contratos/test_utils.c",
            "-o", str(cls.executavel),
        ]
        compilacao = subprocess.run(
            comando, cwd=RAIZ, capture_output=True, text=True, timeout=60,
        )
        if compilacao.returncode != 0:
            raise RuntimeError(f"Falha ao compilar C:\n{compilacao.stdout}\n{compilacao.stderr}")

    def test_verificacoes_c(self):
        resultado = subprocess.run(
            [str(self.executavel)], cwd=RAIZ, capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(resultado.returncode, 0, resultado.stdout + resultado.stderr)
        self.assertIn("0 falhas.", resultado.stdout)

    def test_equivalencia_dos_arquivos_compartilhados(self):
        resultado = subprocess.run(
            [str(self.executavel), "--casos"],
            cwd=RAIZ, capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(resultado.returncode, 0, resultado.stdout + resultado.stderr)
        linhas_c = list(csv.reader(resultado.stdout.splitlines(), delimiter=";"))
        manifesto = ler_manifesto()
        self.assertEqual(len(linhas_c), len(manifesto))
        for caso, linha_c in zip(manifesto, linhas_c):
            with self.subTest(arquivo=caso["arquivo"]):
                nome, codigo_c, n_c, m_c, limite_c, duracoes_c = linha_c
                self.assertEqual(nome, caso["arquivo"])
                try:
                    instancia = ler_instancia(CASOS / nome)
                except OSError:
                    self.assertEqual(int(codigo_c), 2)
                except ValueError:
                    self.assertEqual(int(codigo_c), 1)
                else:
                    self.assertEqual(int(codigo_c), 0)
                    self.assertEqual(int(n_c), instancia.n)
                    self.assertEqual(int(m_c), instancia.m)
                    self.assertEqual(int(limite_c), calcular_limite_inferior(instancia))
                    self.assertEqual(list(map(int, duracoes_c.split(","))), instancia.duracoes)

    def test_compilacao_de_producao_sem_instrumentacao(self):
        resultado = subprocess.run(
            self.flags + ["-c", "C/utils/utils.c", "-o", str(RAIZ / "build" / "utils.o")],
            cwd=RAIZ, capture_output=True, text=True, timeout=60,
        )
        self.assertEqual(resultado.returncode, 0, resultado.stdout + resultado.stderr)


if __name__ == "__main__":
    unittest.main()
