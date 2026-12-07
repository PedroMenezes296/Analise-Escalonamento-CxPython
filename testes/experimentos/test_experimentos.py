"""DAD, EXP e ANA: reproducao, integridade, estatistica e rodada real pequena."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from scripts.geracao.gerar_instancias import gerar_conjunto, validar_manifesto, sha256
from scripts.coleta.executar_experimentos import executar_rodada, quantuns, coletar_amostra
from scripts.analise.analisar_resultados import analisar, derivar_metricas, resumir, ler_rodada
from scripts.analise.graficos import criar_graficos, resumo_amostras
from Python.utils.utils import Instancia


def amostra(tempo=1.0, status="concluido", makespan=17, lb=15, prova=False, ordem=1):
    return dict(
        id="exemplo", sha256="checksum", classe="pequenas", familia="dispersas", n=5, m=2,
        linguagem="C", algoritmo="rr-ia", q=2, repeticao=ordem, ordem=ordem,
        amostra_valida=True, status=status, tempo_segundos=tempo, makespan=makespan,
        limite_inferior=lb, otimo_comprovado=prova,
    )


class TestDados(unittest.TestCase):
    def test_regeneracao_85_arquivos_e_metadados(self):
        with tempfile.TemporaryDirectory() as temporario:
            a, b = Path(temporario) / "a", Path(temporario) / "b"
            linhas = gerar_conjunto(a)
            gerar_conjunto(b)
            self.assertEqual(len(linhas), 85)
            self.assertEqual(sum(i["classe"] != "correcao" for i in linhas), 81)
            for caminho in a.rglob("*"):
                if caminho.is_file():
                    self.assertEqual(caminho.read_bytes(), (b / caminho.relative_to(a)).read_bytes())
            self.assertEqual({i["familia"] for i in linhas}, {"proximas", "dispersas", "dominante", "manual"})
            self.assertEqual({i["m"] for i in linhas if i["classe"] != "correcao"}, {"2", "4", "8"})
            with self.assertRaises(FileExistsError):
                gerar_conjunto(a)

    def test_alteracao_do_arquivo_e_metadado_e_detectada(self):
        with tempfile.TemporaryDirectory() as temporario:
            dados = Path(temporario) / "dados"
            linhas = gerar_conjunto(dados)
            caminho = dados / linhas[0]["caminho"]
            original = caminho.read_bytes()
            caminho.write_bytes(original + b"\n")
            with self.assertRaisesRegex(ValueError, "Checksum"):
                validar_manifesto(dados)
            caminho.write_bytes(original)
            manifesto = dados / "manifesto.csv"
            texto = manifesto.read_text(encoding="utf-8")
            manifesto.write_text(texto.replace(",6,2,42,", ",7,2,42,", 1), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Metadados"):
                validar_manifesto(dados)


class TestMetricas(unittest.TestCase):
    def test_contagem_do_grafico_usa_execucoes_e_nao_instancias(self):
        linhas = [amostra(tempo=tempo, ordem=i) for i, tempo in enumerate((1, 2, 3), 1)]
        linhas[1]["status"] = "tempo_limite"
        linhas[2]["amostra_valida"] = False
        resumo = resumo_amostras(linhas)
        self.assertEqual((resumo["amostras"], resumo["concluidas"],
                          resumo["timeouts"], resumo["falhas"]), (3, 1, 1, 1))
        self.assertEqual(resumo["mediana"], 1)

    def test_graficos_respeitam_tamanhos_e_prova(self):
        def linhas_para(ns):
            linhas = []
            for n in ns:
                for linguagem in ("C", "Python"):
                    for algoritmo in ("rr-ia", "exato"):
                        for repeticao in range(1, 4):
                            linha = amostra(tempo=float(n + repeticao), ordem=repeticao)
                            linha.update(id=f"instancia_{n}", sha256=f"hash_{n}", n=n,
                                         linguagem=linguagem, algoritmo=algoritmo, q=1,
                                         repeticao=repeticao, makespan=20 if algoritmo == "rr-ia" else 18,
                                         otimo_comprovado=(algoritmo == "exato" and n != 7))
                            if n == 10 and linguagem == "C" and algoritmo == "exato":
                                if repeticao == 2:
                                    linha.update(status="tempo_limite", otimo_comprovado=False)
                                elif repeticao == 3:
                                    linha.update(status="falha", amostra_valida=False,
                                                 otimo_comprovado=False)
                            linhas.append(linha)
            return linhas

        with tempfile.TemporaryDirectory() as temporario:
            destino = Path(temporario)
            for rodada, ns, tempo in (("ensaio", [6], False),
                                      ("crescimento", [6, 7, 8], True),
                                      ("matriz_teste", [6, 7, 8, 9], False),
                                      ("matriz_teste", [6, 7, 8, 9, 10], True)):
                metricas = derivar_metricas(linhas_para(ns))
                arquivos = criar_graficos(metricas, resumir(metricas), destino, rodada)
                self.assertEqual(any("tempo_por_n" in p for p in arquivos), tempo)
                self.assertEqual(any("tempo_linguagens" in p for p in arquivos), tempo)
                conclusoes = destino / "algoritmos_c" / f"{rodada}_conclusoes.md"
                self.assertIn("3 execuções", conclusoes.read_text(encoding="utf-8"))
                if 10 in ns:
                    self.assertIn("1 prazo; 0 recursos; 1 falha externa",
                                  conclusoes.read_text(encoding="utf-8"))
                    tempo_texto = (destino / "algoritmos_c" /
                                   f"{rodada}_tempo_por_n.md").read_text(encoding="utf-8")
                    self.assertIn("n=10, exato: 1/3 conclusões, 1 prazo", tempo_texto)
                desvio = (destino / "algoritmos_c" / f"{rodada}_desvio_otimo.md").read_text(encoding="utf-8")
                self.assertNotIn("instancia_7:", desvio)
                self.assertFalse(any("makespan" in p or "quantum" in p for p in arquivos))

    def test_quantuns_sem_duplicatas_e_sem_fora_do_dominio(self):
        self.assertEqual(quantuns(1), [1])
        self.assertEqual(quantuns(2), [1, 2])
        self.assertEqual(quantuns(5), [1, 2, 4, 5])

    def test_desvios_otimo_desconhecido_e_lb_nao_atingivel(self):
        resultado = derivar_metricas([amostra()])[0]
        self.assertEqual(resultado["otimo"], "")
        self.assertEqual(resultado["desvio_otimo_percentual"], "")
        self.assertAlmostEqual(resultado["desvio_lb_percentual"], 13.3333333)
        prova = amostra(makespan=15, prova=True, ordem=2)
        resultado = derivar_metricas([amostra(), prova])[0]
        self.assertAlmostEqual(resultado["desvio_otimo_percentual"], 13.3333333)
        resultado = derivar_metricas([amostra(makespan=6, lb=5, prova=True)])[0]
        self.assertEqual(resultado["desvio_otimo_percentual"], 0)
        self.assertEqual(resultado["desvio_lb_percentual"], 20)

    def test_conflito_de_provas_bloqueia_analise(self):
        with self.assertRaisesRegex(ValueError, "divergentes"):
            derivar_metricas([amostra(makespan=15, prova=True), amostra(makespan=16, prova=True)])

    def test_mediana_nao_mistura_timeout_recurso_ou_falha(self):
        linhas = [amostra(t, ordem=i) for i, t in enumerate([1, 3, 2, 5, 4], start=1)]
        linhas += [amostra(30, "tempo_limite"), amostra(0.1, "limite_recursos", makespan=None)]
        falha = amostra(0, "falha", makespan=None)
        falha["amostra_valida"] = False
        linhas.append(falha)
        resumo = resumir(derivar_metricas(linhas))[0]
        self.assertEqual(resumo["tempo_mediano_segundos"], 3)
        self.assertEqual((resumo["concluidas"], resumo["timeouts"], resumo["recursos"], resumo["falhas"]), (5, 1, 1, 1))
        apenas = resumir(derivar_metricas([amostra(30, "tempo_limite")]))[0]
        self.assertEqual(apenas["tempo_mediano_segundos"], "")

    def test_erro_de_subprocesso_nao_e_amostra_valida(self):
        erro_simulado = subprocess.TimeoutExpired("teste", 60, output=b"saida parcial", stderr=b"diagnostico parcial")
        with patch("scripts.coleta.executar_experimentos.subprocess.run", side_effect=erro_simulado):
            saida, diagnostico, erro = coletar_amostra(["teste"], [], Instancia(1, 1, [1]), "exato", 1, 30)
            self.assertIsNone(saida)
            self.assertTrue(erro)
            self.assertIn("erro", diagnostico)
            self.assertEqual(diagnostico["stdout"], "saida parcial")
            self.assertEqual(diagnostico["stderr"], "diagnostico parcial")
            self.assertEqual(diagnostico["tipo_erro"], "prazo_externo")


class TestRodadaReal(unittest.TestCase):
    def test_coleta_analise_reproducao_e_preservacao(self):
        with tempfile.TemporaryDirectory() as temporario, redirect_stdout(StringIO()):
            pasta = Path(temporario)
            dados = pasta / "dados"
            gerar_conjunto(dados)
            ident = "pequenas_n0006_m02_proximas"
            rodada, falhas = executar_rodada(dados, pasta / "resultados", 1, 1.0, ids=[ident])
            self.assertEqual(falhas, 0)
            brutos = {p.name: sha256(p) for p in rodada.glob("resultados_*.csv")}
            resultado = analisar(rodada, graficos=False)
            self.assertEqual(resultado["amostras"], 12)
            antes = (rodada / "analise/resumo.csv").read_bytes()
            analisar(rodada, graficos=False)
            self.assertEqual(antes, (rodada / "analise/resumo.csv").read_bytes())
            self.assertEqual(brutos, {p.name: sha256(p) for p in rodada.glob("resultados_*.csv")})
            with self.assertRaises(FileExistsError):
                executar_rodada(dados, pasta / "resultados", 1, 1.0, ids=[ident], nome=rodada.name)
            csv = rodada / "resultados_c.csv"
            csv.write_bytes(csv.read_bytes() + b"\n")
            with self.assertRaisesRegex(ValueError, "alterados"):
                ler_rodada(rodada)
