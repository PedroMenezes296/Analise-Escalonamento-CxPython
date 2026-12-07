"""Relogio compartilhado exclusivamente pelos testes Python."""


class RelogioControlado:
    def __init__(self, expirar_em=None):
        self.chamadas = 0
        self.expirar_em = expirar_em

    def __call__(self):
        chamada = self.chamadas
        self.chamadas += 1
        return 2.0 if self.expirar_em is not None and chamada >= self.expirar_em else 0.0
