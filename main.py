"""Integração e laço principal. Uso: python main.py [--tamanho 6] [--seed 10]"""
import argparse
import pygame

from agente import Agente
from ambiente import Mundo
from interface import Interface

TAMANHO_MIN = 4
TAMANHO_MAX = 10

def tamanho_valido(valor):
    n = int(valor)
    if not TAMANHO_MIN <= n <= TAMANHO_MAX:
        raise argparse.ArgumentTypeError(f"o tamanho deve ser de {TAMANHO_MIN} a {TAMANHO_MAX}")
    return n

def novo_jogo(n, seed, movel=False):
    mundo = Mundo(n, seed=seed, movel=movel)
    return mundo, Agente(n, mundo.inicio)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tamanho", type=tamanho_valido, default=6)
    ap.add_argument("--seed", type=int)
    ap.add_argument("--movel", action="store_true", help="Wumpus se movimenta")
    args = ap.parse_args()
    n, movel = args.tamanho, args.movel

    tela = Interface()
    relogio = pygame.time.Clock()
    mundo, agente = novo_jogo(n, args.seed, movel)
    percepcoes = mundo.perceber()
    historico = agente.historico_decisoes   # o próprio agente alimenta o histórico
    placar = {"partidas": 0, "vitorias": 0, "mortes": 0}
    pausado, revelar, intervalo, ultimo = True, False, 600, 0
    contabilizada = False   # evita contar a mesma partida duas vezes

    while True:
        passo = False
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit()
                return
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_SPACE:
                    pausado = not pausado
                elif e.key == pygame.K_n:
                    passo = True
                elif e.key == pygame.K_m:
                    revelar = not revelar
                elif e.key in (pygame.K_r, pygame.K_w, pygame.K_UP, pygame.K_DOWN):
                    # R: novo mapa | W: Wumpus móvel | setas: tamanho (reiniciam o mapa)
                    if e.key == pygame.K_w:
                        movel = not movel
                    elif e.key == pygame.K_UP:
                        n = min(TAMANHO_MAX, n + 1)
                    elif e.key == pygame.K_DOWN:
                        n = max(TAMANHO_MIN, n - 1)
                    mundo, agente = novo_jogo(n, None, movel)
                    percepcoes = mundo.perceber()
                    historico = agente.historico_decisoes
                    revelar, contabilizada = False, False
                elif e.key in (pygame.K_PLUS, pygame.K_EQUALS, pygame.K_KP_PLUS):
                    intervalo = max(100, intervalo - 100)
                elif e.key in (pygame.K_MINUS, pygame.K_KP_MINUS):
                    intervalo += 100

        agora = pygame.time.get_ticks()
        acabou = mundo.fim or agente.terminou()
        if not acabou and (passo or (not pausado and agora - ultimo >= intervalo)):
            ultimo = agora
            acao = agente.decidir_acao(percepcoes)
            if acao[0] != "parar":          # "parar" = agente desistiu, o mundo não executa
                mundo.executar(acao)
            if acao[0] == "mover":
                agente.mover(acao[1])       # mantém a posição do agente em sincronia
                if not mundo.vivo:
                    historico.append("Morreu em " + str(acao[1]) + ".")
            percepcoes = mundo.perceber()

        if (mundo.fim or agente.terminou()) and not contabilizada:
            contabilizada = True
            placar["partidas"] += 1
            placar["vitorias"] += mundo.venceu and mundo.vivo
            placar["mortes"] += not mundo.vivo

        # o mapa começa escondido e é revelado quando a partida termina
        tela.desenhar(mundo, agente, percepcoes, historico, revelar or mundo.fim, placar)
        relogio.tick(30)

if __name__ == "__main__":
    main()