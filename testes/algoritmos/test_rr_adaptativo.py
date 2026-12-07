"""Criterios de aceitacao da spec 02 e equivalencia do RR-IA."""

from copy import deepcopy
from pathlib import Path
import random
import shutil
import subprocess
import tempfile
import unittest

from Python.rr_adaptativo.rr_adaptativo import rr_adaptativo
from Python.utils.utils import Instancia, LIMITE_INTEIRO, Resultado, ler_instancia, validar_solucao


def referencia_gulosa(instancia):
    """Referencia independente para q=1: escolhe a menor carga a cada tarefa."""
    cargas = [0] * instancia.m
    atribuicoes = [[] for _ in range(instancia.m)]
    for identidade, duracao in enumerate(instancia.duracoes, start=1):
        processador = min(range(instancia.m), key=lambda j: (cargas[j], j))
        atribuicoes[processador].append(identidade)
        cargas[processador] += duracao
    return atribuicoes, cargas


class TestRRAdaptativo(unittest.TestCase):
    def conferir(self, instancia, q, atribuicoes, cargas, limite):
        copia = deepcopy(instancia)
        resultado = rr_adaptativo(instancia, q)
        esperado = Resultado(atribuicoes, cargas, max(cargas), limite)
        self.assertEqual(resultado, esperado)
        validar_solucao(instancia, resultado)
        self.assertEqual(instancia, copia)
        return resultado

    def test_exemplo_e_ultimo_ciclo_incompleto(self):
        self.conferir(
            Instancia(5, 2, [8, 7, 6, 5, 4]), 2,
            [[1, 4, 5], [2, 3]], [17, 13], 15,
        )

    def test_quantum_igual_a_n(self):
        self.conferir(
            Instancia(5, 2, [8, 7, 6, 5, 4]), 5,
            [[1, 3, 5], [2, 4]], [18, 12], 15,
        )

    def test_quantum_maior_que_m_com_tres_ciclos(self):
        self.conferir(
            Instancia(7, 2, [8, 7, 6, 5, 4, 3, 2]), 3,
            [[1, 3, 5], [2, 4, 6, 7]], [18, 17], 18,
        )

    def test_empate_entre_minimos_que_nao_sao_m1(self):
        self.conferir(
            Instancia(5, 3, [3, 3, 3, 3, 3]), 2,
            [[1, 4], [2, 5], [3]], [6, 6, 3], 5,
        )

    def test_nao_ordena_e_preserva_identidades_repetidas(self):
        self.conferir(
            Instancia(4, 2, [2, 8, 4, 2]), 2,
            [[1, 3], [2, 4]], [6, 10], 8,
        )

    def test_um_processador(self):
        for q in range(1, 6):
            with self.subTest(q=q):
                self.conferir(
                    Instancia(5, 1, [8, 7, 6, 5, 4]), q,
                    [[1, 2, 3, 4, 5]], [30], 30,
                )

    def test_mais_processadores_que_tarefas(self):
        for q in (1, 2):
            with self.subTest(q=q):
                self.conferir(
                    Instancia(2, 4, [8, 7]), q,
                    [[1], [2], [], []], [8, 7, 0, 0], 8,
                )

    def test_uma_tarefa(self):
        self.conferir(Instancia(1, 1, [7]), 1, [[1]], [7], 7)

    def test_limite_numerico(self):
        self.conferir(
            Instancia(2, 1, [LIMITE_INTEIRO // 2, LIMITE_INTEIRO // 2 + 1]), 2,
            [[1, 2]], [LIMITE_INTEIRO], LIMITE_INTEIRO,
        )

    def test_q_um_equivale_a_referencia_gulosa(self):
        gerador = random.Random(42)
        for n in range(1, 9):
            for m in range(1, 6):
                instancia = Instancia(n, m, [gerador.randint(1, 50) for _ in range(n)])
                with self.subTest(n=n, m=m):
                    resultado = rr_adaptativo(instancia, 1)
                    atribuicoes, cargas = referencia_gulosa(instancia)
                    self.assertEqual(resultado.atribuicoes, atribuicoes)
                    self.assertEqual(resultado.cargas, cargas)
                    validar_solucao(instancia, resultado)

    def test_repeticao_nao_compartilha_listas_ou_altera_entrada(self):
        instancia = Instancia(5, 2, [8, 7, 6, 5, 4])
        copia = deepcopy(instancia)
        primeiro = rr_adaptativo(instancia, 2)
        segundo = rr_adaptativo(instancia, 2)
        self.assertEqual(primeiro, segundo)
        primeiro.atribuicoes[0].append(99)
        primeiro.cargas[0] = 0
        self.assertEqual(segundo.atribuicoes, [[1, 4, 5], [2, 3]])
        self.assertEqual(segundo.cargas, [17, 13])
        self.assertEqual(instancia, copia)

    def test_rejeita_quantum_invalido(self):
        instancia = Instancia(2, 2, [8, 7])
        for q in (0, -1, 3, 1.5, True, "1", None):
            with self.subTest(q=q):
                with self.assertRaises(ValueError):
                    rr_adaptativo(instancia, q)
        self.assertEqual(instancia.duracoes, [8, 7])

    def test_rejeita_instancia_invalida(self):
        for instancia in (
            None, Instancia(0, 2, []), Instancia(1, 0, [1]),
            Instancia(2, 2, [1]), Instancia(1, 1, [0]),
            Instancia(2, 1, [LIMITE_INTEIRO, 1]),
        ):
            with self.subTest(instancia=instancia):
                with self.assertRaises(ValueError):
                    rr_adaptativo(instancia, 1)


class TestRRAdaptativoC(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raiz = Path(__file__).resolve().parents[2]
        compilador = shutil.which("gcc")
        if compilador is None:
            raise RuntimeError("GCC indisponivel: a validacao C nao pode ser omitida.")
        (cls.raiz / "build").mkdir(exist_ok=True)
        cls.executavel = cls.raiz / "build" / "test_rr_adaptativo.exe"
        cls.flags = [compilador, "-std=c11", "-Wall", "-Wextra", "-Wpedantic",
                     "-Wconversion", "-Werror"]
        comando = cls.flags + [
            "-include", "testes/auxiliares/alocacao.h", "testes/auxiliares/alocacao.c", "C/utils/utils.c",
            "C/rr_adaptativo/rr_adaptativo.c", "testes/algoritmos/test_rr_adaptativo.c", "-o", str(cls.executavel),
        ]
        compilacao = subprocess.run(
            comando, cwd=cls.raiz, capture_output=True, text=True, timeout=60,
        )
        if compilacao.returncode != 0:
            raise RuntimeError(f"Falha ao compilar RR-IA C:\n{compilacao.stdout}\n{compilacao.stderr}")

    def test_verificacoes_c(self):
        resultado = subprocess.run(
            [str(self.executavel)], cwd=self.raiz, capture_output=True, text=True, timeout=30,
        )
        self.assertEqual(resultado.returncode, 0, resultado.stdout + resultado.stderr)
        self.assertIn("0 falhas.", resultado.stdout)

    def conferir_arquivo(self, caminho, instancia, q):
        processo = subprocess.run(
            [str(self.executavel), "--resolver", str(caminho), str(q)],
            cwd=self.raiz, capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(processo.returncode, 0, processo.stdout + processo.stderr)
        self.assertEqual(processo.stderr, "")
        makespan, limite, situacao, cargas, atribuicoes = processo.stdout.rstrip("\r\n").split(";")
        self.assertEqual(int(situacao), 0)  # CONCLUIDO em C.
        resultado_c = Resultado(
            [list(map(int, lista.split(","))) if lista else []
             for lista in atribuicoes.split("|")],
            list(map(int, cargas.split(","))), int(makespan), int(limite),
        )
        validar_solucao(instancia, resultado_c)
        self.assertEqual(resultado_c, rr_adaptativo(instancia, q))

    def test_equivalencia_c_python_em_202_configuracoes(self):
        # 22 configuracoes manuais e 180 geradas, sempre com o mesmo arquivo e q.
        nomes = ("exemplo.txt", "repetidas.txt", "mais_processadores.txt",
                 "limite_soma.txt", "limite_individual.txt", "um_processador.txt",
                 "caminho com espacos.txt")
        configuracoes = 0
        for nome in nomes:
            caminho = self.raiz / "testes" / "casos" / nome
            instancia = ler_instancia(caminho)
            for q in range(1, instancia.n + 1):
                with self.subTest(arquivo=nome, q=q):
                    self.conferir_arquivo(caminho, instancia, q)
                configuracoes += 1

        gerador = random.Random(42)
        with tempfile.TemporaryDirectory() as pasta:
            caminho = Path(pasta) / "entrada com espacos.txt"
            for n in range(1, 9):
                for m in range(1, 6):
                    duracoes = [gerador.randint(1, 50) for _ in range(n)]
                    instancia = Instancia(n, m, duracoes)
                    caminho.write_text(
                        f"{n} {m}\n" + " ".join(map(str, duracoes)) + "\n",
                        encoding="utf-8",
                    )
                    for q in range(1, n + 1):
                        with self.subTest(n=n, m=m, q=q):
                            self.conferir_arquivo(caminho, instancia, q)
                        configuracoes += 1
        self.assertEqual(configuracoes, 202)

    def test_rejeita_quantum_textual_invalido(self):
        caminho = self.raiz / "testes" / "casos" / "exemplo.txt"
        for q in ("0", "-1", "1.5", "6"):
            with self.subTest(q=q):
                processo = subprocess.run(
                    [str(self.executavel), "--resolver", str(caminho), q],
                    cwd=self.raiz, capture_output=True, text=True, timeout=10,
                )
                self.assertNotEqual(processo.returncode, 0)
                self.assertEqual(processo.stdout, "")
                self.assertTrue(processo.stderr.strip())

    def test_compilacao_de_producao(self):
        processo = subprocess.run(
            self.flags + ["-c", "C/rr_adaptativo/rr_adaptativo.c", "-o",
                          str(self.raiz / "build" / "rr_adaptativo.o")],
            cwd=self.raiz, capture_output=True, text=True, timeout=60,
        )
        self.assertEqual(processo.returncode, 0, processo.stdout + processo.stderr)


if __name__ == "__main__":
    unittest.main()
