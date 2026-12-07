"""Testes do exato com oraculo sem podas e relogio controlado."""

from copy import deepcopy
from importlib import import_module
from math import inf, nan
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from testes.auxiliares.oraculo import oraculo_exaustivo, casos_pequenos
from testes.auxiliares.relogio_python import RelogioControlado

from Python.branch_bound.branch_bound import LIMITE_PROFUNDIDADE_PADRAO, branch_bound
from Python.rr_adaptativo.rr_adaptativo import rr_adaptativo
from Python.utils.utils import Instancia, LIMITE_INTEIRO, Resultado, validar_solucao


class TestBranchBound(unittest.TestCase):
    def setUp(self):
        self.instancia = Instancia(5, 2, [8, 7, 6, 5, 4])

    def conferir_otimo(self, instancia, esperado, **opcoes):
        copia = deepcopy(instancia)
        resultado = branch_bound(instancia, **opcoes)
        self.assertEqual(resultado.situacao, "otimo")
        self.assertEqual(resultado.makespan, esperado)
        validar_solucao(instancia, resultado)
        self.assertEqual(instancia, copia)
        return resultado

    def test_exemplo_otimo_15(self):
        resultado = self.conferir_otimo(self.instancia, 15)
        self.assertEqual(resultado.atribuicoes, [[1, 2], [3, 4, 5]])

    def test_lb_nao_atingivel(self):
        resultado = self.conferir_otimo(Instancia(3, 2, [3, 3, 3]), 6)
        self.assertEqual(resultado.limite_inferior, 5)

    def test_um_processador_e_processadores_extras(self):
        self.conferir_otimo(Instancia(3, 1, [8, 7, 6]), 21)
        self.conferir_otimo(Instancia(2, 4, [8, 7]), 8)
        self.conferir_otimo(Instancia(1, 1, [7]), 7)

    def test_identidade_no_exemplo_da_spec(self):
        resultado = self.conferir_otimo(Instancia(3, 2, [2, 8, 4]), 8)
        self.assertIn([2], resultado.atribuicoes)

    def test_ordenacao_preserva_identidades_em_busca_com_melhoria(self):
        instancia = Instancia(5, 2, [4, 5, 6, 7, 8])
        self.assertEqual(rr_adaptativo(instancia, 1).makespan, 18)
        resultado = self.conferir_otimo(instancia, 15)
        self.assertEqual(resultado.atribuicoes, [[4, 5], [1, 2, 3]])

    def test_oraculo_em_84_configuracoes(self):
        configuracoes = 0
        for instancia in casos_pequenos():
            esperado = oraculo_exaustivo(instancia)
            for q in range(1, instancia.n + 1):
                with self.subTest(n=instancia.n, m=instancia.m, q=q):
                    self.conferir_otimo(instancia, esperado, q=q)
                configuracoes += 1
        self.assertEqual(configuracoes, 84)

    def test_quantum_configuravel(self):
        for q in range(1, 6):
            with self.subTest(q=q):
                self.conferir_otimo(self.instancia, 15, q=q)

    def test_limite_numerico(self):
        self.conferir_otimo(
            Instancia(2, 2, [LIMITE_INTEIRO // 2, LIMITE_INTEIRO // 2 + 1]),
            LIMITE_INTEIRO // 2 + 1,
        )
        self.conferir_otimo(Instancia(1, 1, [LIMITE_INTEIRO]), LIMITE_INTEIRO)
        self.conferir_otimo(
            Instancia(3, 2, [LIMITE_INTEIRO - 10, 5, 5]), LIMITE_INTEIRO - 10, q=3,
        )

    def test_profundidade_padrao_e_configuravel(self):
        self.assertEqual(LIMITE_PROFUNDIDADE_PADRAO, 256)
        resultado = branch_bound(self.instancia, limite_profundidade=1)
        self.assertEqual(resultado.situacao, "limite_recursos")
        self.assertEqual(resultado.makespan, 17)
        validar_solucao(self.instancia, resultado)
        self.conferir_otimo(self.instancia, 15, limite_profundidade=256)

    def test_prova_antes_de_precisar_expandir_profundidade(self):
        self.conferir_otimo(Instancia(300, 1, [1] * 300), 300, limite_profundidade=1)

    def test_prazo_antes_da_incumbente(self):
        with patch("Python.branch_bound.branch_bound.perf_counter", side_effect=RelogioControlado(1)):
            resultado = branch_bound(self.instancia, limite_segundos=1)
        self.assertEqual(resultado.situacao, "tempo_limite")
        self.assertIsNone(resultado.atribuicoes)
        self.assertIsNone(resultado.cargas)
        self.assertIsNone(resultado.makespan)
        self.assertEqual(resultado.limite_inferior, 15)

    def test_prazo_com_incumbente_entre_etapas_e_na_busca(self):
        for corte in (2, 3, 4, 6):
            with self.subTest(corte=corte):
                with patch("Python.branch_bound.branch_bound.perf_counter", side_effect=RelogioControlado(corte)):
                    resultado = branch_bound(self.instancia, limite_segundos=1)
                self.assertEqual(resultado.situacao, "tempo_limite")
                self.assertEqual(resultado.makespan, 17)
                validar_solucao(self.instancia, resultado)

    def test_prova_dentro_do_prazo(self):
        with patch("Python.branch_bound.branch_bound.perf_counter", side_effect=RelogioControlado()):
            self.conferir_otimo(self.instancia, 15, limite_segundos=1)

    def test_prazo_apos_melhoria_preserva_nova_incumbente(self):
        modulo = import_module("Python.branch_bound.branch_bound")
        copiar = modulo._copiar_solucao
        relogio = unittest.mock.Mock(return_value=0.0)

        def copiar_e_expirar(busca, makespan):
            nova = copiar(busca, makespan)
            relogio.return_value = 2.0
            return nova

        with patch("Python.branch_bound.branch_bound.perf_counter", relogio):
            with patch("Python.branch_bound.branch_bound._copiar_solucao", side_effect=copiar_e_expirar):
                resultado = branch_bound(self.instancia, limite_segundos=1)
        self.assertEqual(resultado.situacao, "tempo_limite")
        self.assertEqual(resultado.makespan, 15)
        validar_solucao(self.instancia, resultado)

    def test_prazo_cooperativo_aguarda_rr_ia(self):
        relogio = unittest.mock.Mock(return_value=0.0)

        def preparar(instancia, q):
            resultado = rr_adaptativo(instancia, q)
            relogio.return_value = 2.0
            return resultado

        with patch("Python.branch_bound.branch_bound.perf_counter", relogio):
            with patch("Python.branch_bound.branch_bound.rr_adaptativo", side_effect=preparar) as rr:
                resultado = branch_bound(self.instancia, limite_segundos=1)
        rr.assert_called_once_with(self.instancia, 1)
        self.assertEqual(resultado.situacao, "tempo_limite")
        self.assertEqual(resultado.makespan, 17)
        validar_solucao(self.instancia, resultado)

    def test_falha_na_incumbente_retorna_recursos_sem_solucao(self):
        with patch("Python.branch_bound.branch_bound.rr_adaptativo", side_effect=MemoryError):
            resultado = branch_bound(self.instancia)
        self.assertEqual(resultado.situacao, "limite_recursos")
        self.assertIsNone(resultado.makespan)
        self.assertEqual(resultado.limite_inferior, 15)

    def test_falha_na_copia_preserva_incumbente_e_restaura_estado(self):
        capturada = {}

        def falhar(busca, makespan):
            capturada["busca"] = busca
            raise MemoryError

        with patch("Python.branch_bound.branch_bound._copiar_solucao", side_effect=falhar):
            resultado = branch_bound(self.instancia)
        self.assertEqual(resultado.situacao, "limite_recursos")
        self.assertEqual(resultado.makespan, 17)
        self.assertEqual(capturada["busca"].cargas, [0, 0])
        self.assertEqual(capturada["busca"].destinos, [-1] * 5)
        validar_solucao(self.instancia, resultado)

    def test_recursion_error_preserva_solucao_sem_mudar_limite_global(self):
        limite = sys.getrecursionlimit()
        with patch("Python.branch_bound.branch_bound._buscar", side_effect=RecursionError):
            resultado = branch_bound(self.instancia)
        self.assertEqual(resultado.situacao, "limite_recursos")
        self.assertEqual(sys.getrecursionlimit(), limite)
        validar_solucao(self.instancia, resultado)

    def test_falha_no_relogio(self):
        with patch("Python.branch_bound.branch_bound.perf_counter", side_effect=OSError):
            resultado = branch_bound(self.instancia, limite_segundos=1)
        self.assertEqual(resultado.situacao, "limite_recursos")
        self.assertIsNone(resultado.makespan)

    def test_repeticoes_independentes(self):
        primeiro = self.conferir_otimo(self.instancia, 15)
        segundo = self.conferir_otimo(self.instancia, 15)
        primeiro.atribuicoes[0].append(99)
        primeiro.cargas[0] = 0
        validar_solucao(self.instancia, segundo)
        self.assertEqual(self.instancia.duracoes, [8, 7, 6, 5, 4])

    def test_opcoes_invalidas(self):
        casos = (
            {"q": 0}, {"q": 6}, {"q": True}, {"q": 1.5},
            {"limite_profundidade": 0}, {"limite_profundidade": -1},
            {"limite_profundidade": True}, {"limite_profundidade": 1.5},
            {"limite_profundidade": LIMITE_INTEIRO + 1},
            {"limite_segundos": 0}, {"limite_segundos": -1},
            {"limite_segundos": True}, {"limite_segundos": "1"},
            {"limite_segundos": inf}, {"limite_segundos": nan},
            {"limite_segundos": 10**400},
        )
        for opcoes in casos:
            with self.subTest(opcoes=opcoes):
                with self.assertRaises(ValueError):
                    branch_bound(self.instancia, **opcoes)

    def test_instancias_invalidas(self):
        for instancia in (None, Instancia(0, 2, []), Instancia(1, 0, [1]),
                          Instancia(2, 1, [LIMITE_INTEIRO, 1])):
            with self.subTest(instancia=instancia):
                with self.assertRaises(ValueError):
                    branch_bound(instancia)


class TestBranchBoundC(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raiz = Path(__file__).resolve().parents[2]
        compilador = shutil.which("gcc")
        if compilador is None:
            raise RuntimeError("GCC indisponivel: a validacao C nao pode ser omitida.")
        (cls.raiz / "build").mkdir(exist_ok=True)
        cls.controlado = cls.raiz / "build" / "test_branch_bound.exe"
        cls.real = cls.raiz / "build" / "test_branch_bound_real.exe"
        cls.flags = [compilador, "-std=c11", "-Wall", "-Wextra", "-Wpedantic",
                     "-Wconversion", "-Werror"]
        fontes = ["testes/auxiliares/alocacao.c", "C/utils/utils.c", "C/rr_adaptativo/rr_adaptativo.c",
                  "C/branch_bound/branch_bound.c", "testes/algoritmos/test_branch_bound.c"]
        variantes = [
            (cls.controlado, ["-DRELOGIO_CONTROLADO", "testes/auxiliares/relogio_controlado.c"]),
            (cls.real, ["C/relogio/relogio.c"]),
        ]
        for executavel, relogio in variantes:
            comando = cls.flags + ["-include", "testes/auxiliares/alocacao.h"] + fontes + relogio
            comando += ["-o", str(executavel)]
            resultado = subprocess.run(
                comando, cwd=cls.raiz, capture_output=True, text=True, timeout=60,
            )
            if resultado.returncode != 0:
                raise RuntimeError(f"Falha ao compilar exato C:\n{resultado.stdout}\n{resultado.stderr}")

    def test_verificacoes_c_relogio_controlado(self):
        resultado = subprocess.run(
            [str(self.controlado)], cwd=self.raiz, capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(resultado.returncode, 0, resultado.stdout + resultado.stderr)
        self.assertIn("0 falhas.", resultado.stdout)

    def test_verificacoes_c_relogio_real(self):
        resultado = subprocess.run(
            [str(self.real)], cwd=self.raiz, capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(resultado.returncode, 0, resultado.stdout + resultado.stderr)
        self.assertIn("0 falhas.", resultado.stdout)

    def conferir_arquivo(self, caminho, instancia, q, profundidade=256):
        processo = subprocess.run(
            [str(self.real), "--resolver", str(caminho), str(q), str(profundidade)],
            cwd=self.raiz, capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(processo.returncode, 0, processo.stdout + processo.stderr)
        situacao, possui, makespan, limite, cargas, atribuicoes = (
            processo.stdout.rstrip("\r\n").split(";")
        )
        estados = {1: "otimo", 2: "tempo_limite", 3: "limite_recursos"}
        resultado_c = Resultado(
            [list(map(int, lista.split(","))) if lista else []
             for lista in atribuicoes.split("|")] if int(possui) else None,
            list(map(int, cargas.split(","))) if int(possui) else None,
            int(makespan) if int(possui) else None,
            int(limite), estados[int(situacao)],
        )
        if int(possui):
            validar_solucao(instancia, resultado_c)
        self.assertEqual(
            resultado_c, branch_bound(instancia, q=q, limite_profundidade=profundidade),
        )
        return resultado_c

    def test_equivalencia_e_oraculo_em_106_configuracoes(self):
        manuais = [
            Instancia(5, 2, [8, 7, 6, 5, 4]),
            Instancia(3, 2, [3, 3, 3]),
            Instancia(3, 2, [2, 8, 4]),
            Instancia(5, 2, [4, 5, 6, 7, 8]),
            Instancia(3, 2, [LIMITE_INTEIRO - 10, 5, 5]),
            Instancia(2, 4, [8, 7]),
            Instancia(1, 1, [LIMITE_INTEIRO]),
        ]
        configuracoes = 0
        with tempfile.TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "exato com espacos.txt"
            for instancia in manuais + list(casos_pequenos()):
                otimo = oraculo_exaustivo(instancia)
                caminho.write_text(
                    f"{instancia.n} {instancia.m}\n"
                    + " ".join(map(str, instancia.duracoes)) + "\n", encoding="utf-8",
                )
                for q in range(1, instancia.n + 1):
                    with self.subTest(duracoes=instancia.duracoes, m=instancia.m, q=q):
                        resultado = self.conferir_arquivo(caminho, instancia, q)
                        self.assertEqual(resultado.situacao, "otimo")
                        self.assertEqual(resultado.makespan, otimo)
                    configuracoes += 1
        self.assertEqual(configuracoes, 106)

    def test_equivalencia_apos_interrupcao_por_profundidade(self):
        instancia = Instancia(5, 2, [8, 7, 6, 5, 4])
        caminho = self.raiz / "testes" / "casos" / "exemplo.txt"
        resultado = self.conferir_arquivo(caminho, instancia, 1, profundidade=1)
        self.assertEqual(resultado.situacao, "limite_recursos")
        self.assertEqual(resultado.makespan, 17)

    def test_compilacao_de_producao_sem_instrumentacao(self):
        for fonte in ("branch_bound", "relogio"):
            with self.subTest(fonte=fonte):
                processo = subprocess.run(
                    self.flags + ["-c", f"C/{fonte}/{fonte}.c", "-o",
                                  str(self.raiz / "build" / f"{fonte}.o")],
                    cwd=self.raiz, capture_output=True, text=True, timeout=60,
                )
                self.assertEqual(processo.returncode, 0, processo.stdout + processo.stderr)


if __name__ == "__main__":
    unittest.main()
