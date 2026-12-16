"""A revisão completa de 9/12: o número de um item que não volta depois do Começar do zero, de apagar o cômodo ou de
restaurar; o recebimento da venda lançado uma vez só; importar e restaurar conferindo tudo antes de trocar; a categoria
que não é texto; a garantia e a FIPE fora de um consumível no Alterar; os lotes da IA; o rev de cada resposta; e a cópia
«antes de apagar tudo» que às vezes não era feita. A casa é a de teste; nomes e valores inventados."""
import copy
import json
import os
import threading
import time
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from unittest import mock

from _boot import UnitBase, server as S

import ferramentas as F


class H:
    """Um pedido de mentira para chamar as rotas direto."""

    def __init__(self, body=None):
        self.body, self.out = body, None

    def read_body(self):
        return self.body

    def send_json(self, obj, status=200):
        self.out = (status, obj)

    def user(self):
        return "Ana"


class NumeroNaoVolta(UnitBase):
    def novo(self, rid, name="Item novo"):
        return self.store.create_items([{"room": rid, "name": name}], "Ana")[0]

    def test_comecar_do_zero_nao_devolve_os_numeros(self):
        velhos = {i["id"] for i in self.items_in("sala")}
        maior = max(i["seq"] for i in self.items_in("sala"))
        h = H({"confirm": True})
        S.r_erase(h, {})
        self.assertEqual(h.out[0], 200)
        sala = self.store.create_room({"name": "Sala", "code": "SAL"})
        self.assertEqual(sala["code"], "SAL")
        it = self.novo(sala["id"])
        self.assertNotIn(it["id"], velhos, "o sal-001 de antes tinha tarefas no ResolvIA e novidades")
        self.assertEqual(it["seq"], maior + 1)
        self.store.load()
        self.assertEqual(self.store.data["lastSeqs"]["SAL"], maior, "a marca vai para a gravação")

    def test_apagar_o_comodo_nao_devolve_os_numeros(self):
        maior = max(i["seq"] for i in self.items_in("varanda"))
        for i in list(self.items_in("varanda")):
            self.store.delete_item(i["id"])
        self.store.delete_room("varanda")
        nova = self.store.create_room({"name": "Varanda", "code": "VAR"})
        self.assertEqual(nova["code"], "VAR")
        self.assertEqual(self.novo(nova["id"])["seq"], maior + 1)

    def test_restaurar_uma_versao_mais_velha_nao_devolve_o_numero(self):
        antes = copy.deepcopy(self.store.data)
        it = self.novo("cozinha")
        self.store.replace_all(antes)
        self.assertIsNone(self.store.item(it["id"]), "a versão de antes não tinha o item")
        self.assertEqual(self.novo("cozinha")["seq"], it["seq"] + 1, "o número do item que saiu não volta")

    def test_o_id_de_quando_nasceu_tambem_marca(self):
        it = self.novo("sala")
        self.store.update_item(it["id"], {"room": "cozinha"}, "Ana")
        self.store.delete_item(it["id"])
        self.assertGreaterEqual(self.store.data["lastSeqs"]["SAL"], it["seq"])
        self.store._marca_seq("", 3)
        self.store._marca_seq("SAL", True)
        self.store._marca_seq("SAL", -1)
        self.assertNotIn("", self.store.data["lastSeqs"])

    def test_marcas_que_nao_valem_saem(self):
        self.assertEqual(S.limpa_marcas({"sal": 4, "COZ": True, "QUA": -1, "": 2, 5: 3, "ESC": "7"}), {"SAL": 4})
        self.assertEqual(S.limpa_marcas([1]), {})
        d = copy.deepcopy(self.store.data)
        d["lastSeqs"] = {"sal": 40, "x": "y"}
        self.assertEqual(S.Store.check_inventory(d)["lastSeqs"], {"SAL": 40})
        d["lastSeqs"] = "nada"
        self.assertNotIn("lastSeqs", S.Store.check_inventory(d))
        d["lastSeqs"] = {"SAL": 40}
        self.store.replace_all(d)
        self.assertEqual(self.novo("sala")["seq"], 41, "a marca do arquivo restaurado vale")
        sala = self.store.room("sala")
        sala["lastSeq"] = "não é número"  # um arquivo feito à mão: a conta segue pelos itens e pela marca
        self.assertEqual(self.store.next_seq("sala"), 42)
        self.store.delete_item(self.items_in("sala")[0]["id"])
        self.assertIsInstance(sala["lastSeq"], int)


class Gerencia(BaseHTTPRequestHandler):
    pedidos, espera = [], 0.0

    def log_message(self, *a):
        pass

    def do_POST(self):
        self.rfile.read(int(self.headers.get("Content-Length") or 0))
        type(self).pedidos.append(self.path)
        time.sleep(type(self).espera)
        dado = json.dumps({"ok": True, "id": "l-1"}).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(dado)))
        self.end_headers()
        self.wfile.write(dado)


class Recebimento(UnitBase):
    def setUp(self):
        super().setUp()
        Gerencia.pedidos, Gerencia.espera = [], 0.0
        self.it = self.items_in("sala")[0]
        self.vend = self.store.sell_item(self.it["id"], 300, None, "Ana")

    def gerencia(self, url=None, ip_url=None):
        if url is None:
            srv = ThreadingHTTPServer(("127.0.0.1", 0), Gerencia)
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            self.addCleanup(lambda: (srv.shutdown(), srv.server_close()))
            url = f"http://127.0.0.1:{srv.server_address[1]}"
        arq = os.path.join(S.DATA_DIR, "gerencia-integracao.json")
        with open(arq, "w", encoding="utf-8") as f:
            json.dump({"url": url, "ip_url": ip_url or "", "chave": "segredo-de-teste", "recebimentos": "/api/integracao/nova"}, f)
        p = mock.patch.object(S, "GERENCIA_ARQ", arq)
        p.start()
        self.addCleanup(p.stop)

    def abridor(self, *efeitos):
        """Um urllib de mentira: cada chamada do open dá o próximo efeito (uma exceção)."""
        chamadas = []

        class Abridor:
            def open(self, req, timeout=None):
                chamadas.append(req.full_url)
                raise efeitos[len(chamadas) - 1]

        p = mock.patch.object(S.urllib.request, "build_opener", lambda *a: Abridor())
        p.start()
        self.addCleanup(p.stop)
        return chamadas

    def test_sem_resposta_depois_de_mandar_nao_manda_de_novo(self):
        self.gerencia("http://gerencia.local", "http://10.0.0.9")
        for erro in (TimeoutError("timed out"), ConnectionResetError(), ValueError("json")):
            with self.subTest(erro=type(erro).__name__):
                chamadas = self.abridor(erro)
                with self.assertRaises(S.ApiError) as cm:
                    S.gerencia_receber(self.vend)
                self.assertEqual(len(chamadas), 1, "o outro endereço lançava a receita de novo")
                self.assertIn("Confira lá", cm.exception.msg)

    def test_sem_conexao_tenta_o_outro_endereco(self):
        self.gerencia("http://gerencia.local", "http://10.0.0.9")
        chamadas = self.abridor(urllib.error.URLError("sem nome"), urllib.error.URLError("recusou"))
        with self.assertRaises(S.ApiError) as cm:
            S.gerencia_receber(self.vend)
        self.assertEqual([c.split("/api")[0] for c in chamadas], ["http://gerencia.local", "http://10.0.0.9"])
        self.assertIn("não respondeu", cm.exception.msg)

    def test_dois_toques_juntos_lancam_uma_vez(self):
        self.gerencia()
        Gerencia.espera = 0.4
        saidas, erros = [], []

        def tocar():
            h = H({})
            try:
                S.r_sold_receber(h, self.it["id"], {})
                saidas.append(h.out)
            except S.ApiError as e:
                erros.append(e)

        ts = [threading.Thread(target=tocar) for _ in range(2)]
        for t in ts:
            t.start()
        for t in ts:
            t.join()
        self.assertEqual(len(Gerencia.pedidos), 1, "a receita entrava duas vezes no GerencIA")
        self.assertEqual((len(saidas), [e.status for e in erros]), (1, [409]))
        self.assertEqual(saidas[0][1]["sold"]["soldReceived"], "gerencia")
        self.assertEqual(saidas[0][1]["rev"], self.store.data["rev"])
        self.assertFalse(self.store.recebendo, "a marca de em andamento sai")
        self.assertEqual(self.store.reserve_receive.__name__, "reserve_receive")
        with self.assertRaises(S.ApiError) as cm:
            self.store.reserve_receive(self.it["id"])
        self.assertEqual(cm.exception.status, 409)
        with self.assertRaises(S.ApiError) as cm:
            self.store.reserve_receive("nao-existe")
        self.assertEqual(cm.exception.status, 404)

    def test_a_falha_tira_a_marca(self):
        self.gerencia("http://gerencia.local")
        self.abridor(TimeoutError())
        with self.assertRaises(S.ApiError):
            S.receber_vendido(self.it["id"])
        self.assertFalse(self.store.recebendo)
        self.assertNotIn("soldReceived", self.store.sold_item(self.it["id"]))

    def test_a_ferramenta_usa_a_mesma_reserva(self):
        self.gerencia()
        self.store.reserve_receive(self.it["id"])
        with self.assertRaises(F.ErroFerramenta) as cm:
            F.chamar(S, "receber_venda", {"id": self.it["id"]}, {"nome": "Ana"}, "Claude")
        self.assertIn("já está indo", str(cm.exception))
        self.store.release_receive(self.it["id"])
        self.assertIn("Recebimento lançado", F.chamar(S, "receber_venda", {"id": self.it["id"]}, {"nome": "Ana"}, "Claude"))
        self.assertEqual(len(Gerencia.pedidos), 1)

    def test_vender_e_receber_com_o_rev(self):
        self.gerencia()
        outro = self.items_in("cozinha")[0]
        h = H({"value": 120, "receber": True})
        S.r_item_sell(h, outro["id"], {})
        out = h.out[1]
        self.assertEqual((out["recebido"], out["rev"]), (True, self.store.data["rev"]))
        h = H({"value": 80})
        S.r_item_sell(h, self.items_in("cozinha")[0]["id"], {})
        self.assertEqual((h.out[1]["recebido"], h.out[1]["rev"]), (False, self.store.data["rev"]))


class Importar(UnitBase):
    def test_ordem_misturada_nao_quebra_e_o_rev_sobe(self):
        d = copy.deepcopy(self.store.data)
        d["rooms"][0]["order"], d["rooms"][1]["order"], d["rooms"][2]["order"] = "2", 3, "x"
        rev = self.store.data["rev"]
        self.store.replace_all(d)
        self.assertEqual([r["order"] for r in self.store.data["rooms"]], list(range(len(d["rooms"]))))
        self.assertGreater(self.store.data["rev"], rev)

    def test_com_erro_ao_gravar_fica_o_de_antes(self):
        antes = self.store.data
        d = copy.deepcopy(antes)
        d["rooms"][0]["name"] = "Outro nome"
        real = S.write_json_atomic

        def cheio(path, obj, *a, **k):  # só o inventário não grava (a lista dos porquês das versões grava)
            if path == S.DATA_FILE:
                raise OSError("disco cheio")
            return real(path, obj, *a, **k)

        with mock.patch.object(S, "write_json_atomic", cheio), self.assertRaises(OSError):
            self.store.replace_all(d)
        self.assertIs(self.store.data, antes, "o arquivo que não gravou não fica na memória")
        self.assertNotEqual(self.store.data["rooms"][0]["name"], "Outro nome")

    def test_arquivo_ruim(self):
        base = self.store.data
        for mexe, parte in ((lambda d: d["rooms"].append(dict(d["rooms"][0])), "dois cômodos"),
                            (lambda d: d["items"].append(dict(d["items"][0])), "dois itens"),
                            (lambda d: d["rooms"][0].update(id=["sala"]), "cômodo sem id"),
                            (lambda d: d["items"][0].update(id={"a": 1}), "item sem id")):
            d = copy.deepcopy(base)
            mexe(d)
            # 1.186.0: a tela diz o texto da família (danificado); o motivo vai para o registro
            with self.subTest(parte=parte), self.assertRaises(S.ApiError) as cm, self.assertLogs("inventario", "WARNING") as logs:
                S.Store.check_inventory(d)
            self.assertIn("danificado", cm.exception.msg)
            self.assertIn(parte, "\n".join(logs.output))
        d = copy.deepcopy(base)
        d["rooms"][0]["photos"], d["items"][0]["photos"], d["rev"] = None, None, "5"
        d = S.Store.check_inventory(d)
        self.assertEqual((d["rooms"][0]["photos"], d["items"][0]["photos"], d["rev"]), ([], [], 0), "photos null era um erro 500")
        d = copy.deepcopy(base)
        velho = d["rooms"][0]["id"]
        d["rooms"][0]["id"] = 7
        for i in d["items"]:
            if i["room"] == velho:
                i["room"] = 7
        self.assertIn(7, [i["room"] for i in S.Store.check_inventory(d)["items"]], "um número de id feito à mão vale")


class Categoria(UnitBase):
    def test_categoria_que_nao_e_texto(self):
        it = self.items_in("sala")[0]
        for fn in (lambda: self.store.create_items([{"room": "sala", "name": "X", "cat": ["outros"]}], "Ana"),
                   lambda: self.store.update_item(it["id"], {"cat": {"id": "outros"}}, "Ana"),
                   lambda: self.store.update_items([{"id": it["id"], "cat": ["outros"]}], "Ana")):
            self.assertApiError(400, fn, msg_part="categoria")
        self.store.settings["consumiveis"] = True
        area = self.store.create_room({"kind": "consumiveis"})
        sab = self.store.create_items([{"room": area["id"], "name": "Sabonete Aurora"}], "Ana")[0]
        self.assertApiError(400, self.store.substitute, sab["id"], {"name": "Outro", "cat": [1]}, "Ana", msg_part="categoria")
        self.assertEqual(self.store.create_items([{"room": "sala", "name": "Y", "cat": None}], "Ana")[0]["cat"], "outros")


class AlterarVarios(UnitBase):
    def setUp(self):
        super().setUp()
        self.store.settings["consumiveis"] = True
        self.cons = self.store.create_room({"kind": "consumiveis"})
        self.bens = self.store.create_room({"kind": "bens"})
        self.carro = self.store.create_items([{"room": self.bens["id"], "name": "Carro Exemplo", "cat": "veiculos",
                                               "warranty": "2030-01-01", "fipe": "005340-6", "fipeYear": 2014}], "Ana")[0]

    def test_no_consumivel_sai_a_garantia_e_a_fipe(self):
        self.assertEqual((self.carro.get("warranty"), self.carro.get("fipe")), ("2030-01-01", "005340-6"))
        it = self.store.update_items([{"id": self.carro["id"], "room": self.cons["id"]}], "Ana")[0]
        for k in ("warranty", "fipe", "fipeYear", "sale"):
            self.assertNotIn(k, it)

    def test_fora_dos_veiculos_sai_a_fipe(self):
        it = self.store.update_items([{"id": self.carro["id"], "cat": "outros"}], "Ana")[0]
        self.assertNotIn("fipe", it)
        self.assertEqual(it.get("warranty"), "2030-01-01", "a garantia de um bem fica")

    def test_fora_dos_consumiveis_sai_o_arquivado(self):
        sab = self.store.create_items([{"room": self.cons["id"], "name": "Sabonete Aurora"}], "Ana")[0]
        self.store.archive_item(sab["id"], True, "Ana")
        it = self.store.update_items([{"id": sab["id"], "room": "sala"}], "Ana")[0]
        self.assertNotIn("archived", it)


class Lotes(UnitBase):
    def test_a_copia_dos_trabalhos(self):
        S.WEB_JOBS["a" * 16] = {"stage": "busy", "kind": "par-lote", "at": time.time()}
        copia = S.web_jobs()
        S.WEB_JOBS.clear()
        self.assertEqual([j for j, _ in copia], ["a" * 16])
        with S.WEB_LOCK:
            self.assertIsNone(S.lote_andando("par-lote"))

    def test_dois_toques_juntos_comecam_um_lote(self):
        self.store.settings.update(consumiveis=True, ai=True)
        area = self.store.create_room({"kind": "consumiveis"})
        self.store.create_items([{"room": area["id"], "name": "Sabonete Aurora"}], "Ana")
        outro = "b" * 16

        def no_meio(*a, **k):  # o outro pedido cria o lote entre a primeira conferência e a criação
            S.WEB_JOBS[outro] = {"stage": "busy", "kind": "par-lote", "at": time.time()}

        with mock.patch.object(S, "AI_MOCK", True), mock.patch.object(S, "web_jobs_cleanup", no_meio), \
                mock.patch.object(S.threading, "Thread") as fio:
            self.assertEqual(S.par_lote_start({}), {"id": outro})
            fio.assert_not_called()
        self.assertEqual([j for j, v in S.WEB_JOBS.items() if v.get("kind") == "par-lote"], [outro])

    def test_o_mesmo_nos_precos_e_nas_novidades(self):
        self.store.settings.update(ai=True, news=True)
        for kind, comeca, body in (("merc-lote", S.merc_lote_start, {}), ("lote", S.news_batch_start, None)):
            S.WEB_JOBS.clear()
            outro = "c" * 16

            def no_meio(*a, _k=kind, **k):
                S.WEB_JOBS[outro] = {"stage": "busy", "kind": _k, "at": time.time()}

            with self.subTest(kind=kind), mock.patch.object(S, "AI_MOCK", True), mock.patch.object(S, "web_jobs_cleanup", no_meio), \
                    mock.patch.object(S.threading, "Thread") as fio:
                try:
                    out = comeca(body) if body is not None else comeca()
                except S.ApiError as e:  # sem nada para pesquisar na casa de teste: o lote nem começa
                    self.assertIn(e.status, (400, 409))
                    continue
                self.assertEqual(out, {"id": outro})
                fio.assert_not_called()


class RevDaPropriaMudanca(UnitBase):
    def test_a_outra_mudanca_espera_a_resposta(self):
        a, b = self.items_in("sala")[:2]
        real = self.store.update_item
        outro = threading.Thread(target=lambda: real(b["id"], {"details": "Mudou no outro aparelho"}, "Beto"))

        def e_no_meio(*args, **kw):
            it = real(*args, **kw)
            outro.start()
            outro.join(0.3)  # sem a trava, a outra mudança entrava aqui e a resposta levava o rev dela
            return it

        h = H({"details": "Mudou aqui"})
        with mock.patch.object(self.store, "update_item", e_no_meio):
            S.r_item_update(h, a["id"], {})
        outro.join()
        self.assertEqual(h.out[1]["rev"], self.store.data["rev"] - 1, "a tela, com o rev do outro, não buscava a mudança dele")

    def test_as_rotas_respondem_com_o_rev(self):
        it = self.items_in("sala")[0]
        casos = [
            (S.r_item_create, ({"room": "sala", "name": "Novo"},), ()),
            (S.r_items_bulk, ({"items": [{"id": it["id"], "zone": "Canto"}]},), ()),
            (S.r_items_batch, ({"items": [{"room": "sala", "name": "Lote"}]},), ()),
            (S.r_room_update, ({"name": "Sala de estar"},), ("sala",)),
            (S.r_room_photo, ({"file": "nao-existe.jpg"},), ("sala",)),
            (S.r_cat_create, ({"name": "Ferramentas"},), ()),
            (S.r_rooms_order, ({"ids": ["cozinha", "sala"]},), ()),
            (S.r_room_create, ({"name": "Garagem"},), ()),
        ]
        for fn, (body,), args in casos:
            h = H(body)
            try:
                fn(h, *args, {})
            except S.ApiError:
                continue
            with self.subTest(fn=fn.__name__):
                self.assertEqual(h.out[1]["rev"], self.store.data["rev"])
        cat = next(c for c in self.store.cats() if c["name"] == "Ferramentas")
        h = H({"name": "Ferramentas da casa"})
        S.r_cat_update(h, cat["id"], {})
        self.assertEqual(h.out[1]["rev"], self.store.data["rev"])
        h = H(None)
        S.r_cat_delete(h, cat["id"], {})
        self.assertEqual(h.out[1]["rev"], self.store.data["rev"])
        novo = self.store.create_items([{"room": "sala", "name": "Para apagar"}], "Ana")[0]
        h = H({})
        S.r_item_delete(h, novo["id"], {})
        self.assertEqual(h.out[1]["rev"], self.store.data["rev"])
        garagem = next(r for r in self.store.data["rooms"] if r["name"] == "Garagem")
        h = H({})
        S.r_room_delete(h, garagem["id"], {})
        self.assertEqual(h.out[1]["rev"], self.store.data["rev"])
        vend = self.store.sell_item(it["id"], 10, None, "Ana")
        for fn in (S.r_sold_restore,):
            h = H({})
            fn(h, vend["id"], {})
            self.assertEqual(h.out[1]["rev"], self.store.data["rev"])
        self.store.sell_item(it["id"], 10, None, "Ana")
        h = H({})
        S.r_sold_delete(h, it["id"], {})
        self.assertEqual(h.out[1]["rev"], self.store.data["rev"])


class RevConsumiveis(UnitBase):
    def test_arquivar_e_substituir_respondem_com_o_rev(self):
        self.store.settings["consumiveis"] = True
        area = self.store.create_room({"kind": "consumiveis"})
        sab = self.store.create_items([{"room": area["id"], "name": "Sabonete Aurora"}], "Ana")[0]
        h = H({"name": "Sabonete Beto"})
        S.r_item_substitute(h, sab["id"], {})
        self.assertEqual((h.out[1]["criado"], h.out[1]["rev"]), (True, self.store.data["rev"]))
        h = H({"on": False})
        S.r_item_archive(h, sab["id"], {})
        self.assertEqual((h.out[1]["item"].get("archived"), h.out[1]["rev"]), (None, self.store.data["rev"]))


class CopiaAntesDeApagar(UnitBase):
    def test_o_relogio_do_disco_atrasado_nao_pula_a_copia(self):
        self.store.last_snapshot = 0
        self.store.create_cat({"name": "Ferramentas"})  # o save faz a cópia automática e grava a mudança
        t = self.store.last_snapshot - 0.01  # o disco marca a gravação com o relógio em passos: parece antes da cópia
        os.utime(S.DATA_FILE, (t, t))
        S.r_erase(H({"confirm": True}), {})
        motivos = S.read_json(os.path.join(S.HISTORY_DIR, S.HISTORY_REASONS)) or {}
        self.assertIn("erase", motivos.values(), "sem a cópia «antes de apagar tudo», a categoria nova se perdia")

    def test_duas_copias_seguidas_sem_mudanca_viram_uma(self):
        self.store.create_cat({"name": "Ferramentas"})
        S.safety_backup("antes-de-importar")
        n = len([f for f in os.listdir(S.HISTORY_DIR) if f.endswith(".json") and f != S.HISTORY_REASONS])
        self.store.replace_all(copy.deepcopy(self.store.data), "import")
        self.assertEqual(len([f for f in os.listdir(S.HISTORY_DIR) if f.endswith(".json") and f != S.HISTORY_REASONS]), n)
