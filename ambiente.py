"""Mundo de Wumpus: geração do mapa, percepções e regras (Membro 1)."""
import random

INTERVALO_WUMPUS = 8
MAX_TENTATIVAS = 200
DIRECOES = [(-1, 0), (1, 0), (0, -1), (0, 1)]


def vizinhos(pos, n):
    """Células adjacentes (cima, baixo, esquerda, direita). pos = (linha, coluna)."""
    l, c = pos
    return [(l + dl, c + dc) for dl, dc in DIRECOES if 0 <= l + dl < n and 0 <= c + dc < n]


class Mundo:
    def __init__(self, n=6, qtd_wumpus=None, seed=None, movel=False):
        if not isinstance(n, int) or n < 4:
            raise ValueError("O tamanho deve ser um inteiro de pelo menos 4")
        self.n = n
        self.rng = random.Random(seed)
        self.qtd_wumpus = max(1, n * n // 25) if qtd_wumpus is None else qtd_wumpus
        # Reservamos duas células para os poços, uma para o início e outra para o ouro.
        if (not isinstance(self.qtd_wumpus, int) or isinstance(self.qtd_wumpus, bool)
                or not 1 <= self.qtd_wumpus <= n * n - 4):
            raise ValueError("Quantidade de Wumpus incompatível com o tamanho do mapa")
        self._gerar()
        self.agente = self.inicio
        self.vivo = True
        self.tem_ouro = False
        self.venceu = False
        self.fim = False
        self.flechas = 1
        self.grito = False
        self.passos = 0
        self.movel = movel          # Wumpus que se movimenta (extra)
        self.turnos = 0
        self.moveu = False

    def _gerar(self):
        """Gera um ambiente com posição inicial segura e sem cheiro."""

        celulas = [(l, c) for l in range(self.n) for c in range(self.n)]
        total = len(celulas)

        minimo = max(2, total // 10)
        capacidade = total - self.qtd_wumpus - 2
        minimo = min(minimo, capacidade)
        maximo = min(max(3, total * 16 // 100), capacidade)

        # Posições iniciais que comportam a quantidade de Wumpus
        inicios_validos = [
            pos for pos in celulas
            if total - 1 - len(vizinhos(pos, self.n)) >= self.qtd_wumpus
        ]

        for _ in range(MAX_TENTATIVAS):
            self.inicio = self.rng.choice(inicios_validos)

            # Impede Wumpus na posição inicial e nas suas vizinhas
            proibidas = {self.inicio} | set(vizinhos(self.inicio, self.n))

            candidatos = [x for x in celulas if x not in proibidas]

            self.wumpus = set(
                self.rng.sample(candidatos, self.qtd_wumpus)
            )

            # Os poços ainda podem ficar próximos ao início
            livres = [
                x for x in celulas
                if x != self.inicio and x not in self.wumpus
            ]

            self.rng.shuffle(livres)
            qtd_pocos = self.rng.randint(minimo, maximo)

            self.pocos = set(livres[:qtd_pocos])
            self.ouro = self.rng.choice(livres[qtd_pocos:])

            if self._tem_caminho():
                return

        # Estratégia alternativa após o limite de tentativas
        self.inicio = self.rng.choice(inicios_validos)
        self.ouro = self.rng.choice(vizinhos(self.inicio, self.n))

        proibidas = {self.inicio} | set(vizinhos(self.inicio, self.n))

        candidatos = [x for x in celulas if x not in proibidas]

        self.wumpus = set(
            self.rng.sample(candidatos, self.qtd_wumpus)
        )

        livres = [
            x for x in celulas
            if x not in {self.inicio, self.ouro}
            and x not in self.wumpus
        ]

        self.rng.shuffle(livres)
        qtd_pocos = self.rng.randint(minimo, maximo)

        self.pocos = set(livres[:qtd_pocos])

    def _tem_caminho(self):
        """Garante que existe caminho sem perigo do início até o ouro."""
        vistos, pilha = {self.inicio}, [self.inicio]
        while pilha:
            atual = pilha.pop()
            for v in vizinhos(atual, self.n):
                if v not in vistos and v not in self.pocos and v not in self.wumpus:
                    vistos.add(v)
                    pilha.append(v)
        return self.ouro in vistos

    def perceber(self):
        adj = vizinhos(self.agente, self.n)
        percepcoes = {
            "brisa": any(v in self.pocos for v in adj),
            "cheiro": any(v in self.wumpus for v in adj),
            "brilho": self.agente == self.ouro and not self.tem_ouro,
            "grito": self.grito,
            "tremor": self.moveu,   # avisa que os Wumpus mudaram de lugar
        }
        self.grito = False
        self.moveu = False
        return percepcoes

    def executar(self, acao):
        """Ações: ('mover', pos), ('pegar',), ('atirar', pos_vizinha), ('sair',)."""
        if self.fim:
            return
        self._executar(acao)
        self.turnos += 1
        if self.movel and not self.fim and self.turnos % INTERVALO_WUMPUS == 0:
            self.mover_wumpus()

    def mover_wumpus(self):
        """Cada Wumpus vai para uma vizinha livre (nunca poço, início ou agente)."""
        mudou = False
        for w in sorted(self.wumpus):
            proibidas = self.pocos | self.wumpus | {self.inicio, self.agente}
            livres = [v for v in vizinhos(w, self.n) if v not in proibidas]
            if livres:
                self.wumpus.remove(w)
                self.wumpus.add(self.rng.choice(livres))
                mudou = True
        self.moveu = self.moveu or mudou

    def _executar(self, acao):
        tipo = acao[0]
        if tipo == "mover":
            if acao[1] not in vizinhos(self.agente, self.n):
                raise ValueError("Movimento inválido")
            self.agente = acao[1]
            self.passos += 1
            if self.agente in self.pocos or self.agente in self.wumpus:
                self.vivo = False
                self.fim = True
        elif tipo == "pegar" and self.agente == self.ouro:
            self.tem_ouro = True
            self.venceu = True  # regra do grupo: achou o ouro, venceu
        elif tipo == "atirar" and self.flechas > 0:
            if acao[1] not in vizinhos(self.agente, self.n):
                raise ValueError("O alvo da flecha deve ser uma célula adjacente")
            self.flechas -= 1
            if acao[1] in self.wumpus:
                self.wumpus.remove(acao[1])
                self.grito = True
        elif tipo == "sair" and self.agente == self.inicio:
            self.fim = True
