"""Interface gráfica em Pygame (Membro 5)."""
import os
import pygame

LADO = 650   # 650 px de altura
PAINEL = 450

# PALETA DE CORES
COR_FUNDO = (24, 20, 30)               # roxo quase preto - fundo da janela / painel lateral
COR_CARTAO = (38, 31, 48)              # roxo escuro - cartões
COR_DESCONHECIDA = (46, 39, 59)        # roxo acinzentado escuro - célula não visitada
COR_BORDA_CELULA = (69, 59, 87)        # borda da célula
COR_VISITADA = (46, 125, 82)           # verde - célula visitada sem perigo por perto
COR_VISITADA_PERIGO = (150, 40, 55)    # vermelho - célula visitada perto de poço/wumpus
COR_AGENTE = (255, 111, 165)           # rosa - agente (destaque principal)
COR_OURO = (255, 209, 102)             # amarelo dourado - ouro
COR_BRISA = (76, 201, 240)             # azul claro - brisa
COR_CHEIRO = (199, 125, 255)           # lilás - cheiro
COR_PERIGO = (255, 77, 109)            # vermelho rosado - perigo
COR_TEXTO = (235, 230, 245)            # texto principal
COR_TEXTO_APAGADO = (120, 110, 140)    # texto secundário
COR_SEGURA = (44, 62, 80)              # célula deduzida segura, ainda não visitada
COR_PERIGO_FUNDO = (74, 32, 50)        # célula com perigo confirmado
COR_POCO = (28, 44, 110)               # azul escuro - poço
COR_WUMPUS = COR_PERIGO

# IMAGENS
PASTA_IMAGENS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "imagens")
NOMES_SPRITES = ["agente", "agente_ouro", "wumpus", "poco", "ouro", "brisa", "cheiro"]
FATOR_SPRITE = 0.64         # célula com 1 item
FATOR_SPRITE_MULTI = 0.42   # célula com vários itens
FATOR_SPRITE_TRIO = 0.30    # linha com 3 itens

class Interface:
    def __init__(self):
        pygame.init()
        self.tela = pygame.display.set_mode((LADO + PAINEL, LADO))
        pygame.display.set_caption("Mundo de Wumpus")
        self.fonte = pygame.font.SysFont("arial", 16)
        self.pequena = pygame.font.SysFont("arial", 14)
        self.grande = pygame.font.SysFont("arial", 22, bold=True)
        self.cache = {}   # imagens já redimensionadas
        self._carregar_sprites()   # precisa vir depois do set_mode
        self.chave_riscos, self.riscos = None, {}   # cache do cálculo de riscos

    # Imagens
    def _carregar_sprites(self):
        self.originais = {}
        for nome in NOMES_SPRITES:
            caminho = os.path.join(PASTA_IMAGENS, nome + ".png")
            if not os.path.exists(caminho):
                print("[sprites] não encontrado:", caminho)
                continue
            img = pygame.image.load(caminho).convert_alpha()
            caixa = img.get_bounding_rect()   # recorta bordas transparentes
            if caixa.width > 0 and caixa.height > 0:
                img = img.subsurface(caixa).copy()
            self.originais[nome] = img

    def _sprite(self, nome, lado):
        chave = (nome, lado)
        if chave not in self.cache:
            img = self.originais[nome]
            largura, altura = img.get_size()
            fator = lado / max(largura, altura)
            tamanho = (max(1, int(largura * fator)), max(1, int(altura * fator)))
            self.cache[chave] = pygame.transform.smoothscale(img, tamanho)
        return self.cache[chave]

    def _desenhar_item(self, item, centro, lado):
        if item in self.originais:
            img = self._sprite(item, lado)
            self.tela.blit(img, img.get_rect(center=centro))
            return
        # Sem a imagem: desenha uma forma simples
        cx, cy = centro
        r = lado // 2
        if item in ("agente", "agente_ouro"):
            pygame.draw.circle(self.tela, COR_AGENTE, centro, r)
            if item == "agente_ouro":
                pygame.draw.circle(self.tela, COR_OURO, centro, r // 2)
        elif item == "poco":
            pygame.draw.circle(self.tela, COR_POCO, centro, r)
            pygame.draw.circle(self.tela, COR_BRISA, centro, r, 3)
        elif item == "wumpus":
            pygame.draw.polygon(self.tela, COR_WUMPUS, [(cx, cy - r), (cx - r, cy + r), (cx + r, cy + r)])
        elif item == "ouro":
            pygame.draw.polygon(self.tela, COR_OURO, [(cx, cy - r), (cx + r, cy), (cx, cy + r), (cx - r, cy)])
        else:
            letra, cor = ("B", COR_BRISA) if item == "brisa" else ("C", COR_CHEIRO)
            img = self.grande.render(letra, True, cor)
            self.tela.blit(img, img.get_rect(center=centro))

    def _desenhar_itens_celula(self, itens, r):
        # Agente e conteúdo real em cima; brisa e cheiro embaixo
        percepcoes = ("brisa", "cheiro")
        topo = [i for i in itens if i not in percepcoes]
        baixo = [i for i in itens if i in percepcoes]
        if topo and baixo:
            linhas = [(topo, 0.28), (baixo, 0.72)]
        else:
            linhas = [(topo or baixo, 0.5)]
        posicoes = {1: [0.5], 2: [0.28, 0.72], 3: [0.18, 0.5, 0.82]}
        for linha, py in linhas:
            if not linha:
                continue
            if len(itens) == 1:
                fator = FATOR_SPRITE
            elif len(linha) >= 3:
                fator = FATOR_SPRITE_TRIO
            else:
                fator = FATOR_SPRITE_MULTI
            for item, px in zip(linha, posicoes[min(len(linha), 3)]):
                centro = (r.x + int(r.w * px), r.y + int(r.h * py))
                self._desenhar_item(item, centro, int(r.w * fator))

    # Texto
    def _texto(self, texto, x, y, cor=COR_TEXTO, fonte=None):
        self.tela.blit((fonte or self.fonte).render(texto, True, cor), (x, y))

    def _cortar(self, texto, largura):
        # Evita que linhas longas saiam da janela
        if self.fonte.size(texto)[0] <= largura:
            return texto
        while texto and self.fonte.size(texto + "...")[0] > largura:
            texto = texto[:-1]
        return texto + "..."

    # Desenho
    def desenhar(self, mundo, agente, percepcoes, historico, revelar, placar):
        self.tela.fill(COR_FUNDO)
        t = LADO // mundo.n
        kb = agente.kb
        chave = (mundo, mundo.turnos)
        if chave != self.chave_riscos:
            self.chave_riscos, self.riscos = chave, kb.riscos()
        riscos = {} if mundo.fim else self.riscos
        for l in range(mundo.n):
            for c in range(mundo.n):
                p = (l, c)
                r = pygame.Rect(c * t, l * t, t, t)

                # Percepções da célula (as atuais, se o agente estiver nela)
                if p == mundo.agente:
                    brisa, cheiro = percepcoes.get("brisa"), percepcoes.get("cheiro")
                else:
                    brisa, cheiro = kb.brisa.get(p), kb.cheiro.get(p)

                confirmado = p in kb.pocos or p in kb.wumpus
                if confirmado:
                    cor = COR_PERIGO_FUNDO
                elif p in kb.visitadas:
                    # vermelho se sentiu brisa/cheiro (perigo adjacente), verde caso contrário
                    cor = COR_VISITADA_PERIGO if (brisa or cheiro) else COR_VISITADA
                elif kb.segura(p):
                    cor = COR_SEGURA
                else:
                    cor = COR_DESCONHECIDA
                pygame.draw.rect(self.tela, cor, r)
                pygame.draw.rect(self.tela, COR_PERIGO if confirmado else COR_BORDA_CELULA, r, 2)

                itens = []
                if p == mundo.agente:
                    itens.append("agente_ouro" if mundo.tem_ouro else "agente")
                if revelar:
                    if p in mundo.pocos:
                        itens.append("poco")
                    if p in mundo.wumpus:
                        itens.append("wumpus")
                    if p == mundo.ouro and not mundo.tem_ouro:
                        itens.append("ouro")
                if brisa:
                    itens.append("brisa")
                if cheiro:
                    itens.append("cheiro")
                self._desenhar_itens_celula(itens, r)

                if p == mundo.agente and not mundo.vivo:   # X quando o agente morre
                    area = r.inflate(-t // 3, -t // 3)
                    pygame.draw.line(self.tela, COR_PERIGO, area.topleft, area.bottomright, 4)
                    pygame.draw.line(self.tela, COR_PERIGO, area.bottomleft, area.topright, 4)
                if p == mundo.inicio:
                    pygame.draw.rect(self.tela, COR_AGENTE, r, 3)
                    self._texto("INÍCIO", r.x + 5, r.y + 3, COR_AGENTE, self.pequena)
                if p in riscos and not kb.segura(p):
                    cor_risco = COR_PERIGO if riscos[p] >= 0.5 else COR_TEXTO
                    self._texto(f"{riscos[p]:.0%}", r.x + 5, r.bottom - 19, cor_risco, self.pequena)

        self._desenhar_painel(mundo, kb, percepcoes, historico, placar)
        pygame.display.flip()

    def _desenhar_painel(self, mundo, kb, percepcoes, historico, placar):
        x, y = LADO + 14, 12
        if not mundo.vivo:
            estado = "Morreu!" + (" (Já tinha o ouro)" if mundo.venceu else "")
            cor_estado = COR_PERIGO
        elif mundo.venceu:
            estado = "VENCEU! Voltou com o ouro" if mundo.fim else "Achou o ouro! Voltando..."
            cor_estado = COR_OURO
        else:
            estado = "Terminou sem o ouro" if mundo.fim else "Explorando"
            cor_estado = COR_AGENTE
        self._texto(estado, x, y, cor_estado, self.grande)

        ativas = [k for k, v in percepcoes.items() if v] or ["nenhuma"]
        linhas = [
            f"Percepções: {', '.join(ativas)}",
            f"Passos: {mundo.passos}   Flechas: {mundo.flechas}",
            f"Visitadas: {len(kb.visitadas)}   Seguras: {len(kb.seguras())}",
            f"Partidas: {placar['partidas']}   Vitórias: {placar['vitorias']}   Mortes: {placar.get('mortes', 0)}",
            f"Mapa {mundo.n}x{mundo.n}   Wumpus móvel: {'sim' if mundo.movel else 'não'}",
            "", "Últimas decisões:", *historico[-5:],
            "", "Conclusões da inferência:", *kb.log[-3:],
            "", "ESPAÇO Pausa | N Passo | R Novo mapa", "M Revela mapa | +/- Velocidade",
            "W Wumpus móvel | Setas cima/baixo: Tamanho",
        ]
        titulos = ("Últimas decisões:", "Conclusões da inferência:")
        for i, linha in enumerate(linhas):
            linha = str(linha)
            cor = COR_AGENTE if linha in titulos else COR_TEXTO
            self._texto(self._cortar(linha, PAINEL - 24), x, y + 36 + i * 20, cor)

        # Legenda no rodapé do painel (5 itens, 2 colunas)
        pygame.draw.rect(self.tela, COR_CARTAO, (LADO + 8, LADO - 82, PAINEL - 16, 74), border_radius=8)
        legenda = [(COR_VISITADA, "Visitada (segura)"), (COR_VISITADA_PERIGO, "Visitada (perigo perto)"),
                   (COR_SEGURA, "Segura"), (COR_PERIGO_FUNDO, "Perigo confirmado"),
                   (COR_DESCONHECIDA, "Desconhecida")]
        for i, (cor, nome) in enumerate(legenda):
            lx = x + (i % 2) * 190
            ly = LADO - 76 + (i // 2) * 22
            pygame.draw.rect(self.tela, cor, (lx, ly + 2, 14, 14))
            pygame.draw.rect(self.tela, COR_TEXTO_APAGADO, (lx, ly + 2, 14, 14), 1)
            self._texto(nome, lx + 22, ly + 1, COR_TEXTO, self.pequena)