from collections import deque
from ambiente import vizinhos

LIMITE_RISCO = 0.5


def caminho(origem, destinos, permitidas, n):
    """Menor caminho (BFS) até o destino mais próximo, sem a origem, ou None.

    Só passa por células permitidas; o destino final pode estar fora delas
    (é assim que o agente entra numa célula arriscada).
    """
    destinos = set(destinos)
    fila = deque([(origem, [])])
    vistos = {origem}
    while fila:
        atual, rota = fila.popleft()
        if atual in destinos:
            return rota
        for v in vizinhos(atual, n):
            if v not in vistos and (v in permitidas or v in destinos):
                vistos.add(v)
                fila.append((v, rota + [v]))
    return None


# As funções abaixo são chamadas pelo agente.py. Todas devolvem o caminho
# começando na posição atual ([origem, passo1, ...]) ou None, pois o agente
# usa caminho[1] como próximo passo.
def proxima_exploracao(origem, visitadas, seguras, n):
    """Vai até a célula segura ainda não visitada mais próxima."""
    seguras, visitadas = set(seguras), set(visitadas)
    rota = caminho(origem, seguras - visitadas, seguras | visitadas, n)
    return [origem] + rota if rota else None


def caminho_de_volta(origem, inicio, visitadas, seguras, n, riscos=None, limite=LIMITE_RISCO):
    """Volta ao início: 1) só seguras; 2) seguras + visitadas; 3) aceita células
    desconhecidas com risco <= limite (só se 'riscos' for informado)."""
    seguras, visitadas = set(seguras), set(visitadas)
    aceitaveis = {c for c, r in (riscos or {}).items() if r <= limite}
    rota = (caminho(origem, {inicio}, seguras, n)
            or caminho(origem, {inicio}, seguras | visitadas, n)
            or caminho(origem, {inicio}, seguras | visitadas | aceitaveis, n))
    return [origem] + rota if rota else None


def escolher_risco_minimo(origem, visitadas, seguras, riscos, n, limite_risco=LIMITE_RISCO):
    """Escolhe a célula de menor risco (até o limite) e devolve o caminho até ela.
    Desempata pela rota mais curta.
    """
    permitidas = set(seguras) | set(visitadas)
    melhor = None
    for alvo, r in sorted(riscos.items()):
        if r > limite_risco or alvo in permitidas:
            continue
        rota = caminho(origem, {alvo}, permitidas, n)
        if rota is None:
            continue
        if melhor is None or (r, len(rota)) < (melhor[0], len(melhor[1])):
            melhor = (r, rota)
    return None if melhor is None else [origem] + melhor[1]


if __name__ == "__main__":
    n = 4
    seg, vis = {(0, 0), (0, 1), (1, 0)}, {(0, 0)}
    print("explorar:", proxima_exploracao((0, 0), vis, seg, n))
    print("risco   :", escolher_risco_minimo((0, 0), vis, seg, {(1, 1): 0.3, (2, 0): 0.6}, n))
    print("retorno :", caminho_de_volta((1, 0), (0, 0), vis, seg, n))
    print("retorno arriscado:", caminho_de_volta((1, 1), (0, 0), {(1, 1)}, set(), n, {(0, 1): 0.2}))