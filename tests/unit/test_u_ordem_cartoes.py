"""1.187.0: Gráficos › Ordem dos cartões (o dono: «falei para você fazer a ordem dos cards igual do resolvia que fica direto na
aba lá embaixo num botão ordem dos cards»; «No resolvia também opção de inativar um card»): a ordem e os escondidos ficam nos
ajustes do servidor (graficos_ordem, graficos_ocultos), os mesmos no celular e no computador; a conta é a do graficos.py (o
app.js espelha, conferido no e2e_ordem_cartoes). 1.223.0: também no Relatório, da tela e do PDF."""
import unittest

from _boot import UnitBase, server as S

import graficos as G

IDS = list(G.GRAF_CARTOES)


class OrdemDosCartoes(UnitBase):
    def test_o_padrao_e_a_ordem_de_hoje_com_todos_a_vista(self):
        self.assertEqual(IDS, ["kpis", "acaba", "garantias", "valiosos", "deprec", "time", "valor", "cotas", "uso_ia"],
                         "a ordem de hoje da tela (1.197.0: com Cotas das integrações; 1.207.0: com o Uso da IA)")
        self.assertNotIn("graficos_ordem", S.STORE.settings, "uma casa nova não grava nada")
        for aj in ({}, None, {"graficos_ordem": [], "graficos_ocultos": []}, S.STORE.settings):
            self.assertEqual(G.graficos_a_mostrar(aj), IDS, aj)
        self.assertEqual(G.ordem_graficos([]), IDS)

    def test_a_ordem_e_os_escondidos_salvos(self):
        out = S.aplicar_ajustes({"graficos_ordem": ["valor", "kpis"], "graficos_ocultos": ["valiosos"]})
        self.assertEqual((out["graficos_ordem"], out["graficos_ocultos"]), (["valor", "kpis"], ["valiosos"]))
        S.STORE = S.Store()
        S.STORE.load()  # de novo do disco, como ao abrir o app noutro aparelho
        st = S.STORE.settings
        self.assertEqual((st["graficos_ordem"], st["graficos_ocultos"]), (["valor", "kpis"], ["valiosos"]))
        self.assertEqual(G.graficos_a_mostrar(st), ["valor", "kpis", "acaba", "garantias", "deprec", "time", "cotas", "uso_ia"],
                         "os guardados primeiro, os outros na ordem de sempre, sem o escondido")

    def test_esconder_nao_muda_a_ordem(self):
        S.aplicar_ajustes({"graficos_ocultos": ["acaba", "time"]})
        self.assertEqual(G.graficos_a_mostrar(S.STORE.settings), ["kpis", "garantias", "valiosos", "deprec", "valor", "cotas", "uso_ia"])
        self.assertEqual(G.ordem_graficos(S.STORE.settings.get("graficos_ordem")), IDS)

    def test_ids_desconhecidos_e_repetidos_saem(self):
        out = S.aplicar_ajustes({"graficos_ordem": ["valor", "nao-existe", "valor", 3, None, "kpis"], "graficos_ocultos": ["x", "time", "time"]})
        self.assertEqual((out["graficos_ordem"], out["graficos_ocultos"]), (["valor", "kpis"], ["time"]))
        # o que ficou gravado de uma versão com outro cartão (1.190.0: o gostos, o Amados × odiados que saiu): a leitura também tira
        S.STORE.settings.update(graficos_ordem=["gostos", "deprec"], graficos_ocultos=["gostos", "acaba"])
        self.assertEqual(G.cartoes_graficos(S.STORE.settings["graficos_ordem"]), ["deprec"])
        self.assertEqual(G.graficos_a_mostrar(S.STORE.settings), ["deprec", "kpis", "garantias", "valiosos", "time", "valor", "cotas", "uso_ia"])
        for ruim in (None, "kpis", {"kpis": 1}, 5, ["kpis"] * 51):
            self.assertApiError(400, S.aplicar_ajustes, {"graficos_ordem": ruim})
            self.assertApiError(400, S.aplicar_ajustes, {"graficos_ocultos": ruim})

    def test_a_ordem_de_sempre_fica_vazia(self):
        for ordem in (IDS, IDS[:3], ["kpis"], []):
            self.assertEqual(S.aplicar_ajustes({"graficos_ordem": ordem})["graficos_ordem"], [], ordem)

    def test_um_cartao_novo_vai_para_o_fim_ligado(self):
        todos = IDS + ["novo"]
        aj = {"graficos_ordem": ["valor", "kpis"], "graficos_ocultos": ["acaba"]}
        self.assertEqual(G.ordem_graficos(aj["graficos_ordem"], todos), ["valor", "kpis", "acaba", "garantias", "valiosos", "deprec", "time", "cotas", "uso_ia", "novo"])
        self.assertEqual(G.graficos_a_mostrar(aj, todos)[-1], "novo", "no fim e à vista")
        self.assertNotIn("acaba", G.graficos_a_mostrar(aj, todos))
        self.assertEqual(G.graficos_a_mostrar({}, todos), todos, "na ordem de sempre, o novo fica no lugar dele")



class OrdemDoAgora(UnitBase):
    """1.193.0 (o dono: «no agora do inventaria e gerencia, colocar ordem dos cards, igual tem no cronologia, resolvia»): os
    cartões de baixo do Agora, em agora_ordem e agora_ocultos, com as mesmas contas; os dos Gráficos não mudam."""

    def test_os_cartoes_do_agora(self):
        self.assertEqual(list(G.AGORA_CARTOES), ["cons", "pilhas", "notas", "novas", "garantias", "comodos", "bens", "recentes"],
                         "1.215.0: primeiro o que pede ação (o dono: «os consumiveis acabando devem ficarantes do card de comodo»); "
                         "1.224.0: as garantias que vencem, que só informam, logo depois; 1.227.0: as pilhas fracas, com os consumíveis")
        self.assertEqual(G.graficos_a_mostrar({}, G.AGORA_CARTOES), list(G.AGORA_CARTOES))

    def test_a_ordem_e_os_escondidos_do_agora(self):
        out = S.aplicar_ajustes({"agora_ordem": ["recentes", "x", "recentes", "comodos"], "agora_ocultos": ["bens", "kpis"]})
        self.assertEqual((out["agora_ordem"], out["agora_ocultos"]), (["recentes", "comodos"], ["bens"]), "só os do Agora, sem repetir")
        self.assertNotIn("graficos_ordem", S.STORE.settings, "a ordem dos Gráficos não muda")
        self.assertEqual(S.aplicar_ajustes({"agora_ordem": list(G.AGORA_CARTOES)})["agora_ordem"], [], "a ordem de sempre fica vazia")
        self.assertEqual(S.aplicar_ajustes({"graficos_ordem": ["valor", "kpis"]})["agora_ocultos"], ["bens"], "e a dos Gráficos não mexe na do Agora")
        for ruim in (None, "comodos", 5, ["comodos"] * 51):
            self.assertApiError(400, S.aplicar_ajustes, {"agora_ordem": ruim})
            self.assertApiError(400, S.aplicar_ajustes, {"agora_ocultos": ruim})


class OrdemDoRelatorio(UnitBase):
    """1.223.0 (o dono: «RELATORIOS DEIXAR TER ORDEM DOS CARTÕES EM TODOS OS APPS»): relatorio_ordem e relatorio_ocultos, com as
    mesmas contas; os números, cada gráfico, onde está o valor e cada lista."""

    def test_os_cartoes_do_relatorio(self):
        self.assertEqual(list(G.REL_CARTOES), ["kpis", "acaba", "garantias", "valiosos", "deprec", "valor", "comodos", "bens", "cons"])
        self.assertEqual(G.graficos_a_mostrar({}, G.REL_CARTOES, "relatorio"), list(G.REL_CARTOES))
        self.assertEqual(G.ORDENS, {"graficos": G.GRAF_CARTOES, "agora": G.AGORA_CARTOES, "relatorio": G.REL_CARTOES})

    def test_a_ordem_e_os_escondidos_do_relatorio(self):
        out = S.aplicar_ajustes({"relatorio_ordem": ["comodos", "x", "comodos", "kpis"], "relatorio_ocultos": ["bens", "time"]})
        self.assertEqual((out["relatorio_ordem"], out["relatorio_ocultos"]), (["comodos", "kpis"], ["bens"]), "só os do Relatório, sem repetir")
        self.assertEqual(G.graficos_a_mostrar(S.STORE.settings, G.REL_CARTOES, "relatorio"),
                         ["comodos", "kpis", "acaba", "garantias", "valiosos", "deprec", "valor", "cons"])
        self.assertFalse({"graficos_ordem", "graficos_ocultos", "agora_ordem", "agora_ocultos"} & set(S.STORE.settings), "as outras telas não mudam")
        S.aplicar_ajustes({"graficos_ordem": ["valor"], "graficos_ocultos": ["kpis"]})
        self.assertEqual(G.graficos_a_mostrar(S.STORE.settings, G.REL_CARTOES, "relatorio")[:2], ["comodos", "kpis"], "nem os Gráficos mexem no Relatório")
        self.assertEqual(S.aplicar_ajustes({"relatorio_ordem": list(G.REL_CARTOES)})["relatorio_ordem"], [], "a ordem de sempre fica vazia")
        for ruim in (None, "comodos", 5, ["comodos"] * 51):
            self.assertApiError(400, S.aplicar_ajustes, {"relatorio_ordem": ruim})
            self.assertApiError(400, S.aplicar_ajustes, {"relatorio_ocultos": ruim})


class OrdemGuardadaAntes(unittest.TestCase):
    """1.215.0: quem já tinha arrastado os cartões do Agora continua com a ordem dele, com os Consumíveis antes dos Cômodos e os
    dois novos logo depois deles; a partir daí, vale o que a pessoa arrastar."""

    def test_a_de_sempre_continua_vazia(self):
        for salva in ([], None, "x", ["comodos", "bens", "cons", "recentes"]):
            self.assertEqual(G.ordem_agora(salva), [], salva)

    def test_os_consumiveis_vao_para_antes_dos_comodos(self):
        self.assertEqual(G.ordem_agora(["recentes", "comodos", "bens", "cons"]), ["recentes", "cons", "pilhas", "notas", "novas", "garantias", "comodos", "bens"])
        self.assertEqual(G.ordem_agora(["bens", "cons", "recentes", "comodos"]), ["bens", "cons", "pilhas", "notas", "novas", "garantias", "recentes", "comodos"], "já estavam antes: ficam onde ele pôs")
        self.assertEqual(G.ordem_agora(["recentes"]), ["recentes", "cons", "pilhas", "notas", "novas", "garantias", "comodos", "bens"], "um que faltava entra na ordem de antes")

    def test_a_arrastada_depois_vale_como_esta(self):
        nova = ["comodos", "novas", "notas", "cons", "pilhas", "bens", "recentes"]
        self.assertEqual(G.ordem_agora(nova), nova)

    def test_as_pilhas_entram_depois_dos_consumiveis(self):
        """1.227.0: quem arrastou os cartões antes de existir o das Pilhas fracas continua com a ordem dele."""
        self.assertEqual(G.ordem_agora(["comodos", "novas", "notas", "cons", "bens", "recentes"]), ["comodos", "novas", "notas", "cons", "pilhas", "bens", "recentes"])
        self.assertEqual(G.ordem_agora(["novas", "comodos"]), ["pilhas", "novas", "comodos"], "sem os consumíveis na ordem: no começo")


if __name__ == "__main__":
    unittest.main()
