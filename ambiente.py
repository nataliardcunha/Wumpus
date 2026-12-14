"""Mundo de Wumpus: geração do mapa, percepções e regras (Membro 1)."""
import random

INTERVALO_WUMPUS = 8
MAX_TENTATIVAS = 200
DIRECOES = [(-1, 0), (1, 0), (0, -1), (0, 1)]


def vizinhos(pos, n):
    """Células adjacentes (cima, baixo, esquerda, direita)."""
    l, c = pos
    return [(l + dl, c + dc) for dl, dc in DIRECOES
            if 0 <= l + dl < n and 0 <= c + dc < n]


class Mundo:
    def __init__(self, n=6, qtd_wumpus=None, seed=None, movel=False):
        if not isinstance(n, int) or n < 4:
            raise ValueError("O tamanho deve ser um inteiro de pelo menos 4")

        self.n = n
        self.rng = random.Random(seed)
        self.qtd_wumpus = max(1, n * n // 25) if qtd_wumpus is None else qtd_wumpus

        # Reserva pelo menos tres celulas seguras e duas para os pocos.
        if (not isinstance(self.qtd_wumpus, int) or isinstance(self.qtd_wumpus, bool)
                or not 1 <= self.qtd_wumpus <= n * n - 5):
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
        self.movel = movel
        self.turnos = 0
        self.moveu = False

    def _gerar(self):
        """Gera um ambiente com inicio seguro, sem brisa e sem cheiro."""

        celulas = [(l, c) for l in range(self.n) for c in range(self.n)]
        total = len(celulas)

        # Posicoes iniciais que comportam os perigos.
        inicios_validos = [
            pos for pos in celulas
            if total - 1 - len(vizinhos(pos, self.n)) >= self.qtd_wumpus + 2
        ]

        for tentativa in range(MAX_TENTATIVAS + 1):
            self.inicio = self.rng.choice(inicios_validos)

            # Protege a posicao inicial e suas vizinhas.
            zona_segura = {self.inicio} | set(vizinhos(self.inicio, self.n))

            # Posicoes disponiveis para os perigos.
            candidatos = [x for x in celulas if x not in zona_segura]
            self.rng.shuffle(candidatos)

            # Distribuicao dos Wumpus.
            self.wumpus = set(candidatos[:self.qtd_wumpus])

            # Distribuicao dos pocos.
            livres = candidatos[self.qtd_wumpus:]
            capacidade = len(livres)

            minimo = min(max(2, total // 10), capacidade)
            maximo = min(max(3, total * 16 // 100), capacidade)

            qtd_pocos = self.rng.randint(minimo, maximo)
            self.pocos = set(livres[:qtd_pocos])

            # Estrategia alternativa apos 200 tentativas.
            if tentativa == MAX_TENTATIVAS:
                self.ouro = self.rng.choice(vizinhos(self.inicio, self.n))
            else:
                livres_ouro = [
                    x for x in celulas
                    if x != self.inicio
                    and x not in self.pocos
                    and x not in self.wumpus
                ]

                self.ouro = self.rng.choice(livres_ouro)

            # Valida a existencia de um caminho seguro.
            if self._tem_caminho():
                return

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
            "tremor": self.moveu,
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