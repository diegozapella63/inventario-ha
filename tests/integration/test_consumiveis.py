"""1.78.0, pelo HTTP: Usar consumíveis e Usar itens da casa (Mais › Configurações › Opções). A área Consumíveis, um
consumível nela, a leitura por IA (simulada), o que os outros apps leem (nunca os consumíveis; sem os itens da casa, só
os bens), o relatório em PDF e a regra de pelo menos um tipo ligado."""
import json
import os
import unittest

from _boot import ServerCase, b64, helpers


class Consumiveis(ServerCase):
    server_kw = {"mock_ai": True}  # a IA simulada do app (a mesma da prévia)

    def chave(self):
        with open(self.app.path("share", "integracao.json"), encoding="utf-8") as f:
            return {"Authorization": f"Bearer {json.load(f)['chave']}"}

    def tearDown(self):
        self.app.ok("PUT", "api/settings", {"itens": True, "bens": True})
        self.app.ok("PUT", "api/settings", {"consumiveis": False})

    def test_vem_desligado_e_a_tela_recebe_as_tres_chaves(self):
        s = self.app.data()["settings"]
        self.assertEqual((s["itens"], s["bens"], s["consumiveis"]), (True, True, False))
        self.assertEqual(self.app.post("api/rooms", {"kind": "consumiveis"})[0], 409)
        self.assertEqual(self.app.request("PUT", "api/settings", {"consumiveis": "sim"})[0], 400)

    def test_area_item_ia_e_fora_dos_outros_apps(self):
        self.app.ok("PUT", "api/settings", {"consumiveis": True})
        st, _, out = self.app.post("api/rooms", {"kind": "consumiveis"})
        self.assertEqual(st, 201)
        con = out["room"]
        self.assertEqual((con["id"], con["code"], con["kind"]), ("consumiveis", "CON", "consumiveis"))
        self.assertEqual(out["rooms"][-1]["id"], "consumiveis", "no fim, depois dos cômodos")
        self.assertEqual(self.app.ok("POST", "api/rooms", {"kind": "consumiveis"})["room"]["id"], "consumiveis", "de novo: a mesma área")

        foto = next(i["photos"][0] for i in self.app.data()["items"] if i.get("photos"))
        lido = self.app.ok("POST", "api/ai/identify", {"file": foto, "mode": "single", "room": "consumiveis", "consumivel": True})["items"][0]
        self.assertEqual((lido["name"], lido["zone"], lido["room"]), ("Pasta térmica", "", ""))
        self.assertIn("entre o processador e o cooler", lido["details"], "o que é e para que serve")
        self.assertEqual((lido["cat"], lido["dur"], lido["value"], lido["qty"]), ("c-manutencao", 365, 0, "1"), "1.82.0: a categoria dos consumíveis e quanto dura")
        comum = self.app.ok("POST", "api/ai/identify", {"file": foto, "mode": "single", "room": "sala"})["items"][0]
        self.assertNotEqual(comum["name"], "Pasta térmica", "sem o aviso, a leitura de um item comum")

        it = self.app.ok("POST", "api/items", {"room": "consumiveis", "name": lido["name"], "details": lido["details"], "qty": "2", "value": 45,
                                                  "cat": lido["cat"], "dur": lido["dur"]})["item"]
        self.assertEqual((it["room"], it["qty"], it["value"], it["cat"], it["dur"]), ("consumiveis", "1", 0, "c-manutencao", 365), "1.82.0: sem quantidade e sem valor")
        # 1.82.0: as categorias dos consumíveis, à parte: criar, e os dados da tela
        st, _, out = self.app.post("api/cats", {"name": "Piscina", "kind": "consumiveis"})
        self.assertEqual((st, out["cat"]), (201, {"id": "c-piscina", "name": "Piscina", "cor": "rosa"}))
        self.assertEqual(out["consCats"], self.app.data()["consCats"])
        self.assertNotIn("c-piscina", [c["id"] for c in self.app.data()["cats"]])
        self.assertEqual(self.app.ok("DELETE", "api/cats/c-piscina")["moved"], 0)

        com = self.app.get("api/integracao/comodos", headers=self.chave())[2]["comodos"]
        self.assertNotIn("consumiveis", [c["id"] for c in com], "o ResolvIA e a CronologIA não veem a área")
        its = self.app.get("api/integracao/itens", headers=self.chave())[2]["itens"]
        self.assertNotIn(it["id"], [i["id"] for i in its], "o GerencIA não soma os consumíveis no patrimônio")
        self.assertEqual(len(its), len(self.app.data()["items"]) - 1, "todos os outros")

        # 1.81.0: os consumíveis à parte, para o EconomIA (a Reposição): o nome, a categoria, a quantidade e para que serve; sem valor
        st, _, out = self.app.get("api/integracao/consumiveis", headers=self.chave())
        self.assertEqual((st, out["ligado"], [c["id"] for c in out["consumiveis"]]), (200, True, [it["id"]]))
        c = out["consumiveis"][0]
        self.assertEqual((c["nome"], c["categoria"], c["duracao_dias"], c["duracao"], c["para_que_serve"] != "", sorted(c)),
                         ("Pasta térmica", "Manutenção e reparos", 365, "1 ano", True, ["categoria", "dura_ate", "duracao", "duracao_dias", "id", "nome", "para_que_serve"]))
        self.assertRegex(c["dura_ate"], r"^\d{4}-\d{2}-\d{2}$", "1.83.0: até quando dura")
        self.assertEqual(self.app.get("api/integracao/consumiveis")[0], 401, "só com a chave")
        # 1.87.0: o Comprei hoje do EconomIA: o Dura até volta a contar de hoje e a duração dita lá vale aqui
        self.assertEqual(self.app.post("api/integracao/consumiveis/comprado", {"nome": "Pasta térmica"})[0], 401, "só com a chave")
        self.app.ok("PUT", f"api/items/{it['id']}", {"dur": 365})
        st, _, r = self.app.post("api/integracao/consumiveis/comprado", {"nome": "  pasta  TERMICA ", "dias": 90}, headers=self.chave())
        self.assertEqual((st, r["id"], r["duracao_dias"], r["duracao"]), (200, it["id"], 90, "3 meses"))
        self.assertRegex(r["dura_ate"], r"^\d{4}-\d{2}-\d{2}$")
        gravado = next(i for i in self.app.data()["items"] if i["id"] == it["id"])
        self.assertEqual((gravado["dur"], gravado["updatedBy"]), (90, "EconomIA"))
        antes = gravado["durAt"]
        import time
        time.sleep(1.1)
        st, _, r = self.app.post("api/integracao/consumiveis/comprado", {"nome": "Pasta térmica"}, headers=self.chave())
        depois = next(i for i in self.app.data()["items"] if i["id"] == it["id"])
        self.assertEqual((st, depois["dur"]), (200, 90), "sem os dias, a mesma duração")
        self.assertNotEqual(depois["durAt"], antes, "comprado de novo: conta de hoje")
        self.assertEqual(self.app.post("api/integracao/consumiveis/comprado", {"nome": "Não existe"}, headers=self.chave())[0], 404)
        self.assertEqual(self.app.post("api/integracao/consumiveis/comprado", {"nome": "Pasta térmica", "dias": 99999}, headers=self.chave())[0], 400)
        self.assertEqual(self.app.post("api/integracao/consumiveis/comprado", {}, headers=self.chave())[0], 404)
        self.assertEqual(self.app.post("api/integracao/consumiveis", {}, headers=self.chave())[0], 404, "só leitura")

        st, hd, pdf = self.app.request("GET", "api/relatorio.pdf")
        self.assertEqual((st, pdf[:5]), (200, b"%PDF-"))
        self.assertNotIn("Pasta t".encode("latin-1"), pdf, "o relatório é do patrimônio: sem os consumíveis")
        self.assertIn("Pasta térmica", self.app.request("GET", "api/export.csv")[2].decode("utf-8-sig"), "a planilha tem tudo")

        self.app.ok("PUT", "api/settings", {"consumiveis": False})
        self.assertIn(it["id"], [i["id"] for i in self.app.data()["items"]], "desligado: continua guardado")
        self.assertEqual(self.app.get("api/integracao/consumiveis", headers=self.chave())[2], {"versao": self.app.get("api/health")[2]["version"], "ligado": False, "consumiveis": []}, "desligado: nenhum para os outros apps")
        self.assertEqual(self.app.post("api/rooms", {"kind": "consumiveis"})[0], 409)

    def test_a_compra_desfeita_no_economia(self):
        """1.225.0: o EconomIA 1.153.0 desfaz a compra de hoje (o item reaberto na lista do Home Assistant): o Dura até volta."""
        self.app.ok("PUT", "api/settings", {"consumiveis": True})
        self.app.ok("POST", "api/rooms", {"kind": "consumiveis"})
        novo = lambda **k: self.app.ok("POST", "api/items", {"room": "consumiveis", "dur": 30, "_restore": True, **k})["item"]["id"]  # noqa: E731
        it = lambda iid: next(i for i in self.app.data()["items"] if i["id"] == iid)  # noqa: E731
        pede = lambda acao, corpo, **k: self.app.post(f"api/integracao/consumiveis/{acao}", corpo, **k)  # noqa: E731
        a, b = novo(name="Sabonete de lavanda", durAt="2026-01-10"), novo(name="Sabonete liq 250ml", durAt="2026-01-10")
        self.addCleanup(lambda: [self.app.request("DELETE", f"api/items/{i}") for i in (a, b)])  # o servidor é da classe
        antes = it(a)
        self.assertEqual(pede("desfazer", {"nome": "Sabonete de lavanda", "dura_ate": "2026-02-09"})[0], 401, "só com a chave")
        # conta de outro dia: nada muda
        st, _, r = pede("desfazer", {"nome": "Sabonete de lavanda", "dura_ate": "2026-02-01"}, headers=self.chave())
        self.assertEqual((st, r["ok"], r["aviso"], it(a)), (200, False, "A duração não conta de hoje: ficou como estava.", antes))
        # comprado hoje e desfeito: como antes, também com outra duração dita na compra (1.226.1: a de antes volta junto)
        for dias in (None, 90):
            with self.subTest(dias=dias):
                pede("comprado", {"nome": "Sabonete de lavanda", **({"dias": dias} if dias else {})}, headers=self.chave())
                self.assertNotEqual(it(a)["durAt"], "2026-01-10")
                st, _, r = pede("desfazer", {"nome": " sabonete de LAVANDA ", "dura_ate": "2026-02-09"}, headers=self.chave())
                self.assertEqual((st, r["ok"], r["dura_ate"], r["versao"]), (200, True, "2026-02-09", self.app.get("api/health")[2]["version"]))
                self.assertEqual((it(a)["durAt"], it(a)["dur"], it(a)["updatedBy"]), ("2026-01-10", 30, "EconomIA"))
        # pelo nome de quem foi juntado com ele
        self.app.ok("POST", "api/items/juntar", {"fica": a, "ids": [a, b]})
        pede("comprado", {"nome": "Sabonete LIQ 250ml"}, headers=self.chave())
        self.assertEqual(pede("desfazer", {"nome": "Sabonete LIQ 250ml", "dura_ate": "2026-03-01"}, headers=self.chave())[2]["dura_ate"], "2026-02-09",
                         "1.226.1: o que havia aqui, e não a data que o EconomIA leu antes")
        # 1.226.0: a validade e o lote da embalagem antiga saem na compra e voltam no desfazer; os da nova, já lidos, ficam
        emb = lambda: tuple(it(a).get(k) for k in ("validade", "lote"))  # noqa: E731
        self.app.ok("PUT", f"api/items/{a}", {"validade": "2026-03-20", "lote": "L20"})
        self.app.ok("POST", "api/items/bulk", {"items": [{"id": a, "validade": "2026-03-20", "lote": "L20", "valAt": "2026-01-10T10:00:00"}]})
        for nova in (None, "2028-01-31"):
            with self.subTest(nova=nova):
                pede("comprado", {"nome": "Sabonete de lavanda"}, headers=self.chave())
                self.assertEqual(emb(), (None, None))
                if nova:
                    self.app.ok("PUT", f"api/items/{a}", {"validade": nova})
                self.assertTrue(pede("desfazer", {"nome": "Sabonete de lavanda", "dura_ate": "2026-03-01"}, headers=self.chave())[2]["ok"])
                self.assertEqual(emb(), (nova, None) if nova else ("2026-03-20", "L20"))
        # o que não dá
        for corpo, status, msg in (({"nome": "Sabonete de lavanda", "dura_ate": "01/03/2026"}, 400, "dura_ate é uma data, como 2026-12-25."), ({"nome": "Sabonete de lavanda"}, 400, "dura_ate é uma data, como 2026-12-25."),
                                   ({"nome": "Sabonete de lavanda", "dura_ate": "2026-02-30"}, 400, "dura_ate é uma data, como 2026-12-25."), ({"nome": "Não existe", "dura_ate": "2026-03-01"}, 404, "Consumível não encontrado.")):
            with self.subTest(corpo=corpo):
                st, _, r = pede("desfazer", corpo, headers=self.chave())
                self.assertEqual((st, r["error"]), (status, msg))
        # sem a duração não há o que contar
        self.app.ok("PUT", f"api/items/{a}", {"dur": 0})
        self.assertFalse(pede("desfazer", {"nome": "Sabonete de lavanda", "dura_ate": "2026-03-01"}, headers=self.chave())[2]["ok"])
        self.app.ok("PUT", "api/settings", {"consumiveis": False})
        self.assertEqual(pede("desfazer", {"nome": "Sabonete de lavanda", "dura_ate": "2026-03-01"}, headers=self.chave())[0], 404, "desligado")

    def test_a_foto_do_consumivel_para_o_economia(self):
        """1.179.2 (o dono, na Reposição do EconomIA: "Se tem a foto você mostra aqui?"): a lista diz `foto: true` e a rota dá
        a miniatura da capa, com a chave, só dos consumíveis. Fotos da casa de teste (ilustradas); nomes inventados."""
        self.app.ok("PUT", "api/settings", {"consumiveis": True})
        self.app.ok("POST", "api/rooms", {"kind": "consumiveis"})
        mini, cheia = helpers.jpeg(), helpers.fixture_photo("sala-1.jpg")
        self.assertNotEqual(mini, cheia)
        foto = self.app.ok("POST", "api/photos", {"full": b64(cheia), "thumb": b64(mini)})["file"]
        com = self.app.ok("POST", "api/items", {"room": "consumiveis", "name": "Sabão Coral", "photos": [foto]})["item"]
        sem = self.app.ok("POST", "api/items", {"room": "consumiveis", "name": "Ração Rex"})["item"]
        self.addCleanup(lambda: [self.app.ok("DELETE", f"api/items/{i['id']}") for i in (com, sem)])  # o servidor é da classe
        lista = {c["nome"]: c for c in self.app.get("api/integracao/consumiveis", headers=self.chave())[2]["consumiveis"]}
        self.assertEqual((lista["Sabão Coral"].get("foto"), "foto" in lista["Ração Rex"]), (True, False), "o foto: true só com foto")
        url = lambda it: f"api/integracao/consumiveis/{it['id']}/foto"
        st, hd, corpo = self.app.get(url(com), headers=self.chave())
        self.assertEqual((st, hd["Content-Type"], corpo), (200, "image/jpeg", mini), "a miniatura, não a foto cheia")
        self.assertEqual(self.app.get(url(com))[0], 401, "só com a chave")
        self.assertEqual(self.app.post(url(com), {}, headers=self.chave())[0], 404, "só leitura")
        self.assertEqual(self.app.get(url(sem), headers=self.chave())[0], 404, "sem foto")
        comum = next(i for i in self.app.data()["items"] if i.get("photos") and i.get("room") != "consumiveis")
        self.assertEqual(self.app.get(url(comum), headers=self.chave())[0], 404, "um item da casa não sai por aqui")
        # sem a miniatura no disco, a foto; uma foto que não é JPEG não vai
        os.remove(self.app.path("data", "thumbs", foto))
        self.assertEqual(self.app.get(url(com), headers=self.chave())[2], cheia)
        helpers.write_file(self.app.path("data", "photos", "imagem.png"), b"\x89PNG" + b"0" * 200)
        self.app.ok("PUT", f"api/items/{com['id']}", {"photos": ["imagem.png"]})
        self.assertEqual(self.app.get(url(com), headers=self.chave())[0], 404)
        self.app.ok("PUT", f"api/items/{com['id']}", {"photos": [foto]})
        self.app.ok("PUT", "api/settings", {"consumiveis": False})
        self.assertEqual(self.app.get(url(com), headers=self.chave())[0], 404, "desligado: nada para os outros apps")

    def test_o_amar_e_o_odiar_do_escolher_a_marca_do_economia(self):
        """1.179.3 (o dono, no Escolher a marca do EconomIA 1.110.0: "Sim", marcar ali o amado e o odiado): POST
        /api/integracao/gostos, com a chave. Marcas inventadas."""
        self.app.ok("PUT", "api/settings", {"consumiveis": True})
        self.app.ok("POST", "api/rooms", {"kind": "consumiveis"})
        url, leite = "api/integracao/gostos", "Leite Integral Vaca Feliz 1 L"
        self.assertEqual(self.app.post(url, {"nome": leite, "gosto": "amei"})[0], 401, "só com a chave")
        st, _, out = self.app.post(url, {"nome": leite, "gosto": "amei"}, headers=self.chave())
        self.assertEqual((st, out["gosto"], out["antes"], out["mudou"]), (200, "amei", {"gosto": ""}, True))
        self.addCleanup(lambda: self.app.post(url, {"nome": leite, "gosto": ""}, headers=self.chave()))  # o servidor é da classe
        self.assertFalse(self.app.post(url, {"nome": leite, "gosto": "amei"}, headers=self.chave())[2]["mudou"], "de novo: nada muda")
        self.assertEqual([(a["nome"], a["by"]) for a in self.app.data()["amados"]], [(leite, "EconomIA")], "a tela vê, pelo EconomIA")
        lido = self.app.get("api/integracao/consumiveis", headers=self.chave())[2]
        self.assertEqual(lido["amados"], [{"tipo": "produto", "nome": leite}])
        st, _, out = self.app.post(url, {"nome": leite, "gosto": "odiei"}, headers=self.chave())
        self.assertEqual((st, out["antes"]["gosto"]), (200, "amei"))
        lido = self.app.get("api/integracao/consumiveis", headers=self.chave())[2]
        self.assertEqual((lido["amados"], lido["odiados"][-1]), ([], {"tipo": "produto", "nome": leite}))
        st, _, out = self.app.post(url, {"nome": leite, "gosto": "talvez"}, headers=self.chave())
        self.assertEqual(st, 400)
        self.assertIn("gosto vale", out["error"])
        self.app.ok("PUT", "api/settings", {"consumiveis": False})
        self.assertEqual(self.app.post(url, {"nome": leite, "gosto": ""}, headers=self.chave())[0], 409, "desligado: nada muda")
        self.app.ok("PUT", "api/settings", {"consumiveis": True})

    def test_o_lapis_dos_gostos(self):
        """1.215.0 (o dono: "faltou o botão editar para eu poider editar um produto amado ou odiado"): PUT /api/amados/<id> e
        /api/odiados/<id>: o mesmo registro, com o nome certo no arquivo da integração. Marcas inventadas."""
        self.app.ok("PUT", "api/settings", {"consumiveis": True})
        self.app.post("api/rooms", {"kind": "consumiveis"})
        a = self.app.ok("POST", "api/amados", {"tipo": "produto", "nome": "Leite Vaca Feliz", "by": "EconomIA"})["amado"]
        self.addCleanup(lambda: self.app.delete(f"api/odiados/{a['id']}"))  # o servidor é da classe
        out = self.app.ok("PUT", f"api/amados/{a['id']}", {"nome": "Leite Vaca Feliz 1 L", "porque": "cremoso"})
        self.assertEqual(out["amado"], {**a, "nome": "Leite Vaca Feliz 1 L", "por": "cremoso"})
        self.assertEqual(self.app.data()["amados"], [out["amado"]], "nada duplica")
        lido = self.app.get("api/integracao/consumiveis", headers=self.chave())[2]
        self.assertEqual(lido["amados"], [{"tipo": "produto", "nome": "Leite Vaca Feliz 1 L", "porque": "cremoso"}])
        foi = self.app.ok("PUT", f"api/amados/{a['id']}", {"lista": "odiados"})["odiado"]
        self.assertEqual(foi, out["amado"], "o id, o quando e o quem não mudam")
        lido = self.app.get("api/integracao/consumiveis", headers=self.chave())[2]
        self.assertEqual((lido["amados"], lido["odiados"][-1]["nome"]), ([], "Leite Vaca Feliz 1 L"))
        st, _, erro = self.app.put(f"api/amados/{a['id']}", {"nome": "X"})
        self.assertEqual((st, erro["error"]), (404, "Esta marca ou produto não está mais nos amados."))
        outro = self.app.ok("POST", "api/odiados", {"tipo": "produto", "nome": "Areia Mimi"})["odiado"]
        self.addCleanup(lambda: self.app.delete(f"api/odiados/{outro['id']}"))
        st, _, erro = self.app.put(f"api/odiados/{outro['id']}", {"nome": "leite vaca feliz 1 l"})
        self.assertEqual((st, erro["error"]), (409, "Leite Vaca Feliz 1 L já está nos odiados."), "com o nome do que já está lá")
        self.assertEqual(self.app.put(f"api/odiados/{outro['id']}", {"nome": ""})[0], 400)

    def test_substituir_pela_mensagem_ou_pela_foto(self):
        """1.161.0: o Substituir lê o produto novo (a IA simulada), sem gravar nada, e o Substituir leva o que ela leu."""
        self.app.ok("PUT", "api/settings", {"consumiveis": True})
        self.app.post("api/rooms", {"kind": "consumiveis"})
        velho = self.app.ok("POST", "api/items", {"room": "consumiveis", "name": "Pasta térmica comum", "dur": 180})["item"]
        lido = self.app.ok("POST", "api/ai/consumivel", {"texto": "Comprei a pasta prateada de 4 g", "antigo": velho["id"]})["item"]
        self.assertEqual((lido["name"], lido["cat"], lido["dur"]), ("Pasta térmica prateada 4 g", "c-manutencao", 365))
        self.assertEqual(self.app.post("api/ai/consumivel", {})[0], 400)
        out = self.app.ok("POST", f"api/items/{velho['id']}/substitute", {"name": lido["name"], "details": lido["details"], "cat": lido["cat"],
                                                                         "dur": lido["dur"], "source": "ia"})
        self.assertEqual((out["novo"]["name"], out["novo"]["source"], out["novo"]["dur"]), ("Pasta térmica prateada 4 g", "ia", 365))
        self.assertTrue(out["antigo"]["archived"])
        self.app.ok("PUT", "api/settings", {"consumiveis": False})
        self.assertEqual(self.app.post("api/ai/consumivel", {"texto": "x"})[0], 409, "desligados")

    def test_sem_os_itens_da_casa(self):
        self.app.ok("POST", "api/rooms", {"kind": "bens"})
        bem = self.app.ok("POST", "api/items", {"room": "bens", "name": "Moto 150", "cat": "veiculos", "value": "9.000"})["item"]
        n0, fora0 = len(self.app.data()["items"]), len(self.app.get("api/integracao/itens", headers=self.chave())[2]["itens"])
        self.assertIs(self.app.ok("PUT", "api/settings", {"itens": False})["itens"], False)
        com = self.app.get("api/integracao/comodos", headers=self.chave())[2]["comodos"]
        self.assertEqual([c["id"] for c in com], ["bens"], "os outros apps ficam só com os Bens")
        its = self.app.get("api/integracao/itens", headers=self.chave())[2]["itens"]
        self.assertEqual([i["id"] for i in its], [bem["id"]])
        self.assertEqual(len(self.app.data()["items"]), n0, "os itens da casa continuam guardados")
        st, _, out = self.app.post("api/rooms", {"name": "Garagem"})
        self.assertEqual(st, 409)
        st, _, pdf = self.app.request("GET", "api/relatorio.pdf")
        self.assertEqual((st, pdf[:5]), (200, b"%PDF-"), "o relatório sai só com os bens")
        self.app.ok("PUT", "api/settings", {"itens": True})
        self.assertEqual(len(self.app.get("api/integracao/itens", headers=self.chave())[2]["itens"]), fora0, "ligado de novo: volta")

    def test_pelo_menos_um_fica_ligado(self):
        self.app.ok("PUT", "api/settings", {"itens": False})
        st, _, out = self.app.request("PUT", "api/settings", {"bens": False})
        self.assertEqual(st, 409)
        self.assertIn("Pelo menos um fica ligado", json.dumps(out, ensure_ascii=False))
        self.assertIs(self.app.data()["settings"]["bens"], True, "nada mudou")
        self.assertEqual(self.app.request("PUT", "api/settings", {"itens": False, "bens": False, "consumiveis": False})[0], 409)
        self.app.ok("PUT", "api/settings", {"bens": False, "consumiveis": True})  # trocar um pelo outro vale
        s = self.app.data()["settings"]
        self.assertEqual((s["itens"], s["bens"], s["consumiveis"]), (False, False, True))


if __name__ == "__main__":
    unittest.main()
