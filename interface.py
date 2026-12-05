"""Interface gráfica em Pygame (Membro 5)."""
import os
import random
import pygame

LADO = 650   #650 px de altura
PAINEL = 450

#PALETA DE CORES
COR_FUNDO = (24, 20, 30)               #Roxo quase preto - fundo da janela / painel lateral
COR_CARTAO = (38, 31, 48)              #Roxo escuro - cartões
COR_DESCONHECIDA = (46, 39, 59)        #Roxo acinzentado escuro - célula não visitada
COR_BORDA_CELULA = (69, 59, 87)        #Borda da célula
COR_VISITADA = (76, 175, 120)          #Verde mais claro - célula visitada sem perigo por perto
COR_VISITADA_PERIGO = (205, 85, 100)   #Vermelho mais claro - célula visitada perto de poço/wumpus
COR_AGENTE = (255, 111, 165)           #Rosa - agente (destaque principal)
COR_INICIO = (255, 240, 200)            #Creme - borda e rótulo da célula de início
COR_OURO = (255, 209, 102)             #Amarelo dourado - ouro
COR_BRISA = (76, 201, 240)             #Azul claro - brisa
COR_CHEIRO = (199, 125, 255)           #Lilás - cheiro
COR_PERIGO = (255, 77, 109)            #Vermelho rosado - perigo
COR_TEXTO = (235, 230, 245)            #Texto principal
COR_TEXTO_APAGADO = (120, 110, 140)    #Texto secundário
COR_SEGURA = (44, 62, 80)              #Célula deduzida segura, ainda não visitada
COR_PERIGO_FUNDO = (74, 32, 50)        #Célula com perigo confirmado
COR_POCO = (28, 44, 110)               #Azul escuro - poço
COR_WUMPUS = COR_PERIGO
COR_TREMOR = (255, 159, 67)            #Laranja - aviso de tremor

#IMAGENS
PASTA_IMAGENS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "imagens")
NOMES_SPRITES = ["agente", "agente_ouro", "wumpus", "poco", "ouro", "brisa", "cheiro", "flecha"]
FATOR_SPRITE = 0.64         #Célula com 1 item
FATOR_SPRITE_MULTI = 0.42   #Célula com vários itens
FATOR_SPRITE_TRIO = 0.30    #Linha com 3 itens

class Interface:
    def __init__(self):
        pygame.init()
        self.tela = pygame.display.set_mode((LADO + PAINEL, LADO))
        pygame.display.set_caption("Mundo de Wumpus")
        self.fonte = pygame.font.SysFont("arial", 16)
        self.pequena = pygame.font.SysFont("arial", 14)
        self.grande = pygame.font.SysFont("arial", 22, bold=True)
        self.fonte_inicio = pygame.font.SysFont("arial", 12, bold=True)   #Fonte só do rótulo INÍCIO
        self.cache = {}   #Imagens já redimensionadas
        self._carregar_sprites()   #Precisa vir depois do set_mode
        self.chave_riscos, self.riscos = None, {}   #Cache do cálculo de riscos
        self.chave_turno = None                #Detecta turno novo para disparar os efeitos
        self.fim_tremor = self.fim_grito = 0   #Momento em que cada efeito termina (ms)

    #Imagens
    def _carregar_sprites(self):
        self.originais = {}
        for nome in NOMES_SPRITES:
            caminho = os.path.join(PASTA_IMAGENS, nome + ".png")
            if not os.path.exists(caminho):
                print("[sprites] não encontrado:", caminho)
                continue
            img = pygame.image.load(caminho).convert_alpha()
            caixa = img.get_bounding_rect()   #Recorta bordas transparentes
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
        #Sem a imagem: desenha uma forma simples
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
        #Agente e conteúdo real em cima; brisa e cheiro embaixo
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
                
    #Texto
    def _texto(self, texto, x, y, cor=COR_TEXTO, fonte=None):
        self.tela.blit((fonte or self.fonte).render(texto, True, cor), (x, y))

    def _cortar(self, texto, largura):
        #Evita que linhas longas saiam da janela
        if self.fonte.size(texto)[0] <= largura:
            return texto
        while texto and self.fonte.size(texto + "...")[0] > largura:
            texto = texto[:-1]
        return texto + "..."

    #Efeitos: flecha, grito e tremor
    def _desenhar_flecha(self, origem, destino, t, cor, dx=0, dy=0):
        if "flecha" in self.originais:   #Usa o PNG, girado na direção do tiro
            angulos = {(0, 1): 0, (-1, 0): 90, (0, -1): 180, (1, 0): 270}
            ang = angulos[(destino[0] - origem[0], destino[1] - origem[1])]
            chave = ("flecha_giro", t, ang)
            if chave not in self.cache:
                self.cache[chave] = pygame.transform.rotate(self._sprite("flecha", int(t * 1.3)), ang)
            img = self.cache[chave]
            cx = (origem[1] + destino[1]) * t // 2 + t // 2 + dx   #Ponto médio entre as duas células
            cy = (origem[0] + destino[0]) * t // 2 + t // 2 + dy
            self.tela.blit(img, img.get_rect(center=(cx, cy)))
            return
        #Sem o PNG: traço com ponta do centro da célula de origem até o centro do alvo
        x1, y1 = origem[1] * t + t // 2 + dx, origem[0] * t + t // 2 + dy
        x2, y2 = destino[1] * t + t // 2 + dx, destino[0] * t + t // 2 + dy
        pygame.draw.line(self.tela, cor, (x1, y1), (x2, y2), 6)
        ux = (x2 > x1) - (x2 < x1)   #Direção (-1, 0 ou 1): o alvo é sempre adjacente
        uy = (y2 > y1) - (y2 < y1)
        px, py = -uy, ux             #Perpendicular
        a = t // 7
        base = (x2 - ux * 2 * a, y2 - uy * 2 * a)
        pygame.draw.polygon(self.tela, cor, [(x2, y2), (base[0] + px * a, base[1] + py * a),
                                             (base[0] - px * a, base[1] - py * a)])

    def _aviso(self, texto, cor, y):
        #Faixa de aviso centralizada no topo do tabuleiro
        img = self.grande.render(texto, True, COR_FUNDO)
        caixa = img.get_rect(midtop=(LADO // 2, y)).inflate(24, 10)
        pygame.draw.rect(self.tela, cor, caixa, border_radius=8)
        self.tela.blit(img, img.get_rect(center=caixa.center))

    def _icone_flecha(self, x, y, cheia):
        #Ícone de flecha no painel: dourada se ainda tem, apagada se foi gasta
        #Desenhado em escala 4x e reduzido, para as bordas ficarem suaves
        chave = ("icone_flecha", cheia)
        if chave not in self.cache:
            e, w, h = 4, 60, 22
            img = pygame.Surface((w * e, h * e), pygame.SRCALPHA)
            corpo = COR_OURO if cheia else COR_TEXTO_APAGADO
            penas = COR_TEXTO if cheia else (84, 76, 100)   #Branco lilás combina com o texto do painel
            m = h * e // 2
            pygame.draw.line(img, corpo, (8 * e, m), (48 * e, m), 3 * e)
            for lado in (-1, 1):   #Duas penas na ponta de trás
                pygame.draw.polygon(img, penas, [(3 * e, m + lado * 9 * e), (10 * e, m + lado * 9 * e), (16 * e, m), (9 * e, m)])
            pygame.draw.polygon(img, corpo, [(58 * e, m), (45 * e, m - 8 * e), (49 * e, m), (45 * e, m + 8 * e)])
            self.cache[chave] = pygame.transform.smoothscale(img, (w, h))
        self.tela.blit(self.cache[chave], (x, y - 11))

    #Desenho
    def desenhar(self, mundo, agente, percepcoes, historico, revelar, placar):
        self.tela.fill(COR_FUNDO)
        t = LADO // mundo.n
        kb = agente.kb
        agora = pygame.time.get_ticks()
        turno = (mundo, mundo.turnos)
        if turno != self.chave_turno:   #Turno novo: dispara os efeitos
            self.chave_turno = turno
            if percepcoes.get("tremor"):
                self.fim_tremor = agora + 1200
            if percepcoes.get("grito"):
                self.fim_grito = agora + 1200
        dx = dy = 0
        if agora < self.fim_tremor:     #Balança o tabuleiro
            dx, dy = random.randint(-4, 4), random.randint(-4, 4)
        chave = (mundo, mundo.turnos)
        if chave != self.chave_riscos:
            self.chave_riscos, self.riscos = chave, kb.riscos()
        riscos = {} if mundo.fim else self.riscos
        for l in range(mundo.n):
            for c in range(mundo.n):
                p = (l, c)
                r = pygame.Rect(c * t + dx, l * t + dy, t, t)

                #Percepções da célula (as atuais, se o agente estiver nela)
                if p == mundo.agente:
                    brisa, cheiro = percepcoes.get("brisa"), percepcoes.get("cheiro")
                else:
                    brisa, cheiro = kb.brisa.get(p), kb.cheiro.get(p)
                confirmado = p in kb.pocos or p in kb.wumpus
                if confirmado:
                    cor = COR_PERIGO_FUNDO
                elif p in kb.visitadas:
                    #Vermelho se sentiu brisa/cheiro (perigo adjacente), verde caso contrário
                    cor = COR_VISITADA_PERIGO if (brisa or cheiro) else COR_VISITADA
                elif kb.segura(p):
                    cor = COR_SEGURA
                else:
                    cor = COR_DESCONHECIDA
                pygame.draw.rect(self.tela, cor, r)
                pygame.draw.rect(self.tela, COR_PERIGO if confirmado else COR_BORDA_CELULA, r, 2)

                #INÍCIO: desenhado antes dos itens, para o agente ficar por cima
                if p == mundo.inicio:
                    pygame.draw.rect(self.tela, COR_INICIO, r, 3)
                    rotulo = self.fonte_inicio.render("INÍCIO", True, COR_FUNDO)
                    etiqueta = pygame.Rect(r.x + 3, r.y + 3, rotulo.get_width() + 8, rotulo.get_height() + 2)
                    pygame.draw.rect(self.tela, COR_INICIO, etiqueta, border_radius=4)
                    self.tela.blit(rotulo, rotulo.get_rect(center=etiqueta.center))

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

                if p == mundo.agente and not mundo.vivo:   #X quando o agente morre
                    area = r.inflate(-t // 3, -t // 3)
                    pygame.draw.line(self.tela, COR_PERIGO, area.topleft, area.bottomright, 4)
                    pygame.draw.line(self.tela, COR_PERIGO, area.bottomleft, area.topright, 4)
                if p in riscos and not kb.segura(p):
                    cor_risco = COR_PERIGO if riscos[p] >= 0.5 else COR_TEXTO
                    self._texto(f"{riscos[p]:.0%}", r.x + 5, r.bottom - 19, cor_risco, self.pequena)

        if agente.tiro_pendente is not None:   #Flecha: dourada se acertou, clara se errou
            cor_flecha = COR_OURO if percepcoes.get("grito") else COR_TEXTO
            self._desenhar_flecha(mundo.agente, agente.tiro_pendente, t, cor_flecha, dx, dy)
        y_aviso = 10
        if agora < self.fim_grito:
            self._aviso("GRITO! Acertou o Wumpus", COR_OURO, y_aviso)
            y_aviso += 44
        if agora < self.fim_tremor:
            self._aviso("TREMOR! Os Wumpus se moveram", COR_TREMOR, y_aviso)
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
        for i in range(max(1, mundo.flechas)):   #Ícones de flecha no canto do painel
            self._icone_flecha(LADO + PAINEL - 80 - i * 68, 24, mundo.flechas > i)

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

        #Legenda no rodapé do painel (5 itens, 2 colunas)
        pygame.draw.rect(self.tela, COR_CARTAO, (LADO + 8, LADO - 82, PAINEL - 16, 74), border_radius=8)
        legenda = [(COR_VISITADA, "Visitada (segura)"), (COR_VISITADA_PERIGO, "Visitada (perigo perto)"),
                   (COR_SEGURA, "Segura"), (COR_PERIGO_FUNDO, "Perigo confirmado"), (COR_DESCONHECIDA, "Desconhecida")]
        for i, (cor, nome) in enumerate(legenda):
            lx = x + (i % 2) * 190
            ly = LADO - 76 + (i // 2) * 22
            pygame.draw.rect(self.tela, cor, (lx, ly + 2, 14, 14))
            pygame.draw.rect(self.tela, COR_TEXTO_APAGADO, (lx, ly + 2, 14, 14), 1)
            self._texto(nome, lx + 22, ly + 1, COR_TEXTO, self.pequena)
