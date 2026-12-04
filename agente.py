
from conhecimento import BaseConhecimento
import busca


class Agente:
    def __init__(self, n, inicio, flechas=1, limite_risco=0.5):
        # 'inicio' deve ser mundo.inicio (o Mundo sorteia a posição inicial)
        self.n = n
        self.inicio = inicio
        self.posicao = inicio
        self.flechas = flechas
        self.limite_risco = limite_risco

        self.ouro_encontrado = False   # sentiu o brilho
        self.ouro_pego = False         # já mandou a ação "pegar"
        self.retorno = False
        self.ativo = True

        self.caminho = [inicio]
        self.visitados = {inicio}
        self.percepcoes_atuais = {}
        self.historico_decisoes = []

        self.kb = BaseConhecimento(n, inicio)
        self._log_kb_lido = 0
        self.tiro_pendente = None      # alvo do último tiro, aguardando o grito

    # ------------------------------------------------------------------
    # Percepção e conhecimento
    # ------------------------------------------------------------------
    def receber_percepcoes(self, percepcoes):
        """Interpreta os sinais do ambiente e atualiza a base de conhecimento."""
        p = {k: percepcoes.get(k, False)
             for k in ("brisa", "cheiro", "brilho", "grito", "tremor")}
        self.percepcoes_atuais = p

        # 1) resultado do tiro dado no turno anterior
        if self.tiro_pendente is not None:
            alvo, self.tiro_pendente = self.tiro_pendente, None
            self.kb.registrar_tiro(alvo, p["grito"])
            self.historico_decisoes.append(
                "Atirou em " + str(alvo) + (": ouviu o grito, Wumpus morto." if p["grito"]
                                            else ": nenhum grito.")
            )

        # 2) Wumpus se moveram: o que se sabia sobre eles não vale mais
        if p["tremor"]:
            self.kb.esquecer_wumpus()

        # 3) percepções da casa atual
        self.kb.registrar(self.posicao, p)
        self._copiar_conclusoes()

        if p["brisa"]:
            self._registrar("Sentiu brisa: pode haver um poço por perto.")
        if p["cheiro"]:
            self._registrar("Sentiu cheiro: pode haver um Wumpus por perto.")

        if p["brilho"] and not self.ouro_encontrado:
            self.ouro_encontrado = True
            self.retorno = True
            self.historico_decisoes.append(
                "Viu o brilho do ouro em " + str(self.posicao) + "."
            )

    # ------------------------------------------------------------------
    # Decisão
    # ------------------------------------------------------------------
    def decidir_acao(self, percepcoes):
        """Recebe as percepções (mundo.perceber()) e devolve a próxima ação."""
        self.receber_percepcoes(percepcoes)

        if self.ouro_encontrado and not self.ouro_pego:
            self.ouro_pego = True
            self.historico_decisoes.append("Pegando o ouro. Agora vai retornar ao início.")
            return ("pegar",)

        if self.retorno:
            return self._decidir_volta()

        seguras = self.kb.seguras()
        caminho = busca.proxima_exploracao(self.posicao, self.visitados, seguras, self.n)
        if caminho is not None:
            return self._seguir(caminho, "Explorando")

        # sem casa segura: tenta abrir caminho atirando num Wumpus confirmado
        alvo = self.escolher_tiro()
        if alvo is not None:
            self.flechas -= 1
            self.tiro_pendente = alvo
            self.historico_decisoes.append(
                "Sem casas seguras. Atirando no Wumpus confirmado em " + str(alvo) + "."
            )
            return ("atirar", alvo)

        # depois arrisca a casa de menor risco, se aceitável
        caminho = busca.escolher_risco_minimo(
            self.posicao, self.visitados, seguras, self.kb.riscos(), self.n, self.limite_risco
        )
        if caminho is not None:
            return self._seguir(caminho, "Arriscando")

        self.retorno = True
        self.historico_decisoes.append("Nenhum movimento aceitável. Desistindo e voltando ao início.")
        return self._decidir_volta()

    def decidir_movimento(self, percepcoes):
        """Versão simples: devolve só a próxima posição (ou None)."""
        acao = self.decidir_acao(percepcoes)
        return acao[1] if acao[0] == "mover" else None

    def escolher_tiro(self):
        """Casa vizinha com Wumpus confirmado, se ainda houver flecha."""
        if self.flechas <= 0:
            return None
        for viz in busca.vizinhos(self.posicao, self.n):
            if viz in self.kb.wumpus:
                return viz
        return None

    def _decidir_volta(self):
        if self.posicao == self.inicio:
            self.ativo = False
            self.historico_decisoes.append(
                "Chegou ao início com o ouro. Missão concluída." if self.ouro_pego
                else "Voltou ao início sem o ouro. Missão encerrada."
            )
            return ("sair",)

        caminho = busca.caminho_de_volta(
            self.posicao, self.inicio, self.visitados, self.kb.seguras(), self.n
        )
        if caminho is None:
            self.ativo = False
            self.historico_decisoes.append("Não há caminho seguro de volta ao início.")
            return ("parar",)
        return self._seguir(caminho, "Retornando")

    def _seguir(self, caminho, rotulo):
        """Valida o primeiro passo do caminho e devolve a ação de mover."""
        if len(caminho) < 2 or not self.verificar_movimento(caminho[1]):
            self.ativo = False
            self.historico_decisoes.append("Caminho inválido recebido do planejador.")
            return ("parar",)
        proximo = caminho[1]
        self.historico_decisoes.append(rotulo + " para " + str(proximo) + ".")
        return ("mover", proximo)

    # ------------------------------------------------------------------
    # Movimento
    # ------------------------------------------------------------------
    def verificar_movimento(self, destino):
        """Confere se o destino está exatamente uma casa distante."""
        l1, c1 = self.posicao
        l2, c2 = destino
        return abs(l1 - l2) + abs(c1 - c2) == 1

    def mover(self, nova_posicao):
        """Atualiza a posição depois que o ambiente executa o movimento."""
        if nova_posicao is None:
            return False
        if not self.verificar_movimento(nova_posicao):
            self.historico_decisoes.append("Movimento recusado: a posição não é vizinha.")
            return False
        self.posicao = nova_posicao
        self.caminho.append(nova_posicao)
        self.visitados.add(nova_posicao)
        return True

    # ------------------------------------------------------------------
    # Um passo completo com o ambiente (percebe, decide, executa)
    # ------------------------------------------------------------------
    def passo(self, mundo):
        """Roda um turno no Mundo e devolve a ação executada (ou None se já acabou)."""
        if self.terminou() or mundo.fim:
            self.ativo = False
            return None

        acao = self.decidir_acao(mundo.perceber())
        if acao[0] == "parar":
            self.ativo = False
            return acao

        mundo.executar(acao)
        if acao[0] == "mover":
            self.mover(acao[1])
            if not mundo.vivo:
                self.historico_decisoes.append("Morreu em " + str(acao[1]) + ".")
        if mundo.fim:
            self.ativo = False
        return acao

    # ------------------------------------------------------------------
    # Consultas
    # ------------------------------------------------------------------
    def terminou(self):
        return not self.ativo

    def mostrar_caminho(self):
        return self.caminho

    def mostrar_decisoes(self):
        return self.historico_decisoes

    def casas_seguras(self):
        return self.kb.seguras()

    def riscos(self):
        return self.kb.riscos()

    # ------------------------------------------------------------------
    # Internos
    # ------------------------------------------------------------------
    def _registrar(self, mensagem):
        if not self.historico_decisoes or self.historico_decisoes[-1] != mensagem:
            self.historico_decisoes.append(mensagem)

    def _copiar_conclusoes(self):
        """Traz para o histórico as conclusões novas da base de conhecimento."""
        for linha in self.kb.log[self._log_kb_lido:]:
            self.historico_decisoes.append("Inferiu: " + linha)
        self._log_kb_lido = len(self.kb.log)
