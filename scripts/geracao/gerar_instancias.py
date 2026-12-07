"""Gera o conjunto fixo de dados: python -m scripts.geracao.gerar_instancias."""

import argparse
import csv
import hashlib
from pathlib import Path
import random

from Python.utils.utils import ler_instancia


VERSAO_GERADOR = "1.0"
MATRIZ = {"pequenas": [6, 10, 14], "medias": [20, 40, 80], "grandes": [200, 500, 1000]}
FAMILIAS = ["proximas", "dispersas", "dominante"]
CAMPOS = ["id", "caminho", "classe", "familia", "n", "m", "semente", "regra", "sha256", "otimo_conhecido"]


def sha256(caminho):
    return hashlib.sha256(Path(caminho).read_bytes()).hexdigest()


def gerar_conjunto(destino, semente=42):
    destino = Path(destino)
    destino.mkdir(parents=True, exist_ok=False)
    linhas = []

    def salvar(identificador, classe, familia, m, duracoes, seed, regra, otimo=""):
        pasta = destino / classe
        pasta.mkdir(exist_ok=True)
        caminho = pasta / f"{identificador}.txt"
        conteudo = f"{len(duracoes)} {m}\n" + " ".join(map(str, duracoes)) + "\n"
        caminho.write_bytes(conteudo.encode("ascii"))
        ler_instancia(caminho)
        linhas.append(dict(zip(CAMPOS, [
            identificador, caminho.relative_to(destino).as_posix(), classe, familia,
            len(duracoes), m, seed, regra, sha256(caminho), otimo,
        ])))

    numero = 0
    for classe, tamanhos in MATRIZ.items():
        for n in tamanhos:
            for m in (2, 4, 8):
                for familia in FAMILIAS:
                    seed = semente + numero
                    numero += 1
                    gerador = random.Random(seed)
                    if familia == "proximas":
                        duracoes = [gerador.randint(8, 12) for _ in range(n)]
                        regra = "n inteiros uniformes inclusivos entre 8 e 12"
                    elif familia == "dispersas":
                        duracoes = [gerador.randint(1, 100) for _ in range(n)]
                        regra = "n inteiros uniformes inclusivos entre 1 e 100"
                    else:
                        duracoes = [1000] + [gerador.randint(1, 10) for _ in range(n - 1)]
                        regra = "primeira duracao 1000; demais uniformes inclusivas entre 1 e 10"
                    salvar(f"{classe}_n{n:04d}_m{m:02d}_{familia}", classe, familia, m, duracoes, seed, regra)
    for nome, m, duracoes, otimo in (
        ("exemplo", 2, [8, 7, 6, 5, 4], 15), ("lb_nao_atingivel", 2, [3, 3, 3], 6),
        ("mais_processadores", 4, [8, 7], 8), ("um_processador", 1, [8, 7, 6], 21),
    ):
        salvar(nome, "correcao", "manual", m, duracoes, "", "caso manual com prova por enumeracao ou argumento direto", otimo)
    with (destino / "manifesto.csv").open("w", encoding="utf-8", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=CAMPOS, lineterminator="\n")
        escritor.writeheader()
        escritor.writerows(linhas)
    return validar_manifesto(destino)


def validar_manifesto(pasta):
    pasta = Path(pasta).resolve()
    with (pasta / "manifesto.csv").open(encoding="utf-8", newline="") as arquivo:
        leitor = csv.DictReader(arquivo)
        if leitor.fieldnames != CAMPOS:
            raise ValueError("Esquema incorreto do manifesto.")
        linhas = list(leitor)
    if not linhas:
        raise ValueError("Manifesto vazio.")
    ids, caminhos = set(), set()
    for linha in linhas:
        caminho = (pasta / linha["caminho"]).resolve()
        if not caminho.is_relative_to(pasta) or linha["id"] in ids or caminho in caminhos:
            raise ValueError("Caminho fora do conjunto ou identificador/caminho repetido.")
        ids.add(linha["id"])
        caminhos.add(caminho)
        if sha256(caminho) != linha["sha256"]:
            raise ValueError(f"Checksum divergente: {linha['id']}")
        instancia = ler_instancia(caminho)
        if (instancia.n, instancia.m) != (int(linha["n"]), int(linha["m"])):
            raise ValueError(f"Metadados divergentes: {linha['id']}")
        if caminho.parent.name != linha["classe"]:
            raise ValueError(f"Classe divergente: {linha['id']}")
    return linhas


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--destino", type=Path, default=Path("data"))
    parser.add_argument("--semente", type=int, default=42)
    parser.add_argument("--verificar", action="store_true", help="conferir conjunto existente sem modifica-lo")
    args = parser.parse_args()
    try:
        linhas = validar_manifesto(args.destino) if args.verificar else gerar_conjunto(args.destino, args.semente)
    except (OSError, ValueError) as erro:
        parser.exit(1, f"Erro: {erro}\n")
    print(f"Conjunto validado: {len(linhas)} instancias em {args.destino}.")


if __name__ == "__main__":
    main()
