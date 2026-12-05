"""
Convenção do grupo: 'caminho' devolve a rota SEM a origem (lista de células).
Posições são as mesmas usadas em ambiente.py; 'vizinhos(pos, n)' vem de lá.
"""
import heapq
from collections import deque

try:
    from ambiente import vizinhos
except ImportError:  # só para testar este arquivo sozinho
    def vizinhos(pos, n):
        l, c = pos
        cand = [(l - 1, c), (l + 1, c), (l, c - 1), (l, c + 1)]
        return [(a, b) for a, b in cand if 0 <= a < n and 0 <= b < n]


# ---------------------------------------------------------------- BFS
def caminho(origem, destinos, permitidas, n):
    """Menor caminho até o destino mais próximo (sem a origem), ou None.

    Só passa por células permitidas; o destino final pode estar fora delas.
    """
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


# ------------------------------------------------- caminho com risco
def caminho_menor_risco(origem, destinos, risco, n, seguras=(), peso=10.0):
    """Dijkstra: custo de entrar numa célula = 1 + peso * risco.

    Células em 'seguras' custam 1. Sem informação em 'risco', assume 0.5.
    Devolve a rota sem a origem, ou None.
    """
    def custo(c):
        return 1.0 if c in seguras else 1.0 + peso * risco.get(c, 0.5)

    fila = [(0.0, origem, [])]
    melhor = {origem: 0.0}
    while fila:
        total, atual, rota = heapq.heappop(fila)
        if atual in destinos:
            return rota
        if total > melhor.get(atual, float("inf")):
            continue
        for v in vizinhos(atual, n):
            novo = total + custo(v)
            if novo < melhor.get(v, float("inf")):
                melhor[v] = novo
                heapq.heappush(fila, (novo, v, rota + [v]))
    return None


def risco_do_caminho(rota, risco, seguras=()):
    """Chance aproximada de morrer ao percorrer a rota."""
    vive = 1.0
    for c in rota:
        if c not in seguras:
            vive *= 1.0 - risco.get(c, 0.5)
    return 1.0 - vive


# ------------------------------------------------------- exploração
def fronteira_segura(visitadas, seguras, n):
    """Células seguras ainda não visitadas, vizinhas de alguma visitada."""
    return {v for p in visitadas for v in vizinhos(p, n)
            if v in seguras and v not in visitadas}


def proxima_exploracao(origem, visitadas, seguras, n):
    """Rota até a célula segura não visitada mais próxima, ou None."""
    alvos = fronteira_segura(visitadas, seguras, n)
    if not alvos:
        return None
    return caminho(origem, alvos, set(seguras) | set(visitadas) | {origem}, n)


def escolher_risco_minimo(origem, visitadas, seguras, risco, n, limite=0.5):
    """Sem células seguras: arrisca a desconhecida de menor risco (<= limite)."""
    melhor, melhor_chave = None, None
    candidatas = {v for p in visitadas for v in vizinhos(p, n)
                  if v not in visitadas and v not in seguras}
    for alvo in candidatas:
        r = risco.get(alvo, 0.5)
        if r > limite:
            continue
        rota = caminho_menor_risco(origem, {alvo}, risco, n, seguras)
        if rota is None:
            continue
        chave = (r, len(rota))
        if melhor_chave is None or chave < melhor_chave:
            melhor, melhor_chave = rota, chave
    return melhor


def decidir_exploracao(origem, visitadas, seguras, risco, n, limite=0.5):
    """1) célula segura mais próxima; 2) menor risco; 3) None (desistir)."""
    rota = proxima_exploracao(origem, visitadas, seguras, n)
    if rota is not None:
        return rota
    return escolher_risco_minimo(origem, visitadas, seguras, risco, n, limite)


if __name__ == "__main__":
    N = 4
    vis = {(0, 0), (1, 0), (1, 1)}
    seg = vis | {(0, 1), (2, 1), (2, 0)}
    rk = {(0, 2): 0.3, (1, 2): 0.6, (3, 0): 0.2, (2, 2): 0.4}
    print("caminho:", caminho((0, 0), {(2, 1)}, seg, N))
    print("explorar:", decidir_exploracao((1, 1), vis, seg, rk, N))
    print("sem seguras:", decidir_exploracao((1, 1), vis, vis, rk, N))
    r = caminho_menor_risco((0, 0), {(3, 1)}, rk, N, seg)
    print("menor risco:", r, round(risco_do_caminho(r, rk, seg), 2))
