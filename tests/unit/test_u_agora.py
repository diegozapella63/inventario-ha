"""1.215.0: o que pede ação no Agora, no servidor (o dono: «os consumiveis acabando devem ficarantes do card de comodo, pq dai no
lado do agora pode mostrar em vermelho o numero que importa»; «vamos entender aquele numero que aparece no agora em vermelho por:
tudo que eu preciso tomar alguma ação.»): os consumíveis que acabam logo, quem deles já está na lista de compras do EconomIA (a
pergunta fica lembrada), as notas fiscais por lançar, as novidades que ninguém leu e tudo isso na ferramenta agora do CorrerIA.
A ordem dos cartões está no test_u_ordem_cartoes; a tela, no e2e_agora. Dados inventados."""
import json
import os
import threading
import time
import unittest
from datetime import date
from unittest import mock

from _boot import UnitBase, server as S

import ferramentas as F

HOJE = "2026-11-05"
TV, NOTEBOOK, AR, CAIXA, SOFA = "sal-007", "esc-001", "qua-005", "sal-010", "sal-001"


class Base(UnitBase):
    def setUp(self):
        super().setUp()
        self.store.settings["consumiveis"] = True
        p = mock.patch.dict(os.environ, {"INV_HOJE": HOJE})
        p.start()
        self.addCleanup(p.stop)
        S._lista.clear()
        S._lista_calado[0] = None

    def consumivel(self, nome, ate=None, **mais):
        """Um consumível que dura até `ate` (AAAA-MM-DD); sem ele, sem duração."""
        area = self.store.create_room({"kind": "consumiveis"})
        it = self.store.create_items([{"room": area["id"], "name": nome, **({"dur": 10} if ate else {}), **mais}], "Ana")[0]
        if ate:
            self.store.item(it["id"])["durAt"] = (date.fromisoformat(ate) - S.timedelta(days=10)).isoformat() + "T08:00:00"
        return self.store.item(it["id"])

    def agora(self):
        return json.loads(F.chamar(S, "agora", {}, {"id": "person.ana", "nome": "Ana"}, "CorrerIA"))


class Acabando(Base):
    def test_os_que_acabaram_e_os_que_acabam_do_mais_antigo_ao_ultimo(self):
        for nome, ate in (("Sabão", "2026-11-10"), ("Detergente", "2026-11-05"), ("Creme", "2026-10-01"), ("Álcool", "2026-11-05"),
                          ("Papel", "2026-11-11"), ("Esponja", None)):
            self.consumivel(nome, ate)
        velho = self.consumivel("Creme arquivado", "2026-10-02")
        velho["archived"] = True
        self.assertEqual([(x["name"], x["ate"]) for x in S.consumiveis_acabando(5)],
                         [("Creme", "2026-10-01"), ("Álcool", "2026-11-05"), ("Detergente", "2026-11-05"), ("Sabão", "2026-11-10")],
                         "hoje e daqui a 5 dias entram; daqui a 6, sem duração e arquivado, não")
        self.assertEqual(len(S.consumiveis_acabando(6)), 5)
        self.store.settings["consumiveis"] = False
        self.assertEqual(S.consumiveis_acabando(5), [], "com os consumíveis desligados, nada")

    def test_sem_a_area(self):
        self.assertEqual(S.consumiveis_acabando(5), [])


class NaLista(Base):
    """Quem já está na lista de compras do EconomIA: o servidor pergunta um nome por vez e lembra por LISTA_VALE segundos."""

    def setUp(self):
        super().setUp()
        self.na, self.pedidos, self.falha = {"Sabão"}, [], {}
        self.antigo, self.fora, self.todos = True, None, []
        self.itens = [{"id": f"con-{i}", "name": n, "ate": HOJE} for i, n in enumerate(("Creme", "Sabão", "Papel"), 1)]
        self.agora_s = 1000.0
        for alvo, novo in (("economia_on", lambda: True), ("economia_pedir", self.economia)):
            p = mock.patch.object(S, alvo, novo)
            p.start()
            self.addCleanup(p.stop)
        p = mock.patch.object(S.time, "monotonic", lambda: self.agora_s)
        p.start()
        self.addCleanup(p.stop)

    def economia(self, metodo, query="", body=None, prazo=8):
        if (body or {}).get("acao") == "na_lista":  # 1.226.1: por todos de uma vez; o de antes da 1.153.6 pede o nome
            self.assertEqual((metodo, prazo), ("POST", S.LISTA_PRAZO))
            self.todos.append(body["nomes"])
            if self.fora or self.antigo:
                raise self.fora or S.ApiError(400, 'Falta "nome": o nome do produto.')
            return {"na_lista": [n for n in (" ".join(x.split()) for x in body["nomes"]) if n in self.na]}
        nome = S.urllib.parse.parse_qs(query.lstrip("?"))["nome"][0]
        self.pedidos.append(nome)
        self.assertEqual((metodo, prazo), ("GET", S.LISTA_PRAZO), "só pergunta, com o prazo curto")
        if nome in self.falha:
            raise self.falha[nome]
        return {"na_lista": nome in self.na}

    def test_pergunta_uma_vez_e_lembra(self):
        self.assertEqual(S.lista_sabida(self.itens), set(), "antes da primeira resposta, ninguém")
        self.assertEqual(S.lista_conferir(self.itens), {"con-2"})
        self.assertEqual(sorted(self.pedidos), ["Creme", "Papel", "Sabão"])
        self.assertEqual((S.lista_conferir(self.itens), S.lista_sabida(self.itens)), ({"con-2"}, {"con-2"}))
        self.assertEqual(len(self.pedidos), 3, "dentro do prazo, sem perguntar de novo")
        self.itens[0]["name"] = "Sabão"
        self.assertEqual(S.lista_conferir(self.itens), {"con-1", "con-2"}, "com outro nome, a resposta de antes não vale")
        self.assertEqual(self.pedidos[3:], ["Sabão"])
        self.agora_s += S.LISTA_VALE + 1
        self.na = set()
        self.assertEqual(S.lista_sabida(self.itens), {"con-1", "con-2"}, "a tela começa com o que já se sabia")
        self.assertEqual(S.lista_conferir(self.itens), set(), "passado o prazo, pergunta de novo")

    def test_o_economia_fora_do_ar_ninguem_some(self):
        S.lista_conferir(self.itens)
        self.agora_s += S.LISTA_VALE + 1
        self.falha = {n: S.ApiError(502, "O EconomIA não respondeu.") for n in ("Creme", "Sabão", "Papel")}
        self.pedidos.clear()
        with self.assertLogs(S.log, "INFO") as lg:
            self.assertEqual(S.lista_conferir(self.itens), set())
            self.assertEqual(S.lista_conferir(self.itens), set())
            self.assertEqual(self.pedidos, ["Creme"], "parou no primeiro e, na pausa, não pergunta")
            self.agora_s += S.LISTA_PAUSA + 1
            self.assertEqual(S.lista_conferir(self.itens), set())
            self.assertEqual(len(self.pedidos), 2, "depois da pausa, tenta de novo")
        self.assertEqual(len(lg.output), 1, "uma linha só no Registro enquanto está fora")
        self.falha = {}
        self.agora_s += S.LISTA_PAUSA + 1
        self.assertEqual(S.lista_conferir(self.itens), {"con-2"}, "voltou")

    def test_um_sem_resposta_e_um_nome_que_ele_nao_aceita(self):
        self.na = {"Creme", "Sabão", "Papel"}
        self.falha = {"Sabão": S.ApiError(502, "x"), "Creme": S.ApiError(400, "Diga o nome do item.")}
        self.assertEqual(S.lista_conferir(self.itens), {"con-3"}, "sem resposta fica na tela; recusado, está fora da lista")
        self.pedidos.clear()
        S.lista_conferir(self.itens)
        self.assertEqual(self.pedidos, ["Sabão"], "só o que não teve resposta é perguntado de novo")

    def test_o_toque_no_carrinho_vale_mais_que_a_pergunta_de_antes(self):
        antes = self.agora_s
        self.agora_s += 2
        S.lista_lembrar(self.itens[0], True)
        S.lista_lembrar(self.itens[0], False, desde=antes)
        self.assertEqual(S.lista_sabida(self.itens), {"con-1"})
        self.agora_s += 1
        S.lista_lembrar(self.itens[0], False, desde=self.agora_s)
        self.assertEqual(S.lista_sabida(self.itens), set())

    def test_todos_de_uma_vez(self):
        """1.226.1 (EconomIA 1.153.6): o carrinho de cada consumível, e não só o dos que estão acabando."""
        self.antigo = False
        mais = [*self.itens, {"id": "con-9", "name": "Pó  de  café"}]
        self.na.add("Pó de café")
        with mock.patch.object(S, "consumiveis_em_uso", lambda: mais):
            self.assertEqual(S.lista_de_todos(), {"na_lista": [], "na_lista_todos": False}, "antes da resposta, não sabe")
            self.assertEqual(S.lista_conferir(self.itens[:1], mais), set())
            self.assertEqual(S.lista_de_todos(), {"na_lista": ["con-2", "con-9"], "na_lista_todos": True})
            self.assertEqual((len(self.todos), self.pedidos), (1, []), "um pedido só")
            S.lista_conferir(self.itens[:1], mais)
            self.assertEqual(len(self.todos), 1, "dentro do prazo, sem perguntar de novo")
            mais.append({"id": "con-10", "name": "Novo"})
            self.assertFalse(S.lista_de_todos()["na_lista_todos"])
            S.lista_conferir([], mais)
            self.assertEqual((self.todos[1:], S.lista_de_todos()["na_lista_todos"]), ([["Novo"]], True), "só pelo que falta")
            self.agora_s += S.LISTA_VALE + 1
            self.fora = S.ApiError(502, "O EconomIA não respondeu.")
            self.assertEqual((S.lista_conferir([], mais), S.lista_de_todos()), (set(), {"na_lista": [], "na_lista_todos": False}))
        with mock.patch.object(S, "consumiveis_em_uso", lambda: []):
            self.assertFalse(S.lista_de_todos()["na_lista_todos"])

    def test_um_economia_de_antes_diz_so_dos_que_acabam(self):
        mais = [*self.itens, {"id": "con-9", "name": "Pó de café"}]
        self.assertEqual(S.lista_conferir(self.itens[:2], mais), {"con-2"})
        self.assertEqual((sorted(self.pedidos), len(self.todos)), (["Creme", "Sabão"], 1))
        self.assertEqual(S.lista_conferir([], mais), set())
        self.assertEqual(len(self.pedidos), 2, "ninguém acabando: não pergunta um por um")
        with mock.patch.object(S, "consumiveis_em_uso", lambda: mais):
            self.assertEqual(S.lista_de_todos(), {"na_lista": ["con-2"], "na_lista_todos": False})
        with mock.patch.object(S, "economia_pedir", lambda *a, **k: {"na_lista": True}):
            self.assertFalse(S._lista_perguntar_todos(mais), "uma resposta que não é uma lista")

    def test_quais_estao_em_uso(self):
        self.store.settings["consumiveis"] = False
        self.assertEqual(S.consumiveis_em_uso(), [])
        self.store.settings["consumiveis"] = True
        area = self.store.consumiveis_room() or self.store.create_room({"kind": "consumiveis"})
        um, dois = self.store.create_items([{"room": area["id"], "name": n} for n in ("Mel", "Sal")], "Ana")
        self.store.archive_item(dois["id"], True, "Ana")
        nomes = [i["name"] for i in S.consumiveis_em_uso()]
        self.assertEqual(("Mel" in nomes, "Sal" in nomes), (True, False))

    def test_sem_compartilhar_nao_pergunta(self):
        S.lista_conferir(self.itens)
        with mock.patch.object(S, "economia_on", lambda: False):
            self.pedidos.clear()
            self.assertEqual((S.lista_conferir(self.itens), S.lista_sabida(self.itens), self.pedidos), (set(), set(), []))
        self.assertEqual(S.lista_conferir([]), set())

    def test_por_tras_nao_segura_quem_pede(self):
        solta = threading.Event()
        self.addCleanup(solta.set)

        def lenta(*a, **k):
            solta.wait(10)
            return {"na_lista": True}
        t0 = time.perf_counter()
        with mock.patch.object(S, "economia_pedir", lenta):
            S.lista_por_tras(self.itens, espera=0.05)
            self.assertLess(time.perf_counter() - t0, 5, "espera só o combinado")
            self.assertEqual(S.lista_sabida(self.itens), set())
            solta.set()
            with S._LISTA_PEDINDO:
                pass
        S.lista_por_tras([], espera=1)


def nova(titulo, tipo="atualizacao", data="2026-10-20", lida=False):
    resumo = "O fabricante chamou de volta o lote: a peça pode esquentar." if tipo == "recall" else "x"
    return {"tipo": tipo, "titulo": titulo, "resumo": resumo, "data": data, "fonte": f"https://fab.exemplo/{len(titulo)}", "boato": False, **({} if lida else {"nova": True})}


class ComNovas(Base):
    def grava(self, itens=None, apps=None, at="2026-11-01T10:00:00-03:00"):
        def conf(v):
            em, ns = v if isinstance(v, tuple) else (at, v)
            return {"at": em, "news": {"produto": "x", "novidades": ns}}
        S.write_json_atomic(S.NEWS_FILE, {"itens": {k: conf(v) for k, v in (itens or {}).items()}, "apps": {k: conf(v) for k, v in (apps or {}).items()}})


class NovasPorLer(ComNovas):
    """As novidades que ninguém abriu (a marca Nova): uma linha por equipamento ou app, os recalls primeiro."""

    def test_uma_linha_por_equipamento_recall_primeiro_e_depois_a_mais_nova(self):
        self.grava({TV: [nova("Firmware 2"), nova("Modelo novo", data="2026-10-28"), nova("Já vi esta", data="2026-11-01", lida=True)],
                    NOTEBOOK: [nova("Bateria nova", data="2026-11-02"), nova("Troca da fonte", "recall", "2026-03-01")],
                    AR: [nova("Conexão melhor", data="2026-11-03")], CAIXA: [nova("Vista", lida=True)]})
        nome = {i: self.store.item(i)["name"] for i in (TV, NOTEBOOK, AR)}
        comodo = {i: self.store.room(self.store.item(i)["room"])["name"] for i in (TV, NOTEBOOK, AR)}
        self.assertEqual(S.novas_por_ler(), [
            {"tipo": "item", "id": NOTEBOOK, "itens": [NOTEBOOK], "nome": nome[NOTEBOOK], "onde": comodo[NOTEBOOK], "titulo": "Recall: Troca da fonte", "recall": True},
            {"tipo": "item", "id": AR, "itens": [AR], "nome": nome[AR], "onde": comodo[AR], "titulo": "Conexão melhor"},
            {"tipo": "item", "id": TV, "itens": [TV], "nome": nome[TV], "onde": comodo[TV], "titulo": "Modelo novo"}])
        S.news_seen({"item": NOTEBOOK})
        self.assertEqual([x["id"] for x in S.novas_por_ler()], [AR, TV], "quem abre tira a linha")

    def test_o_mesmo_em_dois_comodos_e_um_so(self):
        outro = self.store.create_items([{"room": self.store.item(NOTEBOOK)["room"], "name": self.store.item(TV)["name"] + " preta", "cat": "eletronicos"}], "Ana")[0]
        self.grava({TV: ("2026-11-01T10:00:00-03:00", [nova("De antes")]), outro["id"]: ("2026-11-02T10:00:00-03:00", [nova("Recall do cabo", "recall")])})
        self.assertEqual(S.novas_por_ler(), [{"tipo": "item", "id": outro["id"], "itens": [TV, outro["id"]], "nome": self.store.item(TV)["name"], "onde": "2 cômodos",
                                              "titulo": "Recall do cabo", "recall": True}], "o resultado mais novo, com o nome mais curto e sem repetir a palavra")
        S.news_seen({"item": TV})
        self.assertEqual(S.novas_por_ler(), [], "abrir um lê os dois")

    def test_desligado_ou_fora_da_lista_nao_entra(self):
        self.grava({TV: [nova("Firmware")], SOFA: [nova("Não é eletrônico")], "nao-existe": [nova("x")]}, {"com.exemplo.fotos": [nova("App")], "pc.editor": [nova("PC")]})
        self.assertEqual([x["id"] for x in S.novas_por_ler()], [TV], "um item de outra categoria e os apps desligados ficam de fora")
        for chave in ("ai", "news", "itens"):
            self.store.settings[chave] = False
            self.assertEqual(S.novas_por_ler(), [], chave)
            self.store.settings[chave] = True
        S.write_json_atomic(S.NEWS_FILE, {"itens": {TV: {"at": 5, "news": None}, NOTEBOOK: "x", AR: {"news": {"novidades": None}}}})
        self.assertEqual(S.novas_por_ler(), [], "um guardado estragado não derruba a tela")

    def test_os_apps_do_celular_e_do_computador(self):
        self.store.settings.update(news_apps=True, news_pc=True)
        S.write_json_atomic(S.APPS_FILE, {"apps": {"com.exemplo.fotos": {"nome": "Fotos", "pessoas": ["Ana", "Beto"]}, "com.exemplo.mapa": {"nome": "Mapa", "pessoas": []},
                                                   "com.exemplo.banco": {"nome": "Banco", "pessoas": ["Ana"]}}})
        S.write_json_atomic(S.APPS_PC_FILE, {"apps": {"pc.editor": {"nome": "Editor Sol"}}})
        self.grava(apps={"com.exemplo.fotos": [nova("Modo novo", data="2026-10-03")], "com.exemplo.mapa": [nova("Rotas", data="2026-10-02")], "com.exemplo.banco": [],
                         "pc.editor": [nova("Versão 9", data="2026-10-01")]})
        self.assertEqual(S.novas_por_ler(), [
            {"tipo": "app", "id": "com.exemplo.fotos", "nome": "Fotos", "onde": "Ana e Beto", "titulo": "Modo novo"},
            {"tipo": "app", "id": "com.exemplo.mapa", "nome": "Mapa", "onde": "App do celular", "titulo": "Rotas"},
            {"tipo": "app", "id": "pc.editor", "pc": True, "nome": "Editor Sol", "onde": "App do computador", "titulo": "Versão 9"}])
        self.assertEqual(S.app_news_of("com.exemplo.fotos")["news"]["novidades"][0]["titulo"], "Modo novo", "a janela da linha lê só o app dela")
        self.assertEqual(S.app_news_of("com.exemplo.outro"), {})
        S.news_seen({"pacote": "com.exemplo.fotos"})
        self.store.settings["news_pc"] = False
        self.assertEqual([x["id"] for x in S.novas_por_ler()], ["com.exemplo.mapa"])
        self.assertApiError(409, S.app_news_of, "pc.editor")


def nota(n, total=50.0, itens=2, **mais):
    """Uma nota lida, com a chave de 44 números terminada em n."""
    return {"chave": str(n).rjust(44, "4"), "emitente": f"Mercado {n}", "data": "20/12/2026", "modelo": "65", "total": total,
            "itens": [{"nome": f"Produto {i}", "qtd": 1, "un": "UN", "preco_total": total / itens, "destino": "consumivel"} for i in range(itens)], **mais}


class Tela:
    """O pedido da tela, sem o HTTP: o que foi mandado e o que voltou."""

    def __init__(self, corpo=None):
        self.corpo, self.code, self.data = corpo or {}, None, None

    def read_body(self):
        return self.corpo

    def user(self):
        return "Ana"

    def send_json(self, d, code=200):
        self.code, self.data = code, d


class NotasPorLancar(Base):
    """As notas fiscais lidas e não lançadas (o dono: «no agora também deve mostrar em vermelho e mostrar no agora as nfces
    pendentes de lançamento»): as da janela da Nota fiscal, até lançar ou dispensar."""

    def pedir(self, rota, corpo=None):
        h = Tela(corpo)
        rota(h, {})
        return h.data

    def ler(self, *notas):
        for i, n in enumerate(notas):
            with mock.patch.object(S.time, "time", lambda i=i: 1_700_000_000 + i):
                S._nfce_cache_gravar(n)

    def test_da_lida_por_ultimo_a_mais_antiga(self):
        self.assertEqual(S.notas_por_lancar(), [], "nenhuma lida")
        self.ler(nota(1), nota(2, total=152.3, itens=8), nota(3, itens=1))
        r = S.notas_por_lancar()
        self.assertEqual([x["emitente"] for x in r], ["Mercado 3", "Mercado 2", "Mercado 1"])
        self.assertEqual((r[1]["chave"], r[1]["data"], r[1]["qtd_itens"], r[1]["total"]), (nota(2)["chave"], "20/12/2026", 8, 152.3))
        self.assertNotIn("falta_gasto", r[1])
        for quem in (self.pedir(S.r_rev), self.pedir(S.r_nfce_estado)):
            self.assertEqual(quem.get("notas") or quem["pendentes"], r, "as mesmas na janela da Nota fiscal e no que a tela confere a cada 30 s")
        with open(S.NFCE_CACHE_FILE, "w", encoding="utf-8") as f:
            f.write("[1, 2]")
        self.assertEqual(S.notas_por_lancar(), [])
        with open(S.NFCE_CACHE_FILE, "w", encoding="utf-8") as f:
            f.write("{estragado")
        self.assertEqual(S.notas_por_lancar(), [], "um arquivo estragado não derruba a tela")

    def test_o_arquivo_so_e_lido_de_novo_quando_muda(self):
        self.ler(nota(1))
        S.notas_por_lancar()[0]["emitente"] = "mudado por fora"
        with mock.patch.object(S.json, "load", side_effect=AssertionError("não era para ler de novo")):
            self.assertEqual(S.notas_por_lancar()[0]["emitente"], "Mercado 1")
        self.ler(nota(2))
        self.assertEqual(len(S.notas_por_lancar()), 2)

    def test_dispensar_e_desfazer(self):
        self.ler(nota(1), nota(2))
        self.assertEqual([x["emitente"] for x in self.pedir(S.r_nfce_dispensar, {"chave": nota(2)["chave"]})["pendentes"]], ["Mercado 1"])
        self.assertEqual(len(S.notas_por_lancar()), 1)
        self.assertEqual([x["emitente"] for x in self.pedir(S.r_nfce_dispensar, {"chave": nota(2)["chave"], "dispensada": False})["pendentes"]],
                         ["Mercado 2", "Mercado 1"], "o Desfazer põe no mesmo lugar")
        self.assertApiError(400, S.r_nfce_dispensar, Tela({"chave": "123"}), {})

    def test_desligado_nao_mostra(self):
        self.ler(nota(1))
        self.store.settings["consumiveis"] = False
        self.assertEqual(len(S.notas_por_lancar()), 1, "só com os itens da casa")
        self.store.settings.update(consumiveis=True, itens=False)
        self.assertEqual(len(S.notas_por_lancar()), 1, "só com os consumíveis")
        self.store.settings["consumiveis"] = False
        self.assertEqual(S.notas_por_lancar(), [], "com os dois desligados, a nota não teria onde entrar")

    def salvar(self, n, gasto=True):
        return self.pedir(S.r_nfce_salvar, {"emitente": n["emitente"], "data": n["data"], "modelo": "65", "chave": n["chave"],
                                            "itens": [{"nome": "Produto 0", "destino": "consumivel", "valor": 5}],
                                            "gerencia": {"ativo": gasto, "valor": n["total"], "conta": "k-1", "categoria": "c-1"}})

    def test_os_itens_entraram_e_o_gasto_nao(self):
        """Continua na lista, dizendo que falta o gasto, e sai quando ele entra ou quando a pessoa dispensa."""
        self.ler(nota(1), nota(2), nota(3))
        with mock.patch.object(S, "correria_chrome_chamar", side_effect=S.ApiError(502, "O GerencIA não respondeu.")):
            r = self.salvar(nota(1))
            self.assertEqual((r["ok"], r["consumiveis"], r["gerencia_erro"]), (True, 1, "O GerencIA não respondeu."))
            self.salvar(nota(3))
        self.assertEqual([(x["emitente"], x.get("falta_gasto")) for x in r["pendentes"]], [("Mercado 3", None), ("Mercado 2", None), ("Mercado 1", True)])
        self.assertIs(self.pedir(S.r_nfce_abrir, {"url": nota(1)["chave"]})["nota"]["falta_gasto"], True, "a janela abre no gasto")
        self.ler(nota(1))
        self.assertIs(S._nfce_cache_gravar(nota(1))["falta_gasto"], True, "ler de novo não perde a marca")
        n_itens, pediu = len(self.store.data["items"]), []

        def gerencia(metodo, rota, corpo=None, timeout=0):
            pediu.append((metodo, rota, corpo))
            return {"texto": "Lançado."}
        gasto = {"chave": nota(1)["chave"], "gerencia": {"ativo": True, "descricao": "Compra do mês", "valor": 50, "conta": "k-1", "cartao": True, "parcelas": 2}}
        with mock.patch.object(S, "correria_chrome_chamar", side_effect=S.ApiError(502, "x")):
            r = self.pedir(S.r_nfce_gasto, gasto)
        self.assertEqual((r["gerencia_ok"], len(r["pendentes"])), (False, 3), "falhou de novo: continua")
        with mock.patch.object(S, "correria_chrome_chamar", side_effect=gerencia):
            r = self.pedir(S.r_nfce_gasto, gasto)
        self.assertEqual((r["gerencia_ok"], r["gerencia_resumo"], [x["emitente"] for x in r["pendentes"]]), (True, "R$ 50,00 · Cartão de crédito (2x)", ["Mercado 3", "Mercado 2"]))
        self.assertEqual(pediu, [("POST", "/api/central/gerencia/lancar", {"descricao": "Compra do mês", "valor": 25.0, "cartao": True, "obs": f"NFC-e · Chave {nota(1)['chave']}",
                                                                          "data": "2026-12-20", "conta": "k-1", "parcelas": 2, "valor_total": 50.0})], "com a data, a chave e a forma da nota")
        self.assertEqual(len(self.store.data["items"]), n_itens, "os itens não entram de novo")
        self.assertIn("lancado_gerencia", self.pedir(S.r_nfce_abrir, {"url": nota(1)["chave"]})["nota"])
        self.assertApiError(409, S.r_nfce_gasto, Tela(gasto), {})
        self.assertApiError(404, S.r_nfce_gasto, Tela({"chave": nota(9)["chave"]}), {})
        self.assertApiError(400, S.r_nfce_gasto, Tela({"chave": nota(3)["chave"]}), {})
        self.assertEqual([x["emitente"] for x in self.pedir(S.r_nfce_dispensar, {"chave": nota(3)["chave"]})["pendentes"]], ["Mercado 2"], "dispensada, sai")

    def test_o_app_para_no_meio_do_gasto(self):
        """1.226.3: parado entre gravar os itens e o GerencIA responder, o gasto se perdia calado: a nota dizia que já tinha entrado.
        Ela fica nas Pendentes, para conferir lá: às vezes o gasto entrou."""
        self.ler(nota(1))
        chave = nota(1)["chave"]
        gasto = {"chave": chave, "gerencia": {"ativo": True, "valor": 50}}

        def marcas():
            n = self.pedir(S.r_nfce_abrir, {"url": chave})["nota"]
            pend = [(x.get("falta_gasto"), x.get("gasto_duvida")) for x in S.notas_por_lancar()]
            self.assertEqual(pend, [(n.get("falta_gasto"), n.get("gasto_duvida"))] if n.get("falta_gasto") else [], "a lista e a janela dizem o mesmo")
            return n.get("falta_gasto"), n.get("gasto_duvida")
        with mock.patch.object(S, "correria_chrome_chamar", side_effect=SystemExit), self.assertRaises(SystemExit):
            self.salvar(nota(1))
        self.assertEqual(marcas(), (True, True))
        self.assertEqual(self.agora()["linhas"][-1]["detalhe"].split(" · ")[0], "confira no GerencIA se o gasto entrou")
        self.assertIs(S._nfce_cache_gravar(nota(1))["gasto_duvida"], True)
        self.assertEqual(marcas(), (True, True), "ler de novo não perde a marca")
        with mock.patch.object(S, "correria_chrome_chamar", side_effect=S.ApiError(503, "x")):
            self.pedir(S.r_nfce_gasto, gasto)
        self.assertEqual(marcas(), (True, True), "um erro depois não diz se o da vez de antes entrou")
        with mock.patch.object(S, "correria_chrome_chamar", return_value={"texto": "Lançado."}):
            self.assertEqual(self.pedir(S.r_nfce_gasto, gasto)["pendentes"], [])
        self.assertEqual(marcas(), (None, None))

    def test_o_gasto_que_foi_recusado_ou_demorou(self):
        self.ler(nota(1), nota(2))
        for n, erro, duvida in ((nota(1), S.ApiError(400, "Esta conta não existe."), None), (nota(2), S.ApiError(502, "O GerencIA não respondeu a tempo."), True)):
            with mock.patch.object(S, "correria_chrome_chamar", side_effect=erro):
                r = self.salvar(n)
            self.assertEqual({x["emitente"]: x.get("gasto_duvida") for x in r["pendentes"]}.get(n["emitente"], "fora"), duvida, erro.msg)
        gasto = {"chave": nota(1)["chave"], "gerencia": {"ativo": True, "valor": 50}}
        with mock.patch.object(S, "correria_chrome_chamar", side_effect=SystemExit), self.assertRaises(SystemExit):
            self.pedir(S.r_nfce_gasto, gasto)
        self.assertEqual([x.get("gasto_duvida") for x in S.notas_por_lancar()], [True, True], "parado no meio do Lançar, a dúvida fica")

    def test_o_lancar_de_outro_celular_espera_quem_salva(self):
        """1.226.3: a nota já está nas Pendentes enquanto o gasto vai ao GerencIA: tocada noutro celular, ela não lança outra vez."""
        self.ler(nota(1))
        pediu, saiu, no_gerencia, segue = [], [], threading.Event(), threading.Event()

        def gerencia(metodo, rota, corpo=None, timeout=0):
            pediu.append(corpo["valor"])
            no_gerencia.set()
            self.assertTrue(segue.wait(10))
            return {"texto": "Lançado."}

        def lancar():
            try:
                saiu.append(self.pedir(S.r_nfce_gasto, {"chave": nota(1)["chave"], "gerencia": {"ativo": True, "valor": 50}})["gerencia_ok"])
            except S.ApiError as e:
                saiu.append(e.status)
        with mock.patch.object(S, "correria_chrome_chamar", side_effect=gerencia):
            um, outro = threading.Thread(target=self.salvar, args=(nota(1),)), threading.Thread(target=lancar)
            um.start()
            self.assertTrue(no_gerencia.wait(10))
            outro.start()
            outro.join(0.3)
            segue.set()
            um.join(10), outro.join(10)
        self.assertEqual((len(pediu), saiu, S.notas_por_lancar()), (1, [409], []))

    def test_dois_celulares_no_mesmo_instante_lancam_uma_vez(self):
        """1.226.1: os dois liam «falta o gasto» antes de o primeiro terminar, e o GerencIA ficava com a compra em dobro."""
        self.ler(nota(1))
        with mock.patch.object(S, "correria_chrome_chamar", side_effect=S.ApiError(502, "x")):
            self.salvar(nota(1))
        gasto, pediu, no_gerencia, segue = {"chave": nota(1)["chave"], "gerencia": {"ativo": True, "valor": 50}}, [], threading.Event(), threading.Event()

        def gerencia(metodo, rota, corpo=None, timeout=0):
            pediu.append(corpo["valor"])
            no_gerencia.set()
            self.assertTrue(segue.wait(10))
            return {"texto": "Lançado."}
        saiu = []

        def tocar():
            try:
                saiu.append(self.pedir(S.r_nfce_gasto, gasto)["gerencia_ok"])
            except S.ApiError as e:
                saiu.append(e.status)
        with mock.patch.object(S, "correria_chrome_chamar", side_effect=gerencia):
            um, outro = threading.Thread(target=tocar), threading.Thread(target=tocar)
            um.start()
            self.assertTrue(no_gerencia.wait(10))
            outro.start()
            outro.join(0.3)
            segue.set()
            um.join(10), outro.join(10)
        self.assertEqual((pediu, saiu), ([50.0], [True, 409]))

    def test_sem_pedir_o_gasto_a_nota_esta_lancada(self):
        self.ler(nota(1))
        self.assertEqual(self.salvar(nota(1), gasto=False)["pendentes"], [])

    def test_na_ferramenta(self):
        self.ler(*[nota(i, total=1234.5, itens=1 if i == 5 else 3) for i in range(6)])
        with mock.patch.object(S, "correria_chrome_chamar", side_effect=S.ApiError(502, "x")):
            self.salvar(nota(4))
        creme = self.consumivel("Creme", "2026-11-04")
        r = self.agora()
        self.assertEqual(r["linhas"][0]["texto"], creme["name"], "os consumíveis antes")
        self.assertEqual([x["tipo"] for x in r["linhas"]], ["consumivel"] + ["nota"] * F.AGORA_NOTAS)
        notas = {x["texto"]: x for x in r["linhas"][1:]}
        self.assertEqual(notas["Mercado 5"], {"texto": "Mercado 5", "detalhe": "nota por lançar · 20/12/2026 · 1 item · R$ 1234,50", "tipo": "nota"})
        self.assertEqual(notas["Mercado 4"]["detalhe"], "falta lançar o gasto no GerencIA · 20/12/2026 · 3 itens · R$ 1234,50")
        self.assertEqual((r["total"], r["notas_por_lancar"]), (7, 6))


class NaFerramenta(ComNovas):
    """A agora do CorrerIA: o que já está na lista de compras diz isso, e as novidades por ler vão junto."""

    def test_a_lista_de_compras_e_as_novidades(self):
        creme, sabao = self.consumivel("Creme", "2026-11-04"), self.consumivel("Sabão", "2026-11-08")
        self.grava({TV: [nova("Firmware 2")], NOTEBOOK: [nova("Recall da fonte", "recall")]})
        with mock.patch.object(S, "economia_on", lambda: True), mock.patch.object(S, "economia_pedir", lambda m, q="", body=None, prazo=8: {"na_lista": [n for n in body["nomes"] if n == "Sabão"]}):
            r = self.agora()
        self.assertEqual(r, {"linhas": [
            {"texto": self.store.item(NOTEBOOK)["name"], "detalhe": "Recall da fonte", "tom": "atrasado", "tipo": "recall"},
            {"texto": "Creme", "detalhe": "acabou ontem", "tom": "atrasado", "tipo": "consumivel"},
            {"texto": "Sabão", "detalhe": "acaba em 3 dias · na lista de compras", "tipo": "consumivel", "na_lista": True},
            {"texto": self.store.item(TV)["name"], "detalhe": "novidade: Firmware 2", "tipo": "novidade"}], "total": 4, "novidades_para_ler": 2})
        self.assertEqual(S.lista_sabida([creme, sabao]), set(), "com o EconomIA sem compartilhar, a lembrança não vale")

    def test_a_garantia_aparece_com_muitos_consumiveis_acabando(self):
        """1.226.1: eram só 8 linhas, e o quadro Garantias do CorrerIA dizia que não havia garantia vencendo."""
        for i in range(12):
            self.consumivel(f"Creme {i}", "2026-11-01")
        tv = self.store.item(TV)
        with mock.patch.object(S, "warranty_days", lambda it: 5 if it["id"] == TV else None):
            r = self.agora()
        self.assertIn({"texto": tv["name"], "detalhe": "garantia acaba em 5 dias", "tipo": "garantia"}, r["linhas"])
        for i in range(F.AGORA_MAX):  # 1.226.2: o limite é de cada tipo
            self.consumivel(f"Sabão {i}", "2026-11-01")
        with mock.patch.object(S, "warranty_days", lambda it: 5 if it["id"] == TV else None):
            r = self.agora()
        self.assertEqual([[x["tipo"] for x in r["linhas"]].count(t) for t in ("consumivel", "garantia")] + [r["total"]], [F.AGORA_MAX, 1, F.AGORA_MAX + 13])

    def test_muitas_novidades_nao_tiram_o_lugar_dos_outros(self):
        for i in range(F.AGORA_MAX + 1):
            self.consumivel(f"Creme {i}", "2026-11-06")
        self.store.settings.update(news_apps=True)
        S.write_json_atomic(S.APPS_FILE, {"apps": {f"com.exemplo.a{i}": {"nome": f"App {i}", "pessoas": ["Ana"]} for i in range(6)}})
        self.grava(apps={f"com.exemplo.a{i}": [nova(f"Versão {i}")] for i in range(6)})
        r = self.agora()
        self.assertEqual([x["tipo"] for x in r["linhas"]], ["consumivel"] * F.AGORA_MAX + ["novidade"] * F.AGORA_NOVAS)
        self.assertEqual((r["total"], r["novidades_para_ler"]), (F.AGORA_MAX + 7, 6))

    def test_so_com_as_novidades_ligadas(self):
        self.store.settings.update(consumiveis=False, garantia=False, itens=False, news_apps=True)
        S.write_json_atomic(S.APPS_FILE, {"apps": {"com.exemplo.fotos": {"nome": "Fotos", "pessoas": ["Ana"]}}})
        self.grava(apps={"com.exemplo.fotos": [nova("Modo novo")]})
        self.assertEqual([x["tipo"] for x in self.agora()["linhas"]], ["novidade"], "só com as Novidades ligadas, a ferramenta existe")
        self.store.settings["news"] = False
        with self.assertRaises(F.ErroFerramenta) as cm:
            self.agora()
        self.assertIn("as Novidades estão desligados", str(cm.exception))

    def test_sem_nada_para_ler(self):
        self.grava()
        self.assertEqual(self.agora(), {"linhas": [], "total": 0}, "sem nada para ler, sem a conta")


if __name__ == "__main__":
    unittest.main()
