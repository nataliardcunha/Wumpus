"""Busca e estratégias de decisão
Funções:
  caminho            BFS: menor caminho por células permitidas
  caminho_retorno    volta ao início: seguras -> visitadas -> risco aceitável
  escolher_risco     sem opção segura: célula de MENOR risco (<= limite)
"""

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


def caminho_retorno(origem, inicio, seguras, visitadas, riscos, n, limite=LIMITE_RISCO):
    """Volta ao início: 1) só seguras; 2) seguras + visitadas; 3) aceita células
    desconhecidas com risco <= limite. Tudo com BFS."""
    aceitaveis = {c for c, r in riscos.items() if r <= limite}
    return (caminho(origem, {inicio}, seguras, n)
            or caminho(origem, {inicio}, seguras | visitadas, n)
            or caminho(origem, {inicio}, seguras | visitadas | aceitaveis, n))


def escolher_risco(origem, riscos, permitidas, n, limite=LIMITE_RISCO):
    """Escolhe a célula de menor risco (<= limite) e a rota até ela.

    Desempata pela rota mais curta. Retorna (alvo, rota, risco) ou None.
    """
    melhor = None
    for alvo, r in sorted(riscos.items()):
        if r > limite or alvo in permitidas:
            continue
        rota = caminho(origem, {alvo}, permitidas, n)
        if rota is None:
            continue
        if melhor is None or (r, len(rota)) < (melhor[2], len(melhor[1])):
            melhor = (alvo, rota, r)
    return melhor


if __name__ == "__main__":
    n = 4
    seg, vis = {(0, 0), (0, 1), (1, 0)}, {(0, 0)}
    print("explorar:", caminho((0, 0), seg - vis, seg, n))
    print("risco   :", escolher_risco((0, 0), {(1, 1): 0.3, (2, 0): 0.6}, seg, n))
    print("retorno :", caminho_retorno((1, 0), (0, 0), seg, vis, {}, n))
    print("retorno arriscado:", caminho_retorno((1, 1), (0, 0), set(), {(1, 1)}, {(0, 1): 0.2}, n))
