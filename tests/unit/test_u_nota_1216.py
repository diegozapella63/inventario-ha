"""1.216.0 (a revisão da primeira versão): o IMEI, o número de série e o telefone nunca entram, um teste para cada caminho (a nota
fiscal, a ficha, o lote, a IA, o CorrerIA e o que os outros apps leem); o consumível que a casa já tem é renovado em vez de
repetido, e a nota sabe o que dela já entrou; o gasto vai uma vez só ao GerencIA, com o total junto das parcelas, e o erro
diz o que fazer. Casa, números e lojas inventados."""
import http.client
import io
import json
import os
import socket
import time
import unittest
import urllib.error
from unittest import mock

from _boot import UnitBase, server as S

import busca
import ferramentas as F
import nfce

IMEI = "352099001761481"  # inventado, com o dígito verificador certo
ANA = {"id": "person.ana", "nome": "Ana"}
CHAVE = "42261212345678000190550010000777771000777772"

TIRA = [
    ("CELULAR MOTO G85 PRETO IMEI 352099001761481", "CELULAR MOTO G85 PRETO", ["o IMEI"]),
    ("Celular Moto G85 Preto Imei 352099001761481", "Celular Moto G85 Preto", ["o IMEI"]),
    ("Celular G85 - IMEI1: 352099001761481 / IMEI2: 352099001761499", "Celular G85", ["o IMEI"]),
    ("Celular G85 (IMEI 1: 352099001761481, IMEI 2: 352099001761499) preto", "Celular G85 preto", ["o IMEI"]),
    ("IMEI: 35-209900-176148-1 Celular", "Celular", ["o IMEI"]),
    ("SMARTPHONE A15 128GB 352099001761481", "SMARTPHONE A15 128GB", ["o IMEI"]),
    ("352099001761481 (IMEI) Celular", "Celular", ["o IMEI"]),
    ("Celular IMEI 352099001761481 128 GB azul", "Celular 128 GB azul", ["o IMEI"]),
    ("Celular IMEI 35209900176", "Celular", ["o IMEI"]),
    ("Notebook S/N: 5CG1234XYZ", "Notebook", ["o número de série"]),
    ("Notebook SN 5CG1234XYZ", "Notebook", ["o número de série"]),
    ("TV 50 nº de série 0A1B3CXD500123", "TV 50", ["o número de série"]),
    ("TV 50 polegadas, número de série: ZX-99812-B, na sala", "TV 50 polegadas, na sala", ["o número de série"]),
    ("Furadeira. Num. de serie 123456. Comprada em 2020.", "Furadeira. Comprada em 2020.", ["o número de série"]),
    ("Furadeira azul, série: 9912345", "Furadeira azul", ["o número de série"]),
    ("Serial Number ABC12345 Impressora", "Impressora", ["o número de série"]),
    ("Assistência: telefone (11) 98765-4321", "Assistência", ["o telefone"]),
    ("Falar com a Ana, tel. 11 98765-4321, sobre a garantia", "Falar com a Ana, sobre a garantia", ["o telefone"]),
    ("Loja (11) 3456-7890", "Loja", ["o telefone"]),
    ("WhatsApp: 11987654321", "", ["o telefone"]),
    ("Contato: 0800 123 4567", "", ["o telefone"]),
    ("SAC telefone 0800 123 4567", "SAC", ["o telefone"]),
    ("NOTEBOOK LENOVO S/N PE0ABC12", "NOTEBOOK LENOVO", ["o número de série"]),
    ("NOTEBOOK LENOVO NS PE0ABC12 15 POL", "NOTEBOOK LENOVO 15 POL", ["o número de série"]),
    ("Impressora N/S 1234", "Impressora", ["o número de série"]),
    ("Fone: 34567890 da loja", "da loja", ["o telefone"]),
    ("+55 11 98765-4321", "", ["o telefone"]),
    ("Celular 11 98765-4321", "", ["o telefone"]),
    ("Linha um\nIMEI 352099001761481\nLinha dois", "Linha um\nLinha dois", ["o IMEI"]),
    ("IMEI 352099001761481, série: AB12345, tel 11 98765-4321", "", ["o IMEI", "o número de série", "o telefone"]),
    ("Celular (IMEI 352099001761481).", "Celular.", ["o IMEI"]),
]
FICA = [
    "Cafe Torrado 500G", "EAN 7891000100103", "NF-e · EAN 7891000200308 · Loja Exemplo · 20/12/2026", "2 UN · R$ 35,80 · EAN 7891000100103",
    "Carro Série 3 320i 2020", "TV Série 8000 55 polegadas", "TV série TU8000", "Relógio Series 8", "Cabo serial RS232 USB",
    "Conversor serial TTL CH340G", "SSD Black SN850X 1TB", "SSD SN 570 500GB", "Fone Tune 510BT", "FONE 2000 4000mAh", "Telefone sem fio TS 5120",
    "TELEFONE 4080050 PRETO", "Celular Moto G85 256GB", "CELULAR 7891234567895", "Capa celular 6,1", "Suporte para telefone 4,7 a 6,5",
    "Rua das Flores, s/n, 12345-000", "Terreno s/n", "35261212345678000195550010000123451234567890",
    "Chave 3526 1212 3456 7800 0195 5500 1000 0123 4512 3456 7890", "Leitor de IMEI", "Bateria 12V 7Ah 2000 ciclos", "Lote 123456789012345",
    "Boleto 34191.79001 01043.510047 91020.150008 5 95810000012345", "Imóvel matrícula 123.456", "Placa ABC1D23", "Notebook 15 3520 i5-1235U",
    "Carregador 20W 5V 3A 9V 2,22A", "Ar 12000 BTUs 220V", "Comprado em 20/12/2026 às 10:30", "Memória 3200 1600 MHz", "Livro 978-85-359-0277-5",
    "Contato magnético para porta 2 unidades", "Controle 4 em 1 (12) 1500-2000 mm", "Relé de contato 2000 4000", "Telefone da loja 0800 123 4567", "", None,
]


def xml(*produtos):
    """Uma NF-e inventada com estes produtos (o nome, o código de barras)."""
    dets = "".join(f'<det nItem="{i}"><prod><cProd>{i}</cProd><cEAN>{ean or "SEM GTIN"}</cEAN><xProd>{nome}</xProd><NCM>85171300</NCM>'
                   f"<uCom>UN</uCom><qCom>1</qCom><vUnCom>10.00</vUnCom><vProd>10.00</vProd></prod></det>" for i, (nome, ean) in enumerate(produtos, 1))
    return ('<?xml version="1.0" encoding="UTF-8"?><nfeProc xmlns="http://www.portalfiscal.inf.br/nfe" versao="4.00"><NFe>'
            f'<infNFe Id="NFe{CHAVE}" versao="4.00"><ide><nNF>77777</nNF><serie>1</serie><dhEmi>2026-12-20T10:15:00-03:00</dhEmi></ide>'
            f"<emit><CNPJ>12345678000190</CNPJ><xNome>LOJA DE EXEMPLO</xNome></emit>{dets}"
            f"<total><ICMSTot><vNF>{10 * len(produtos)}.00</vNF></ICMSTot></total></infNFe></NFe></nfeProc>")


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


class Base(UnitBase):
    def setUp(self):
        super().setUp()
        self.store.settings.update(itens=True, consumiveis=True)

    def pedir(self, rota, corpo=None, *ids):
        h = Tela(corpo)
        rota(h, *ids, {})
        return h.data

    def consumivel(self, nome, **mais):
        area = self.store.create_room({"kind": "consumiveis"})
        return self.store.create_items([{"room": area["id"], "name": nome, **mais}], "Ana")[0]


class OFiltro(unittest.TestCase):
    def test_tira_so_o_numero_da_pessoa(self):
        for texto, quer, tipos in TIRA:
            with self.subTest(texto=texto):
                self.assertEqual(busca.sem_ids(texto), (quer, tipos))

    def test_o_resto_fica(self):
        """O código de barras, o modelo, a chave da nota, a medida, a data, o lote e a placa não são o número de ninguém."""
        for texto in FICA:
            with self.subTest(texto=texto):
                self.assertEqual(busca.sem_ids(texto), (texto or "", []))

    def test_um_texto_enorme_nao_prende_o_servidor(self):
        t0 = time.time()
        for grande in ("Sala, item 12 34 56 celular 1234 tel 12 serie a1b2 " * 400, "1 " * 4000, "a1" * 4000, "série " + "a1-" * 1500):
            busca.sem_ids(grande)
        self.assertLess(time.time() - t0, 5)

    def test_a_frase(self):
        self.assertEqual(S.frase_tirei([]), "")
        self.assertEqual(S.frase_tirei(["o IMEI"], ["do nome"]), "Tirei o IMEI do nome.")
        self.assertEqual(S.frase_tirei(["o IMEI", "o IMEI", "o telefone"], ["do nome", "dos detalhes", "do nome"]), "Tirei o IMEI e o telefone do nome e dos detalhes.")
        self.assertEqual(S.frase_tirei(["o IMEI", "o número de série", "o telefone"], ["da zona"]), "Tirei o IMEI, o número de série e o telefone da zona.")


class NenhumCaminhoGuarda(Base):
    """IN-F01: o celular com o IMEI no nome, por todos os caminhos."""

    def nada(self, *trechos):
        """Nenhum arquivo da pasta de dados tem estes números."""
        for pasta, _, nomes in os.walk(S.DATA_DIR):
            for n in nomes:
                with open(os.path.join(pasta, n), "rb") as f:
                    bruto = f.read()
                for t in trechos or (IMEI,):
                    self.assertNotIn(t.encode(), bruto, f"{n} guardou {t}")

    def test_a_nota_fiscal_lida_e_salva(self):
        r = self.pedir(S.r_nfce_ler, {"conteudo": xml((f"CELULAR MOTO G85 PRETO IMEI {IMEI}", ""), ("CAFE TORRADO 500G", "7891000100103"), (f"IMEI {IMEI}", ""))})
        self.assertEqual([(i["nome"], i["nome_original"]) for i in r["nota"]["itens"]],
                         [("Celular Moto G85 Preto", "CELULAR MOTO G85 PRETO"), ("Cafe Torrado 500G", "CAFE TORRADO 500G"), ("Item da nota", "Item da nota")])
        self.assertEqual(r["tirei"], "Tirei o IMEI do nome.")
        self.assertNotIn("tirei", r["nota"]["itens"][0], "a marca não vai para a tela nem para o arquivo")
        self.nada()
        r = self.pedir(S.r_nfce_salvar, {"chave": CHAVE, "emitente": "Loja de Exemplo", "data": "20/12/2026", "modelo": "55", "room": "sala",
                                         "itens": [{"nome": f"Celular da Ana S/N 5CG1234XYZ {IMEI}", "destino": "item", "valor": 10}]})
        self.assertEqual((r["items"][0]["name"], r["tirei"]), ("Celular da Ana", "Tirei o número de série e o IMEI do nome."), "o que a pessoa escreveu na conferência")
        self.nada(IMEI, "5CG1234XYZ")

    def test_a_nota_guardada_antes_desta_versao(self):
        nota = {"chave": CHAVE, "emitente": "Loja de Exemplo", "data": "20/12/2026", "modelo": "55", "total": 10,
                "itens": [{"nome": f"Celular Imei {IMEI}", "nome_original": f"CELULAR IMEI {IMEI}", "qtd": 1}, {"nome": f"IMEI {IMEI}", "qtd": 1}]}
        S._nfce_cache_gravar(nota)
        lida = self.pedir(S.r_nfce_abrir, {"url": CHAVE})["nota"]["itens"]
        self.assertEqual([(i["nome"], i.get("nome_original")) for i in lida], [("Celular", "CELULAR"), ("Item da nota", None)])

    def test_o_novo_item_o_lote_e_o_editar(self):
        r = self.pedir(S.r_item_create, {"room": "sala", "name": f"Celular IMEI {IMEI}", "details": "Comprado em 2026.\nTel. 11 98765-4321", "zone": "Gaveta S/N 5CG1234XYZ",
                                         "flag": "Falar com a loja (11) 3456-7890"})
        it = r["item"]
        self.assertEqual((it["name"], it["details"], it["zone"], it["flag"]), ("Celular", "Comprado em 2026.", "Gaveta", "Falar com a loja"))
        self.assertEqual(r["tirei"], "Tirei o IMEI, o telefone e o número de série do nome, dos detalhes, da zona e da observação.")
        r = self.pedir(S.r_items_batch, {"items": [{"room": "sala", "name": "Abajur"}, {"room": "sala", "name": f"Tablet {IMEI}"}]})
        self.assertEqual(([i["name"] for i in r["items"]], r["tirei"]), (["Abajur", "Tablet"], "Tirei o IMEI do nome."))
        r = self.pedir(S.r_item_update, {"name": f"Celular da Ana {IMEI}"}, it["id"])
        self.assertEqual((r["item"]["name"], r["tirei"]), ("Celular da Ana", "Tirei o IMEI do nome."))
        self.assertNotIn("tirei", self.pedir(S.r_item_update, {"name": "Celular do Beto"}, it["id"]))
        self.pedir(S.r_items_bulk, {"items": [{"id": it["id"], "zone": "Armário tel 11 98765-4321"}]})
        self.assertEqual(self.item(it["id"])["zone"], "Armário")
        self.nada(IMEI, "98765-4321", "5CG1234XYZ", "3456-7890")

    def test_o_nome_que_era_so_o_numero(self):
        for corpo, frase in (({"name": f"IMEI {IMEI}"}, "O nome só tinha o IMEI. Escreva o que é o item."),
                             ({"name": "Tel. 11 98765-4321"}, "O nome só tinha o telefone. Escreva o que é o item.")):
            n = len(self.store.data["items"])
            with self.assertRaises(S.ApiError) as e:
                self.pedir(S.r_item_create, {"room": "sala", **corpo})
            self.assertEqual((e.exception.status, e.exception.msg, len(self.store.data["items"])), (400, frase, n))

    def test_o_que_ja_estava_gravado_fica_ate_alguem_mexer(self):
        it = self.items_in("sala")[0]
        it["details"] = f"IMEI {IMEI}"
        r = self.pedir(S.r_item_update, {"name": "Outro nome", "details": f"IMEI {IMEI}"}, it["id"])
        self.assertEqual((r["item"]["name"], r["item"]["details"], r.get("tirei")), ("Outro nome", f"IMEI {IMEI}", None), "o formulário manda todos os campos")
        r = self.pedir(S.r_item_update, {"details": f"IMEI {IMEI}, preto"}, it["id"])
        self.assertEqual((r["item"]["details"], r["tirei"]), ("preto", "Tirei o IMEI dos detalhes."))
        volta = self.pedir(S.r_item_create, {**it, "id": it["id"] + "9", "name": f"Celular {IMEI}", "_restore": True})
        self.assertNotIn("tirei", volta, "o Desfazer de apagar põe de volta como estava")

    def test_a_observacao_da_venda_e_o_substituir(self):
        it = self.items_in("sala")[0]
        r = self.pedir(S.r_item_update, {"sale": {"price": 100, "note": "O Beto quer ver, tel 11 98765-4321"}}, it["id"])
        self.assertEqual((r["item"]["sale"]["note"], r["tirei"]), ("O Beto quer ver", "Tirei o telefone da observação."))
        velho = self.consumivel("Creme de exemplo", dur=30)
        r = self.pedir(S.r_item_substitute, {"name": f"Creme novo {IMEI}", "dur": 30}, velho["id"])
        self.assertEqual(r["tirei"], "Tirei o IMEI do nome.")
        self.nada(IMEI, "98765-4321")

    def test_o_que_a_ia_devolve(self):
        sujo = {"name": f"Celular IMEI {IMEI}", "details": "Preto, S/N 5CG1234XYZ", "zone": "Mesa tel 11 98765-4321", "room": "sala"}
        limpo = S.clean_ai_items({"items": [sujo, {"name": f"IMEI {IMEI}"}]}, None)
        self.assertEqual([(i["name"], i["details"], i["zone"]) for i in limpo], [("Celular", "Preto", "Mesa")], "o que era só o número não vira item")
        p = S.web_product({"produto": {"nome": f"Celular {IMEI}", "detalhes": "128 GB. Tel. 11 98765-4321"}})
        self.assertEqual((p["name"], p["details"]), ("Celular", "128 GB."))
        idt = S.identificar_clean({"name": f"Celular {IMEI}", "details": "Preto\nIMEI 352099001761481", "resumo": "O celular S/N 5CG1234XYZ"})
        self.assertNotIn(IMEI, json.dumps(idt))
        self.assertNotIn("5CG1234XYZ", json.dumps(idt))

    def test_o_correria_cadastra_e_edita(self):
        txt = F.chamar(S, "cadastrar_itens", {"comodo": "sala", "itens": [{"nome": f"Celular IMEI {IMEI}", "detalhes": "S/N 5CG1234XYZ", "observacao": "tel 11 98765-4321"}]}, ANA)
        self.assertIn("Tirei o IMEI, o número de série e o telefone do nome, dos detalhes e da observação.", txt)
        it = self.store.data["items"][-1]
        self.assertEqual((it["name"], it["details"], it.get("flag")), ("Celular", "", None))
        txt = F.chamar(S, "editar_item", {"id": it["id"], "nome": f"Celular da Ana {IMEI}"}, ANA)
        self.assertIn("Tirei o IMEI do nome.", txt)
        self.assertEqual(self.item(it["id"])["name"], "Celular da Ana")
        txt = F.chamar(S, "editar_item", {"id": it["id"], "nome": f"Celular da Ana {IMEI}"}, ANA)
        self.assertIn("Nada mudou", txt)
        self.assertIn("Tirei o IMEI do nome.", txt)
        self.nada(IMEI, "5CG1234XYZ", "98765-4321")

    def test_o_que_os_outros_apps_leem(self):
        """O que já estava gravado de antes não sai daqui."""
        it = self.items_in("sala")[0]
        it.update(name=f"Celular IMEI {IMEI}", zone="Gaveta tel 11 98765-4321")
        con = self.consumivel("Creme de exemplo", dur=30)
        self.item(con["id"]).update(name=f"Creme {IMEI}", details="Loja (11) 3456-7890", gosto={"v": "amo", "at": S.now_iso()})
        with mock.patch.object(S, "exigir_integracao", create=True):
            for rota in (S.r_integracao_itens, S.r_integracao_consumiveis):
                h = Tela()
                h.headers = {}
                rota(h, {})
                txt = json.dumps(h.data, ensure_ascii=False)
                self.assertIn("Celular" if rota is S.r_integracao_itens else "Creme", txt)
                for n in (IMEI, "98765-4321", "3456-7890"):
                    self.assertNotIn(n, txt)


class RenovarEmVezDeRepetir(Base):
    """IN-F02: o que a casa já tem é renovado, e a nota sabe quando entrou e o quê."""

    def salvar(self, *itens, **mais):
        return self.pedir(S.r_nfce_salvar, {"chave": CHAVE, "emitente": "Mercado de Exemplo", "data": "20/12/2026", "modelo": "65", "room": "sala", "itens": list(itens), **mais})

    def test_o_consumivel_que_ja_existe(self):
        cafe = self.consumivel("Café Torrado 500g", dur=30, durAt="2026-01-01T08:00:00")
        sal = self.consumivel("Sal de Exemplo")
        n = len(self.store.data["items"])
        r = self.salvar({"nome": "Cafe Torrado 500G", "destino": "consumivel", "renovar": cafe["id"], "dur": 90},
                        {"nome": "Sal de Exemplo", "destino": "consumivel", "renovar": sal["id"], "dur": 60},
                        {"nome": "Leite de Exemplo", "destino": "consumivel"})
        self.assertEqual((r["renovados"], r["consumiveis"], len(r["items"]), len(self.store.data["items"])), (2, 1, 1, n + 1))
        self.assertEqual(sorted(m["id"] for m in r["mudados"]), sorted([cafe["id"], sal["id"]]))
        novo = self.item(cafe["id"])
        self.assertEqual((novo["dur"], novo["durAt"][:10]), (30, S.now_iso()[:10]), "a duração dele, contando de hoje")
        self.assertEqual(novo["name"], "Café Torrado 500g", "o nome da casa fica")
        self.assertEqual(self.item(sal["id"])["dur"], 60, "sem duração, vale a que a pessoa escolheu ali")

    def test_a_validade_lida_entre_a_compra_e_a_nota(self):
        """1.226.0: a pessoa guardou a compra, leu o código da embalagem e só depois leu a nota."""
        cafe = self.consumivel("Café Torrado 500g", dur=30, validade="2099-10-31", lote="B2")
        for gravada, fica in (("2026-12-20", True), ("2026-12-19", False)):
            self.item(cafe["id"]).update(validade="2099-10-31", lote="B2", valAt=f"{gravada}T19:00:00")
            self.salvar({"nome": "Café", "destino": "consumivel", "renovar": cafe["id"]}, data="20/12/2026 10:15:00")
            self.assertEqual(self.item(cafe["id"]).get("lote"), "B2" if fica else None, gravada)

    def test_o_que_saiu_nesse_meio_tempo_entra_como_novo(self):
        cafe = self.consumivel("Café Torrado 500g", dur=30)
        self.store.delete_item(cafe["id"])
        sofa = self.items_in("sala")[0]
        r = self.salvar({"nome": "Café", "destino": "consumivel", "renovar": cafe["id"]}, {"nome": "Chá", "destino": "consumivel", "renovar": sofa["id"]},
                        {"nome": "Mel", "destino": "consumivel", "renovar": ["x"]}, {"nome": "Copo", "destino": "item", "renovar": cafe["id"]})
        self.assertEqual((r["renovados"], r["consumiveis"], r["itens"]), (0, 3, 1), "um item da casa não é um consumível para renovar")

    def test_so_renovar_tambem_vale(self):
        cafe = self.consumivel("Café Torrado 500g", dur=30)
        r = self.salvar({"nome": "Café", "destino": "consumivel", "renovar": cafe["id"]})
        self.assertEqual((r["ok"], r["renovados"], r["items"], r["consumiveis"]), (True, 1, [], 0))

    def test_a_mesma_nota_em_dois_celulares(self):
        """1.226.2: as duas telas abertas antes de alguém salvar: a segunda punha os itens (e o gasto) de novo."""
        import threading
        nota = xml(("CAFE TORRADO 500G", "7891000100103"), ("LEITE 1L", ""), ("SAL 1KG", ""))
        self.pedir(S.r_nfce_ler, {"conteudo": nota})
        cafe, leite = ({"nome": n, "nome_original": o, "destino": "consumivel"} for n, o in (("Café", "CAFE TORRADO 500G"), ("Leite", "LEITE 1L")))
        n, saiu = len(self.store.data["items"]), []

        def toca():
            try:
                self.salvar(cafe, leite, ja=0, gerencia={"ativo": True, "valor": 30})
                saiu.append("entrou")
            except S.ApiError as e:
                saiu.append((e.status, e.msg))
        with mock.patch.object(S, "correria_chrome_chamar", return_value={"texto": "ok"}) as lanca:
            ts = [threading.Thread(target=toca) for _ in range(4)]
            [t.start() for t in ts], [t.join() for t in ts]
        ja_foi = (409, "Esta nota já entrou por outro aparelho. Abra a nota de novo para ver o que falta.")
        self.assertEqual((sorted(saiu, key=str), len(self.store.data["items"]) - n, lanca.call_count), ([ja_foi] * 3 + ["entrou"], 2, 1))
        em = self.pedir(S.r_nfce_ler, {"conteudo": nota})["nota"]["lancado_inventario"]["em"]
        self.assertEqual(self.salvar({"nome": "Sal", "nome_original": "SAL 1KG", "destino": "consumivel"}, ja=0)["consumiveis"], 1, "o que faltava entra, mesmo da tela de antes")
        self.assertEqual(self.salvar(cafe, ja=em + 60)["consumiveis"], 1, "quem abriu a nota de novo e quis pôr outra vez, põe")
        self.assertEqual(self.salvar(cafe)["consumiveis"], 1, "a tela de uma versão de antes")

    def test_a_nota_sabe_o_que_ja_entrou(self):
        self.pedir(S.r_nfce_ler, {"conteudo": xml(("CAFE TORRADO 500G", "7891000100103"), ("LEITE 1L", ""), ("SAL 1KG", ""))})
        self.salvar({"nome": "Café", "nome_original": "CAFE TORRADO 500G", "destino": "consumivel"})
        self.salvar({"nome": "Leite", "nome_original": "LEITE 1L", "destino": "consumivel"}, {"nome": "Café", "nome_original": "CAFE TORRADO 500G", "destino": "consumivel"})
        nota = self.pedir(S.r_nfce_ler, {"conteudo": xml(("CAFE TORRADO 500G", "7891000100103"), ("LEITE 1L", ""), ("SAL 1KG", ""))})["nota"]
        self.assertEqual(sorted(nota["lancado_inventario"]["linhas"]), ["CAFE TORRADO 500G", "LEITE 1L"], "somadas, sem repetir")
        self.assertGreater(nota["lancado_inventario"]["em"], 0)
        self.assertEqual(self.pedir(S.r_nfce_abrir, {"url": CHAVE})["nota"]["lancado_inventario"], nota["lancado_inventario"], "também a nota guardada")


class Resposta(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        self.close()


class OGastoUmaVezSo(Base):
    """IN-F05, IN-F09 e IN-F10: um pedido só, o total junto e uma frase que diz o que fazer."""

    def setUp(self):
        super().setUp()
        self.info = {"url": "http://correria.test:8099", "ip_url": "http://10.0.0.9:8099"}
        self.pedidos = []
        for p in (mock.patch.object(S, "correria_chrome_info", lambda: self.info), mock.patch.object(S.CORRERIA, "chave", lambda: "k")):
            p.start()
            self.addCleanup(p.stop)

    def correria(self, *respostas):
        """O CorrerIA de mentira: cada pedido leva a resposta (ou o erro) da vez."""
        fila = list(respostas)

        def abrir(req, timeout=None):
            self.pedidos.append((req.full_url, json.loads(req.data) if req.data else None, timeout))
            r = fila.pop(0)
            if isinstance(r, Exception):
                raise r
            return Resposta(json.dumps(r).encode())
        return mock.patch("urllib.request.urlopen", abrir)

    def lancar(self, valor=250.0, **ger):
        return S._nfce_lancar_gasto({"ativo": True, "valor": valor, "conta": "c1", **ger}, "Mercado de Exemplo", "20/12/2026", "65", CHAVE)

    def test_o_que_chegou_la_nao_vai_de_novo(self):
        for erro in (socket.timeout("timed out"), TimeoutError("timed out"), ConnectionResetError("reset"), http.client.RemoteDisconnected("fechou")):
            self.pedidos.clear()
            with self.subTest(erro=type(erro).__name__), self.correria(erro, {"ok": True}):
                r = self.lancar()
                self.assertEqual(len(self.pedidos), 1, "um pedido só")
                self.assertEqual((r["gerencia_ok"], r["gerencia_duvida"], r["gerencia_erro"]),
                                 (False, True, "O GerencIA não respondeu a tempo. Confira lá se o gasto entrou antes de lançar de novo."))

    def test_o_endereco_que_nem_abriu_vai_pelo_outro(self):
        with self.correria(urllib.error.URLError(socket.gaierror("não resolve")), {"texto": "Lançado."}):
            r = self.lancar()
        self.assertEqual([p[0] for p in self.pedidos], ["http://correria.test:8099/api/central/gerencia/lancar", "http://10.0.0.9:8099/api/central/gerencia/lancar"])
        self.assertEqual((r["gerencia_ok"], r["gerencia_resumo"], self.pedidos[0][2]), (True, "R$ 250,00 · À vista", 20), "espera mais que os 15 s do CorrerIA")

    def test_os_erros_dizem_o_que_fazer(self):
        fora = urllib.error.URLError(ConnectionRefusedError("urlopen error"))
        with self.correria(fora, fora):
            self.assertEqual(self.lancar(), {"gerencia_ok": False, "gerencia_erro": "O CorrerIA não respondeu. Abra o CorrerIA e lance de novo."})

        def http_erro(code, corpo):
            e = urllib.error.HTTPError("http://x", code, "ruim", {}, io.BytesIO(corpo))
            self.addCleanup(e.close)
            return e
        with self.correria(http_erro(502, json.dumps({"erro": "O GerencIA não respondeu a tempo."}).encode())):
            self.assertIs(self.lancar()["gerencia_duvida"], True, "o CorrerIA esperou por ele e não ouviu")
        with self.correria(http_erro(400, json.dumps({"erro": "Esta conta não existe."}).encode())):
            self.assertEqual(self.lancar()["gerencia_erro"], "Esta conta não existe.", "o que o GerencIA diz para a pessoa")
        with self.correria(http_erro(500, b"<html>Bad Gateway</html>")):
            self.assertEqual(self.lancar()["gerencia_erro"], "O CorrerIA recusou o pedido. Tente de novo.")
        self.info = None
        self.assertEqual(self.lancar(), {"gerencia_ok": False, "gerencia_erro": "Ligue o CorrerIA em Configurações › Integrações e lance de novo."})
        self.assertEqual(self.lancar(valor=0)["gerencia_erro"], "Informe um valor maior que zero para lançar no GerencIA.")

    def test_o_chrome_sem_o_texto_tecnico(self):
        for metodo in ("GET", "POST"):
            with self.correria(socket.timeout("timed out"), socket.timeout("timed out")), self.assertRaises(S.ApiError) as e:
                S.correria_chrome_chamar(metodo, "/api/central/chrome/estado")
            self.assertEqual(e.exception.msg, "O CorrerIA não respondeu. Abra o CorrerIA e tente de novo.")
        self.assertEqual(len(self.pedidos), 3, "a leitura tenta os dois endereços; o que muda algo, só um")

    def test_as_parcelas_levam_o_total(self):
        with self.correria({}, {}, {}):
            self.lancar(100, cartao=True, parcelas=3)
            self.lancar(250, cartao=True, parcelas=6)
            self.lancar(100, cartao=True, parcelas=1)
        self.assertEqual([(p[1]["valor"], p[1].get("parcelas"), p[1].get("valor_total")) for p in self.pedidos],
                         [(33.33, 3, 100.0), (41.67, 6, 250.0), (100.0, None, None)])


class ONomeENotas(unittest.TestCase):
    def test_as_frases_da_leitura(self):
        for conteudo, frase in (("<?xml version='1.0'?><outra><coisa/></outra>", "Este XML não é de uma nota fiscal."),
                                ("<?xml version='1.0'?><nfeProc><NFe>", "Não consegui ler este XML. Baixe o arquivo da nota de novo."),
                                ("<?xml version='1.0'?><!DOCTYPE html><html><body><p>Outra página</p></body></html>",
                                 "Não achei os itens na página aberta. Abra a nota no Chrome virtual e espere a lista aparecer.")):
            with self.assertRaises(ValueError) as e:
                nfce.parse_conteudo(conteudo)
            self.assertEqual(str(e.exception), frase)
        self.assertIn("Nota fiscal", [n[1] for n in S.NOVOS], "o nome no + do CorrerIA")


if __name__ == "__main__":
    unittest.main()
