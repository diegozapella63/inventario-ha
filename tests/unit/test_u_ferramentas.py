"""As ferramentas do CorrerIA (ferramentas.py), sem servidor: a lista no formato do contrato, cada leitura (resumo, buscar,
ver) e cada gravação (cadastrar, editar, mover, apagar, novo cômodo) pelas regras do Store, os erros que dizem o que vale,
as zonas e os bens ligados ou não, e a conexão própria do CorrerIA (chave, arquivo em share/inventario, último uso)."""
import json
import os
import re
import stat
import unittest
from unittest import mock

from _boot import UnitBase, server as S

import ferramentas as F

ANA = {"id": "person.ana", "nome": "Ana"}


class Base(UnitBase):
    def chamar(self, nome, args=None, pessoa=ANA, cliente="Claude"):
        return F.chamar(S, nome, args or {}, pessoa, cliente)

    def json(self, nome, args=None):
        return json.loads(self.chamar(nome, args))

    def erro(self, nome, args=None, parte=None):
        with self.assertRaises(F.ErroFerramenta) as cm:
            self.chamar(nome, args)
        if parte:
            self.assertIn(parte, str(cm.exception))
        return str(cm.exception)

    def rev(self):
        return self.store.data["rev"]


class Novidades(Base):
    """1.98.0: inventario_novidades só lê o que o app já conferiu e guardou (não chama a IA nem a internet)."""
    TV = "sal-007"

    def guardar(self, **mais):
        S.write_json_atomic(S.NEWS_FILE, {"itens": {self.TV: {"at": "2026-11-01T10:00:00-03:00", "news": {"produto": "TV", "novidades": [
            {"tipo": "atualizacao", "titulo": "Firmware novo", "resumo": "Corrige a conexão.", "data": "2026-10-20", "fonte": "https://f.exemplo/a", "nova": True},
            {"tipo": "sucessor", "titulo": "Modelo do ano", "resumo": "", "data": "2026-09", "fonte": "https://f.exemplo/b", "boato": True}]}}}, "triagem": {}, **mais})

    def test_le_o_que_esta_guardado(self):
        self.assertEqual(self.json("novidades"), {"total": 0, "itens_conferidos": 0, "novidades": [],
                                                  "aviso": "Nenhum equipamento teve as novidades conferidas ainda (na tela: Mais › Novidades › Conferir)."})
        self.guardar()
        rev = self.rev()
        with mock.patch.object(S, "ai_find_news", side_effect=AssertionError("não chama a IA")):
            r = self.json("novidades")
        item = self.store.item(self.TV)
        sala = next(x["name"] for x in self.store.data["rooms"] if x["id"] == item["room"])
        self.assertEqual((r["total"], r["itens_conferidos"], r["conferido_em"]), (2, 1, "2026-11-01"))
        self.assertEqual(r["novidades"][0], {"item": item["name"], "id": self.TV, "comodo": sala, "tipo": "atualização", "titulo": "Firmware novo",
                                             "resumo": "Corrige a conexão.", "data": "2026-10-20", "fonte": "https://f.exemplo/a", "nova": True})
        self.assertEqual((r["novidades"][1]["tipo"], r["novidades"][1]["boato"], "nova" in r["novidades"][1]), ("modelo novo", True, False))
        self.assertEqual(self.rev(), rev, "é leitura: nada muda")
        self.assertEqual([n["titulo"] for n in self.json("novidades", {"so_novas": True})["novidades"]], ["Firmware novo"])
        self.assertEqual(len(self.json("novidades", {"limite": 1})["novidades"]), 1)
        self.assertEqual(self.json("novidades", {"comodo": sala})["total"], 2)
        outro = next(x["name"] for x in self.store.data["rooms"] if x["id"] != item["room"] and not x.get("kind"))
        self.assertEqual(self.json("novidades", {"comodo": outro})["total"], 0)

    def test_valor_max_zero_acha_os_sem_valor(self):
        """A etapa Itens: Sem valor da ronda do CorrerIA 1.33.0 pede inventario_buscar_itens com valor_max 0."""
        it = self.store.data["items"][0]
        it["value"] = 0
        r = self.json("buscar_itens", {"valor_max": 0})
        self.assertIn(it["id"], [x["id"] for x in r["itens"]])
        self.assertTrue(all(not x.get("valor") for x in r["itens"]))

    def test_sem_foto_acha_os_itens_sem_foto(self):
        """1.99.0: a etapa Itens: Sem foto das rondas do CorrerIA 1.35.0 pede inventario_buscar_itens com sem_foto."""
        com, sem = self.store.data["items"][0], self.store.data["items"][1]
        com["photos"], sem["photos"] = ["a1b2c3d4e5f60718.jpg"], []
        ids = [x["id"] for x in self.json("buscar_itens", {"sem_foto": True, "limite": 200})["itens"]]
        self.assertIn(sem["id"], ids)
        self.assertNotIn(com["id"], ids)
        self.assertIn(com["id"], [x["id"] for x in self.json("buscar_itens", {"sem_foto": False, "limite": 200})["itens"]])
        self.erro("buscar_itens", {"sem_foto": "sim"}, "sem_foto é true ou false")

    def test_as_apagadas_nao_voltam_e_os_erros_dizem_o_que_vale(self):
        self.guardar(apagadas={self.TV: ["https://f.exemplo/a"]})
        self.assertEqual([n["titulo"] for n in self.json("novidades")["novidades"]], ["Modelo do ano"])
        self.erro("novidades", {"limite": 99}, "limite vai de 1 a 30")
        self.erro("novidades", {"so_novas": "sim"}, "so_novas é true ou false")
        self.erro("novidades", {"comodo": "Não existe"})
        self.assertIs(self.json("resumo")["opcoes"]["novidades"], True)
        self.store.settings["news"] = False
        self.erro("novidades", {}, "As Novidades estão desligadas")
        self.assertIs(self.json("resumo")["opcoes"]["novidades"], False)


class Lista(Base):
    def test_formato_do_contrato(self):
        fs = F.lista()
        self.assertTrue(5 <= len(fs) <= 60)
        nomes = [f["nome"] for f in fs]
        self.assertEqual(len(set(nomes)), len(nomes))
        for f in fs:
            with self.subTest(f=f["nome"]):
                self.assertRegex(f["nome"], r"^[a-z0-9_]{1,40}$")
                self.assertEqual(set(f) - {"anexo", "so_com"}, {"nome", "titulo", "descricao", "entrada", "grava", "apaga"})  # 1.92.0: a que recebe a foto leva `anexo`; 1.179.5: `so_com`, o recurso
                self.assertTrue(f["titulo"] and len(f["titulo"]) <= 40)
                self.assertGreater(len(f["descricao"]), 30)
                e = f["entrada"]
                self.assertEqual((e["type"], e["additionalProperties"]), ("object", False))
                self.assertTrue(set(e["required"]) <= set(e["properties"]))
                self.assertIsInstance(f["grava"], bool)
                self.assertIsInstance(f["apaga"], bool)
                json.dumps(e)

    def test_leituras_primeiro_e_so_apagar_item_apaga(self):
        fs = F.lista()
        grava = [f["grava"] for f in fs]
        self.assertEqual(grava, sorted(grava), "primeiro as leituras, depois as gravações")
        self.assertEqual([f["nome"] for f in fs if f["apaga"]], ["apagar_item", "odiar_marca", "editar_comodo", "categoria", "apagar_pesquisa", "apagar_vendido", "tirar_fotos", "apps_novidades", "apps_computador"])
        self.assertEqual([f["nome"] for f in fs if not f["grava"]], ["resumo", "agora", "indicadores", "buscar_itens", "novidades", "ver_item", "anexos", "ler_arquivo", "avaliar", "pareceres", "recursos", "fipe", "preco_mercado", "cotas", "tarefas_do_item", "vendas", "apagados", "amados_e_odiados", "pilhas", "opcoes"])

    def test_nada_de_chaves_senhas_nem_restaurar(self):
        # 1.116.0: o backup e as opções passam pelo CorrerIA (o dono: o que a tela faz, uma ferramenta faz); as chaves, as
        # senhas, o restaurar, o importar e o Começar do zero, não
        texto = json.dumps(F.lista(), ensure_ascii=False).lower()
        for proibido in ("chave", "senha"):
            self.assertNotIn(proibido, texto)
        self.assertFalse({"restaurar", "importar", "comecar_do_zero", "apagar_tudo"} & {f["nome"] for f in F.lista()})
        for f in F.lista():
            props = f["entrada"]["properties"]
            self.assertFalse({"foto", "photos"} & set(props))
            # 1.160.0: «fotos» só num que recebe as fotos da conversa, e só os números delas (nunca o arquivo)
            if "fotos" in props:
                self.assertEqual((f.get("anexo"), props["fotos"]["items"]["type"]), (["image/jpeg"], "integer"))

    def test_instrucoes_dizem_por_onde_comecar_e_o_que_esta_ligado(self):
        t = F.instrucoes(S)
        self.assertIn("inventario_resumo", t)
        self.assertIn("bens", t)
        self.assertNotIn("zonas", t)
        self.store.settings.update(zones=True, bens=False)
        t = F.instrucoes(S)
        self.assertIn("zonas", t)
        self.assertNotIn("os bens", t)

    def test_lista_e_uma_copia(self):
        F.lista()[0]["nome"] = "outro"
        self.assertEqual(F.lista()[0]["nome"], "resumo")


class Argumentos(Base):
    def test_ferramenta_desconhecida(self):
        with self.assertRaises(LookupError) as cm:
            self.chamar("fotos")
        self.assertEqual(str(cm.exception), "Ferramenta desconhecida: fotos.")

    def test_argumento_desconhecido_diz_os_que_valem(self):
        self.erro("ver_item", {"id": "sal-001", "foto": 1}, "Argumento desconhecido: foto. Valem: id.")

    def test_argumentos_que_nao_sao_objeto(self):
        self.erro("ver_item", ["sal-001"], "argumentos precisa ser um objeto")

    def test_sem_argumentos_vale_vazio(self):
        self.assertIn('"total"', F.chamar(S, "resumo", None))

    def test_falta_o_obrigatorio(self):
        self.erro("ver_item", {}, "Falta: id.")
        self.erro("cadastrar_itens", {"comodo": "sala", "itens": []}, "Falta: itens.")


class Resumo(Base):
    def test_totais_comodos_e_categorias(self):
        r = self.json("resumo")
        self.assertEqual((r["total"], r["itens"]), (28795.0, 38))
        self.assertEqual([c["codigo"] for c in r["comodos"]], ["SAL", "COZ", "QUA", "ESC", "LAV", "VAR"])
        self.assertEqual(r["comodos"][1], {"id": "cozinha", "codigo": "COZ", "nome": "Cozinha", "itens": 7, "valor": 5430.0})
        self.assertEqual(len(r["categorias"]), 15, "todas as categorias, também as sem itens (os ids servem no cadastro)")
        self.assertEqual(next(c for c in r["categorias"] if c["id"] == "eletronicos"), {"id": "eletronicos", "nome": "Eletrônicos", "itens": 6, "valor": 10050.0})
        self.assertEqual(r["mais_valiosos"][0]["codigo"], "ESC-001")
        self.assertEqual(len(r["mais_valiosos"]), 10)
        self.assertEqual(len(r["ultimos_cadastrados"]), 10)
        self.assertEqual(r["opcoes"], {"zonas": False, "itens_da_casa": True, "bens": True, "consumiveis": False, "consumiveis_por_comodo": False, "novidades": True,
                                       "garantia": True})  # 1.124.0: Controlar garantia (sem a chave gravada, ligada)
        self.assertNotIn("zonas", r["comodos"][0])
        self.assertEqual(r["bens"]["itens"], 0)

    def test_zonas_so_com_elas_ligadas(self):
        self.store.settings["zones"] = True
        r = self.json("resumo")
        self.assertEqual(r["comodos"][0]["zonas"], ["Sofá", "Parede", "Piso", "Rack", "Estante"])
        self.assertEqual(r["mais_valiosos"][0].get("zona"), "Mesa")

    def test_bens_a_parte_e_desligados_somem(self):
        self.chamar("cadastrar_itens", {"comodo": "Bens", "itens": [{"nome": "Carro de exemplo", "valor": 40000, "categoria": "veiculos"},
                                                                    {"nome": "Barco de exemplo", "valor": 5000}]})
        r = self.json("resumo")
        self.assertEqual(r["total"], 73795.0)
        self.assertEqual(r["dentro_de_casa"], 28795.0)
        self.assertEqual((r["bens"]["codigo"], r["bens"]["itens"], r["bens"]["por_tipo"]), ("BEN", 2, {"Veículos": 40000.0, "Outros": 5000.0}))
        self.assertNotIn("BEN", [c["codigo"] for c in r["comodos"]])
        self.store.settings["bens"] = False
        r = self.json("resumo")
        self.assertEqual((r["total"], r["itens"]), (28795.0, 38))
        self.assertNotIn("bens", r)
        self.assertNotIn("dentro_de_casa", r)

    def test_nao_grava_nada(self):
        antes = self.rev()
        self.chamar("resumo")
        self.assertEqual(self.rev(), antes)


class Buscar(Base):
    def test_texto_sem_acento_e_todas_as_palavras(self):
        r = self.json("buscar_itens", {"texto": "sofa"})
        self.assertEqual([i["id"] for i in r["itens"]], ["sal-001"], "sem zonas, a zona Sofá não conta")
        r = self.json("buscar_itens", {"texto": "MESA trabalho"})
        self.assertEqual([i["id"] for i in r["itens"]], ["esc-004"])
        r = self.json("buscar_itens", {"texto": "mesa madeira"})
        self.assertEqual([i["id"] for i in r["itens"]], ["coz-007", "esc-004"], "os detalhes contam")

    def test_com_zonas_a_zona_conta_e_aparece(self):
        self.store.settings["zones"] = True
        r = self.json("buscar_itens", {"texto": "rack"})
        self.assertEqual(r["encontrados"], 4)
        self.assertTrue(all(i["zona"] == "Rack" for i in r["itens"]))
        r = self.json("buscar_itens", {"zona": "mesa", "comodo": "ESC"})
        self.assertEqual(r["encontrados"], 5)

    def test_zona_com_zonas_desligadas(self):
        self.erro("buscar_itens", {"zona": "Rack"}, "zonas estão desligadas")

    def test_pelo_codigo_comodo_categoria_e_cômodo_na_busca(self):
        self.assertEqual(self.json("buscar_itens", {"texto": "sal-007"})["itens"][0]["nome"], "Smart TV 55 polegadas")
        self.assertEqual(self.json("buscar_itens", {"comodo": "Lavanderia"})["encontrados"], 5)
        self.assertEqual(self.json("buscar_itens", {"comodo": "var"})["encontrados"], 3)
        self.assertEqual(self.json("buscar_itens", {"comodo": "escritorio"})["encontrados"], 5)
        self.assertEqual(self.json("buscar_itens", {"comodo": "sala"})["encontrados"], 12, "um pedaço do nome, se for um só")
        r = self.json("buscar_itens", {"categoria": "Eletrônicos", "ordem": "valor"})
        self.assertEqual((r["encontrados"], r["itens"][0]["id"], r["valor_total"]), (6, "esc-001", 10050.0))
        self.assertEqual(self.json("buscar_itens", {"texto": "cozinha bar"})["encontrados"], 7, "a categoria entra no texto, como na tela")

    def test_faixa_de_valor_ordem_e_limite(self):
        r = self.json("buscar_itens", {"valor_min": 1000, "valor_max": 2000, "ordem": "valor", "limite": 3})
        self.assertEqual((r["encontrados"], r["mostrando"]), (8, 3))
        self.assertEqual([i["valor"] for i in r["itens"]], [1900.0, 1800.0, 1600.0])
        self.assertEqual(r["valor_total"], 11500.0, "a soma de todos os encontrados, não só dos mostrados")
        self.assertEqual(self.json("buscar_itens", {"ordem": "nome", "limite": 1})["itens"][0]["nome"], "Abajur com cúpula clara")
        todos = self.json("buscar_itens")
        self.assertEqual((todos["encontrados"], todos["mostrando"]), (38, 38))
        self.assertEqual(todos["itens"][0]["codigo"], "SAL-001")
        self.assertEqual(todos["itens"][-1]["codigo"], "VAR-003")

    def test_quantidade_so_quando_nao_e_1(self):
        livros = self.json("buscar_itens", {"texto": "livros"})["itens"][0]
        self.assertEqual(livros["quantidade"], "28")
        self.assertNotIn("quantidade", self.json("buscar_itens", {"texto": "geladeira"})["itens"][0])

    def test_recentes_primeiro(self):
        self.chamar("cadastrar_itens", {"comodo": "varanda", "itens": [{"nome": "Rede de descanso"}]})
        self.assertEqual(self.json("buscar_itens", {"ordem": "recentes", "limite": 1})["itens"][0]["nome"], "Rede de descanso")

    def test_erros_dizem_o_que_vale(self):
        msg = self.erro("buscar_itens", {"comodo": "Sótão"})
        self.assertIn("Cômodo não encontrado: Sótão. Os cômodos: Sala de estar (SAL), Cozinha (COZ)", msg)
        self.assertIn("Bens (casa, terreno, carro)", msg)
        self.assertIn("Móveis (moveis)", self.erro("buscar_itens", {"categoria": "Ferramentas"}))
        self.erro("buscar_itens", {"limite": 0}, "limite: de 1 a 200.")
        self.erro("buscar_itens", {"limite": 500}, "limite: de 1 a 200.")
        self.erro("buscar_itens", {"ordem": "preco"}, "ordem: codigo, valor, nome, recentes, acaba ou garantia.")
        self.erro("buscar_itens", {"valor_min": 500, "valor_max": 100}, "valor_max é menor que valor_min.")
        self.erro("buscar_itens", {"valor_min": "muito"}, "Valor inválido")

    def test_bens_sem_area_ainda_nao_acha_nada(self):
        self.assertEqual(self.json("buscar_itens", {"comodo": "Bens"})["encontrados"], 0)
        self.assertIsNone(self.store.bens_room(), "buscar não cria a área")

    def test_bens_desligados_ficam_de_fora(self):
        self.chamar("cadastrar_itens", {"comodo": "Bens", "itens": [{"nome": "Carro de exemplo", "valor": 40000}]})
        self.store.settings["bens"] = False
        self.assertEqual(self.json("buscar_itens", {"texto": "carro"})["encontrados"], 0)
        self.erro("buscar_itens", {"comodo": "Bens"}, "Os bens estão desligados")


class Ver(Base):
    def test_tudo_do_item(self):
        r = self.json("ver_item", {"id": "coz-004"})
        self.assertEqual(r["codigo"], "COZ-004")
        self.assertEqual(r["comodo"], {"id": "cozinha", "codigo": "COZ", "nome": "Cozinha"})
        self.assertEqual(r["categoria"], {"id": "cozinha", "nome": "Cozinha e bar"})
        self.assertEqual((r["valor"], r["quantidade"], r["fotos"], r["valor_desde"]), (2600.0, "1", 1, "2026-10-06"))
        self.assertEqual(r["detalhes"], "Duas portas, cerca de 450 L.")
        self.assertNotIn("zona", r)
        self.assertNotIn("alterado", r)
        self.assertNotIn("valor_de_cada", r)

    def test_pelo_codigo_ou_id_sem_diferenca_de_maiusculas(self):
        for v in ("SAL-012", "sal-012", "Sal-012", " SAL-012 "):
            with self.subTest(v=v):
                self.assertEqual(self.json("ver_item", {"id": v})["id"], "sal-012")

    def test_valor_de_cada_unidade(self):
        self.assertEqual(self.json("ver_item", {"id": "sal-012"})["valor_de_cada"], 20.0)

    def test_zona_com_zonas_e_quem_alterou(self):
        self.store.settings["zones"] = True
        self.chamar("editar_item", {"id": "sal-001", "valor": 1500}, cliente="Gemini")
        r = self.json("ver_item", {"id": "sal-001"})
        self.assertEqual(r["zona"], "Sofá")
        self.assertEqual(r["alterado"]["por"], "Ana")

    def test_item_que_nao_existe(self):
        self.erro("ver_item", {"id": "XYZ-999"}, "Item não encontrado: XYZ-999. Busque o id com inventario_buscar_itens.")


class Cadastrar(Base):
    def test_cadastra_com_o_proximo_codigo_quem_e_a_origem(self):
        antes = self.rev()
        txt = self.chamar("cadastrar_itens", {"comodo": "SAL", "itens": [{"nome": "Abajur de mesa", "valor": 120, "categoria": "decoração"},
                                                                         {"nome": "Vaso de vidro", "valor": "1.200,50", "quantidade": 2}]})
        self.assertEqual(self.rev(), antes + 1, "o lote grava uma vez só")
        a, v = self.item("sal-013"), self.item("sal-014")
        self.assertEqual((a["name"], a["cat"], a["value"], a["source"], a["createdBy"]), ("Abajur de mesa", "decoracao", 120, "correria", "Ana"))
        self.assertEqual((v["value"], v["qty"], v["cat"], v["zone"]), (1200.5, "2", "outros", ""))
        self.assertTrue(a["valueAt"])
        self.assertIn("Cadastrados 2 itens em Sala de estar: Abajur de mesa (SAL-013, Sala de estar, R$ 120, id sal-013)", txt)
        self.assertIn("Total: R$ 1.320,50.", txt)

    def test_um_item_so(self):
        txt = self.chamar("cadastrar_itens", {"comodo": "varanda", "itens": [{"nome": "Rede", "valor": 80, "detalhes": "Algodão cru\nlistrada",
                                                                             "observacao": "Lavar à mão"}]})
        it = self.item("var-004")
        self.assertEqual((it["details"], it["flag"]), ("Algodão cru\nlistrada", "Lavar à mão"))
        self.assertTrue(txt.startswith("Cadastrado em Varanda: Rede (VAR-004"))

    def test_quem_e_o_cliente_sem_pessoa(self):
        self.chamar("cadastrar_itens", {"comodo": "varanda", "itens": [{"nome": "Rede"}]}, pessoa=None, cliente="WhatsApp")
        self.assertEqual(self.item("var-004")["createdBy"], "WhatsApp")

    def test_quantidade_numero(self):
        self.chamar("cadastrar_itens", {"comodo": "varanda", "itens": [{"nome": "Cadeira", "quantidade": 4.0}, {"nome": "Banco", "quantidade": 2}]})
        self.assertEqual((self.item("var-004")["qty"], self.item("var-005")["qty"]), ("4", "2"))

    def test_lote_com_um_item_ruim_nao_grava_nada(self):
        antes = (self.rev(), len(self.store.data["items"]))
        self.erro("cadastrar_itens", {"comodo": "sala", "itens": [{"nome": "Bom"}, {"nome": "Ruim", "valor": "caro"}]}, "Item 2: Valor inválido")
        self.erro("cadastrar_itens", {"comodo": "sala", "itens": [{"nome": "Bom"}, {"nome": ""}]}, "Item 2: Preencha o campo nome.")
        self.erro("cadastrar_itens", {"comodo": "sala", "itens": [{"nome": "Bom", "foto": "a.jpg"}]}, "Item 1: campo desconhecido: foto")
        self.erro("cadastrar_itens", {"comodo": "sala", "itens": ["Abajur"]}, "Item 1: mande um objeto")
        self.erro("cadastrar_itens", {"comodo": "sala", "itens": [{"nome": "N" * 201}]}, "passou do limite de 200")
        self.assertEqual((self.rev(), len(self.store.data["items"])), antes)

    def test_limite_do_lote(self):
        self.erro("cadastrar_itens", {"comodo": "sala", "itens": [{"nome": f"Item {n}"} for n in range(31)]}, "No máximo 30")
        self.erro("cadastrar_itens", {"comodo": "sala", "itens": "Abajur"}, "Mande os itens numa lista")

    def test_zona_so_com_zonas_ligadas(self):
        self.erro("cadastrar_itens", {"comodo": "sala", "zona": "Rack", "itens": [{"nome": "Roteador"}]}, "As zonas estão desligadas")
        self.erro("cadastrar_itens", {"comodo": "sala", "itens": [{"nome": "Roteador", "zona": "Rack"}]}, "Item 1: As zonas estão desligadas")
        self.store.settings["zones"] = True
        self.chamar("cadastrar_itens", {"comodo": "sala", "zona": "Rack", "itens": [{"nome": "Roteador"}, {"nome": "Quadro", "zona": "Parede"}]})
        self.assertEqual((self.item("sal-013")["zone"], self.item("sal-014")["zone"]), ("Rack", "Parede"))

    def test_o_primeiro_bem_cria_a_area_bens(self):
        txt = self.chamar("cadastrar_itens", {"comodo": "Bens", "itens": [{"nome": "Apartamento de exemplo", "valor": 300000, "categoria": "Imóveis"}]})
        area = self.store.bens_room()
        self.assertEqual((area["code"], area["kind"]), ("BEN", "bens"))
        it = self.item("ben-001")
        self.assertEqual((it["room"], it["cat"], it["zone"]), (area["id"], "imoveis", ""))
        self.assertIn("Cadastrado em Bens: Apartamento de exemplo (BEN-001", txt)
        self.chamar("cadastrar_itens", {"comodo": "bens", "itens": [{"nome": "Carro de exemplo"}]})
        self.assertEqual(len([r for r in self.store.data["rooms"] if r.get("kind") == "bens"]), 1, "a mesma área")

    def test_bem_sem_zona_e_bens_desligados(self):
        self.store.settings["zones"] = True
        self.erro("cadastrar_itens", {"comodo": "Bens", "zona": "Garagem", "itens": [{"nome": "Carro"}]}, "Um bem não tem zona")
        self.assertIsNone(self.store.bens_room(), "nada criado antes de conferir")
        self.store.settings["bens"] = False
        self.erro("cadastrar_itens", {"comodo": "Bens", "itens": [{"nome": "Carro"}]}, "Os bens estão desligados")

    def test_avisa_de_um_item_igual_no_comodo(self):
        txt = self.chamar("cadastrar_itens", {"comodo": "sala", "itens": [{"nome": "smart tv 55 polegadas"}]})
        self.assertIn("Atenção: já havia Smart TV 55 polegadas (SAL-007, id sal-007) em Sala de estar.", txt)
        self.assertIsNotNone(self.item("sal-013"), "cadastra mesmo assim: pode ser outra igual")

    def test_versao_automatica_antes_de_gravar(self):
        self.assertEqual(self.store.history_list(details=False), [])
        self.chamar("cadastrar_itens", {"comodo": "sala", "itens": [{"nome": "Abajur"}]})
        self.assertEqual(len(self.store.history_list(details=False)), 1, "como na tela: a cópia de antes da mudança")


class Editar(Base):
    def test_valor_novo_muda_a_data_do_valor(self):
        with mock.patch.object(S, "now_iso", return_value="2026-11-15T10:00:00-03:00"):
            txt = self.chamar("editar_item", {"id": "SAL-001", "valor": 1500})
        it = self.item("sal-001")
        self.assertEqual((it["value"], it["valueAt"], it["updatedBy"]), (1500, "2026-11-15T10:00:00-03:00", "Ana"))
        self.assertEqual(txt, "Alterado: Sofá de 3 lugares cinza-azulado (SAL-001, Sala de estar, R$ 1.500, id sal-001). valor: R$ 1.800 → R$ 1.500.")

    def test_so_o_nome_nao_muda_a_data_do_valor(self):
        self.chamar("editar_item", {"id": "sal-001", "nome": "Sofá azul", "categoria": "Decoração e arte", "quantidade": 2})
        it = self.item("sal-001")
        self.assertEqual((it["name"], it["cat"], it["qty"]), ("Sofá azul", "decoracao", "2"))
        self.assertNotIn("valueAt", it)

    def test_textos_e_apagar_com_vazio(self):
        self.chamar("editar_item", {"id": "sal-001", "observacao": "Comprado em promoção", "detalhes": "Linho"})
        self.assertEqual((self.item("sal-001")["flag"], self.item("sal-001")["details"]), ("Comprado em promoção", "Linho"))
        txt = self.chamar("editar_item", {"id": "sal-001", "observacao": "", "detalhes": ""})
        self.assertEqual((self.item("sal-001")["flag"], self.item("sal-001")["details"]), (None, ""))
        self.assertIn('observação: "Comprado em promoção" → (vazio)', txt)

    def test_nada_mudou_nao_grava(self):
        antes = (self.rev(), self.item("sal-001")["updatedAt"])
        txt = self.chamar("editar_item", {"id": "sal-001", "valor": 1800.0, "nome": "Sofá de 3 lugares cinza-azulado", "categoria": "moveis"})
        self.assertTrue(txt.startswith("Nada mudou"))
        self.assertEqual((self.rev(), self.item("sal-001")["updatedAt"]), antes)

    def test_erros(self):
        self.erro("editar_item", {"id": "sal-001"}, "Diga o que muda")
        self.erro("editar_item", {"id": "sal-001", "valor": "abc"}, "Valor inválido")
        self.erro("editar_item", {"id": "sal-001", "valor": None}, "mande 0")
        self.erro("editar_item", {"id": "sal-001", "valor": -5}, "Valor fora do intervalo")
        self.erro("editar_item", {"id": "sal-001", "nome": ""}, "Preencha o campo nome.")
        self.erro("editar_item", {"id": "sal-001", "categoria": ""}, "mande Outros")
        self.erro("editar_item", {"id": "sal-001", "zona": "Rack"}, "As zonas estão desligadas")
        self.erro("editar_item", {"id": "sal-001", "valor": True}, "Valor inválido")
        self.erro("editar_item", {"id": "nada", "valor": 1}, "Item não encontrado")

    def test_zona_com_zonas_ligadas(self):
        self.store.settings["zones"] = True
        self.chamar("editar_item", {"id": "sal-001", "zona": "Janela"})
        self.assertEqual(self.item("sal-001")["zone"], "Janela")


class Mover(Base):
    def test_outro_comodo_codigo_novo_mesmo_id_sem_zona(self):
        txt = self.chamar("mover_itens", {"ids": ["sal-009", "SAL-010"], "comodo": "Escritório"})
        a, b = self.item("sal-009"), self.item("sal-010")
        self.assertEqual((a["room"], self.store.tag(a), a["zone"]), ("escritorio", "ESC-006", ""))
        self.assertEqual(self.store.tag(b), "ESC-007")
        self.assertIn("Movidos 2 itens para Escritório: Soundbar (SAL-009 → ESC-006, id sal-009)", txt)
        self.chamar("cadastrar_itens", {"comodo": "sala", "itens": [{"nome": "Abajur"}]})
        self.assertEqual(self.store.tag(self.store.data["items"][-1]), "SAL-013", "o número que saiu não volta (o ResolvIA liga pelo id)")

    def test_um_id_em_texto_e_repetidos_uma_vez(self):
        txt = self.chamar("mover_itens", {"ids": "sal-009", "comodo": "esc"})
        self.assertIn("Movido para Escritório", txt)
        txt = self.chamar("mover_itens", {"ids": ["sal-010", "SAL-010", "sal-010"], "comodo": "esc"})
        self.assertIn("Movido para Escritório: Caixa de som de estante (SAL-010 → ESC-007", txt)

    def test_ja_estava_la(self):
        antes = self.rev()
        txt = self.chamar("mover_itens", {"ids": ["sal-001"], "comodo": "sala"})
        self.assertTrue(txt.startswith("Já estava lá: Sofá"))
        self.assertEqual(self.rev(), antes)

    def test_zona_no_mesmo_ou_em_outro_comodo(self):
        self.store.settings["zones"] = True
        self.chamar("mover_itens", {"ids": ["sal-001"], "comodo": "sala", "zona": "Janela"})
        self.assertEqual((self.item("sal-001")["zone"], self.store.tag(self.item("sal-001"))), ("Janela", "SAL-001"))
        self.chamar("mover_itens", {"ids": ["sal-001"], "comodo": "quarto"})
        self.assertEqual(self.item("sal-001")["zone"], "", "num cômodo novo, sem dizer a zona, ela sai")
        self.chamar("mover_itens", {"ids": ["sal-002"], "comodo": "quarto", "zona": "Cama"})
        self.assertEqual(self.item("sal-002")["zone"], "Cama")

    def test_um_id_ruim_nao_move_nenhum(self):
        antes = self.rev()
        self.erro("mover_itens", {"ids": ["sal-001", "nada"], "comodo": "quarto"}, "Item não encontrado: nada")
        self.assertEqual((self.rev(), self.item("sal-001")["room"]), (antes, "sala"))
        self.erro("mover_itens", {"ids": ["sal-001"], "comodo": "Sótão"}, "Cômodo não encontrado")
        self.erro("mover_itens", {"ids": [f"x{n}" for n in range(61)], "comodo": "sala"}, "No máximo 60")
        self.erro("mover_itens", {"ids": ["sal-001"], "comodo": "sala", "zona": "Rack"}, "As zonas estão desligadas")

    def test_para_bens_cria_a_area(self):
        self.chamar("mover_itens", {"ids": ["var-002"], "comodo": "Bens"})
        self.assertEqual(self.store.tag(self.item("var-002")), "BEN-001")


class Apagar(Base):
    def test_apaga_e_diz_como_devolver(self):
        antes = self.rev()
        txt = self.chamar("apagar_item", {"id": "QUA-004"})
        self.assertIsNone(self.item("qua-004"))
        self.assertEqual(self.rev(), antes + 1)
        self.assertEqual(txt, "Apagado: Abajur com cúpula clara (QUA-004, Quarto, quantidade 2, R$ 180, id qua-004). "
                              "Por 30 dias, inventario_trazer_de_volta com o id qua-004 devolve com tudo.")  # 1.224.0

    def test_item_que_nao_existe(self):
        self.erro("apagar_item", {"id": "qua-099"}, "Item não encontrado")


class NovoComodo(Base):
    def test_codigo_como_a_tela_sugere(self):
        txt = self.chamar("novo_comodo", {"nome": "Garagem"})
        r = self.store.room("garagem")
        self.assertEqual((r["name"], r["code"]), ("Garagem", "GAR"))
        self.assertEqual(txt, "Cômodo criado: Garagem, código GAR. Os itens vão ser GAR-001, GAR-002… id garagem")

    def test_codigo_dado_e_codigo_ja_usado(self):
        self.chamar("novo_comodo", {"nome": "Área de serviço", "codigo": "as"})
        self.assertEqual(self.store.room("area-de-servico")["code"], "AS")
        txt = self.chamar("novo_comodo", {"nome": "Sala de jantar", "codigo": "SAL"})
        self.assertIn("código SAL2 (SAL já era de outro cômodo)", txt)

    def test_erros(self):
        self.erro("novo_comodo", {"nome": "cozinha"}, "Já existe o cômodo Cozinha (COZ, id cozinha).")
        self.erro("novo_comodo", {"nome": "Bens"}, "Bens é a área do que fica fora de casa")
        self.erro("novo_comodo", {"nome": "Sótão", "codigo": "!!"}, "de 1 a 4 letras ou números")
        self.erro("novo_comodo", {"nome": "Sótão", "codigo": "SOTAO"}, "passou do limite de 4")
        self.erro("novo_comodo", {"nome": "N" * 61}, "passou do limite de 60")


class ConexaoCorreria(UnitBase):
    def ler(self, c):
        with open(c.arq_share, encoding="utf-8") as f:
            return json.load(f)

    def test_desligado_de_inicio(self):
        self.assertFalse(S.correria_enabled())
        self.assertIsNone(S.correria_uso())

    def test_chave_e_arquivo_proprios(self):
        c = S.correria_conexao()
        self.assertEqual(c.arq_chave, os.path.join(S.DATA_DIR, "correria.key"))
        self.assertEqual(c.arq_share, os.path.join(S.SHARE_DIR, "correria.json"))
        self.assertNotEqual(c.chave(), S.Conexao().chave(), "a chave do CorrerIA não abre o resto (nem o contrário)")
        if os.name != "nt":  # o Windows não guarda o 600
            self.assertEqual(stat.S_IMODE(os.stat(c.arq_chave).st_mode), 0o600)

    def test_ligado_grava_o_arquivo_do_contrato(self):
        c = S.correria_conexao()
        with mock.patch.object(c, "endereco", return_value=("http://inventaria-teste:8099", "172.30.33.5")):
            c.publicar(True)
        info = self.ler(c)
        # 1.139.0: os novos (o Adicionar pelo CorrerIA); o tela só depois de a tela ser aberta pelo Home Assistant
        self.assertEqual(set(info), {"app", "nome", "assunto", "url", "ip_url", "chave", "versao", "ferramentas", "gravado_em", "novos", "recursos"})
        self.assertEqual((info["app"], info["nome"], info["ferramentas"], info["versao"]), ("inventario", "InventarIA", "/api/integracao/ferramentas", S.VERSION))
        self.assertRegex(info["app"], r"^[a-z0-9]+$")
        self.assertEqual((info["url"], info["ip_url"], info["chave"]), ("http://inventaria-teste:8099", f"http://172.30.33.5:{S.PORT}", c.chave()))
        self.assertNotIn("rota", info, "só o GerencIA conversa pelo WhatsApp")
        if os.name != "nt":  # o Windows não guarda o 600
            self.assertEqual(stat.S_IMODE(os.stat(c.arq_share).st_mode), 0o600)
        self.assertFalse(os.path.exists(c.arq_share + ".tmp"), "grava num temporário e troca de nome")

    def test_desligado_apaga_o_arquivo(self):
        c = S.correria_conexao()
        c.publicar(True)
        c.publicar(False)
        self.assertFalse(os.path.exists(c.arq_share))
        c.publicar(False)  # já sem arquivo: nada acontece

    def test_publicar_segue_a_opcao(self):
        S.correria_publicar()
        self.assertFalse(os.path.exists(S.CORRERIA.arq_share))
        self.store.settings["correria"] = True
        S.correria_publicar()
        self.assertTrue(os.path.exists(S.CORRERIA.arq_share))

    def test_integracao_json_continua_igual(self):
        c = S.Conexao()
        c.publicar()
        self.assertEqual((self.ler(c)["app"], self.ler(c)["nome"]), ("inventario", "InventarIA"), "o ResolvIA e o GerencIA leem este arquivo (não olham o app)")
        self.assertNotIn("ferramentas", self.ler(c))

    def test_autorizado_sem_marcar_nao_guarda_o_ultimo(self):
        c = S.correria_conexao()
        self.assertTrue(c.autorizado({"Authorization": f"Bearer {c.chave()}", "X-App": "CorrerIA"}, marcar=False))
        self.assertIsNone(c.ultimo)

    def test_ultimo_uso_vem_do_arquivo(self):
        with open(os.path.join(S.DATA_DIR, "correria_uso.json"), "w", encoding="utf-8") as f:
            json.dump({"app": "Claude", "em": "2026-11-08T09:41:00-03:00", "nome": "resumo"}, f)
        self.assertEqual(S.correria_uso()["app"], "Claude")
        with open(os.path.join(S.DATA_DIR, "correria_uso.json"), "w", encoding="utf-8") as f:
            f.write("{quebrado")
        self.assertIsNone(S.correria_uso())


class Origem(UnitBase):
    def test_origem_correria_na_tela(self):
        with open(os.path.join(os.path.dirname(S.__file__), "web", "app.js"), encoding="utf-8") as f:
            js = f.read()
        self.assertTrue(re.search(r'correria: "Pelo CorrerIA"', js), "a ficha diz de onde veio o item")


if __name__ == "__main__":
    unittest.main()


class ValorDeHoje(Base):
    """1.75.0: com o Valor de hoje ligado (a depreciação do GerencIA), as ferramentas dão os valores da tela: o resumo, a
    busca (as somas e os filtros) e o item, com o valor gravado ao lado (o que o editar muda)."""

    def setUp(self):
        super().setUp()
        import tempfile
        arq = os.path.join(tempfile.mkdtemp(prefix="inv-ger-"), "integracao.json")
        with open(arq, "w", encoding="utf-8") as f:
            json.dump({"depreciacao": {"eletronicos": 20, "moveis": 10}}, f)
        p = mock.patch.object(S, "GERENCIA_ARQ", arq)
        p.start()
        self.addCleanup(p.stop)
        S._ger.update(mtime=None, taxas=None)
        self.addCleanup(lambda: S._ger.update(mtime=None, taxas=None))
        self.store.settings["deprec"] = True
        self.addCleanup(lambda: self.store.settings.pop("deprec", None))
        self.taxas = S.gerencia_taxas()

    def hoje(self, its):
        return round(sum(S.item_hoje(i, self.taxas) for i in its), 2)  # como a tela: soma e só depois arredonda

    def test_resumo_com_os_valores_de_hoje(self):
        r = self.json("resumo")
        sala = [i for i in self.store.data["items"] if i["room"] == "sala"]
        c = next(c for c in r["comodos"] if c["id"] == "sala")
        gravado = round(sum(float(i["value"]) for i in sala), 2)
        self.assertEqual(c["valor"], round(sum(S.item_hoje(i, self.taxas) for i in sala), 2))
        self.assertLess(c["valor"], gravado, "a casa de teste tem valores antigos: o de hoje é menor")
        self.assertIn("de hoje", r["valores"])
        top = r["mais_valiosos"][0]
        self.assertIn("valor_gravado", top)
        self.assertLess(top["valor"], top["valor_gravado"])
        self.assertIn("valor_gravado é o que a pessoa informou", F.instrucoes(S))

    def test_buscar_e_ver_com_os_valores_de_hoje(self):
        b = self.json("buscar_itens", {"comodo": "sala", "limite": 50})
        sala = [i for i in self.store.data["items"] if i["room"] == "sala"]
        self.assertEqual(b["valor_total"], round(sum(S.item_hoje(i, self.taxas) for i in sala), 2))
        v = self.json("ver_item", {"id": "sal-007"})
        it = self.store.item("sal-007")
        self.assertEqual((v["valor"], v["valor_gravado"]), (round(S.item_hoje(it, self.taxas), 2), float(it["value"])))

    def test_desligado_o_valor_gravado(self):
        self.store.settings["deprec"] = False
        v = self.json("ver_item", {"id": "sal-007"})
        self.assertEqual(v["valor"], float(self.store.item("sal-007")["value"]))
        self.assertNotIn("valor_gravado", v)
        self.assertNotIn("valores", self.json("resumo"))
        self.assertNotIn("valor_gravado", F.instrucoes(S))


class Novas1101(Base):
    """1.101.0 (o dono: "todas"): o Comprei de um consumível, renomear e apagar um cômodo e as categorias (com a cor)."""

    def test_comprei_recomeca_o_dura_ate(self):
        self.store.settings["consumiveis"] = True
        self.chamar("cadastrar_itens", {"comodo": "Consumíveis", "itens": [{"nome": "Filtro de água", "duracao_dias": 180}, {"nome": "Pilhas"}]})
        it = next(i for i in self.store.data["items"] if i["name"] == "Filtro de água")
        it["durAt"] = "2026-01-01T10:00:00-03:00"
        txt = self.chamar("comprei", {"id": it["id"]})
        self.assertRegex(txt, r"^Comprei anotado: Filtro de água dura 6 meses, até \d\d/\d\d/\d{4}\.$")
        self.assertNotEqual(self.store.item(it["id"])["durAt"], "2026-01-01T10:00:00-03:00", "conta de hoje")
        self.assertIn("1 ano", self.chamar("comprei", {"id": it["id"], "duracao_dias": 365}))
        pilhas = next(i for i in self.store.data["items"] if i["name"] == "Pilhas")
        self.erro("comprei", {"id": pilhas["id"]}, "não tem duração estimada")
        casa = next(i for i in self.store.data["items"] if not (self.store.room(i["room"]) or {}).get("kind"))
        self.erro("comprei", {"id": casa["id"]}, "não é um consumível")

    def test_renomear_mudar_o_codigo_e_apagar_comodo(self):
        self.assertEqual(self.chamar("editar_comodo", {"comodo": "Cozinha", "nome": "Cozinha americana"}), "Cômodo mudado: nome Cozinha → Cozinha americana.")
        txt = self.chamar("editar_comodo", {"comodo": "cozinha americana", "codigo": "CA"})
        self.assertIn("código COZ → CA (os itens viram CA-001…)", txt)
        self.erro("editar_comodo", {"comodo": "CA"}, "Diga o que muda")
        self.erro("editar_comodo", {"comodo": "CA", "nome": "sala de estar"}, "Já existe o cômodo sala de estar")
        self.erro("editar_comodo", {"comodo": "CA", "apagar": True}, "mova (inventario_mover_itens) ou apague antes")
        self.chamar("novo_comodo", {"nome": "Sótão"})
        self.assertEqual(self.chamar("editar_comodo", {"comodo": "Sótão", "apagar": True}), "Cômodo apagado: Sótão. Por 30 dias, inventario_trazer_de_volta com o id sotao devolve com tudo.")
        self.assertIsNone(self.store.room("sotao"))

    def test_categorias_com_cor(self):
        txt = self.chamar("categoria", {"acao": "nova", "nome": "Ferramentas", "cor": "turquesa"})
        self.assertTrue(txt.startswith("Categoria criada: Ferramentas (turquesa)."), txt)
        self.assertEqual(self.chamar("categoria", {"acao": "mudar", "nome": "ferramentas", "novo_nome": "Oficina", "cor": "azul"}), "Categoria mudada: Ferramentas → Oficina (azul).")
        self.assertEqual(self.chamar("categoria", {"acao": "mudar", "nome": "Eletrônicos", "cor": "indigo"}), "Categoria mudada: Eletrônicos (indigo).", "a fixa muda a cor")
        self.erro("categoria", {"acao": "mudar", "nome": "Eletrônicos", "novo_nome": "Aparelhos"}, "Não dá para renomear")
        self.erro("categoria", {"acao": "mudar", "nome": "Oficina"}, "novo_nome e/ou cor")
        self.erro("categoria", {"acao": "apagar", "nome": "Outros"}, "não pode ser apagada")
        self.assertEqual(self.chamar("categoria", {"acao": "apagar", "nome": "Oficina"}), "Categoria apagada: Oficina.")
        self.erro("categoria", {"acao": "nova", "nome": "Piscina", "consumiveis": True}, "consumíveis estão desligados")
        self.store.settings["consumiveis"] = True
        self.assertIn("Categoria dos consumíveis criada: Piscina", self.chamar("categoria", {"acao": "nova", "nome": "Piscina", "consumiveis": True}))


class Novas1112(Base):
    """1.112.0 (o dono, às ferramentas que faltavam para o CorrerIA: "pode seguir neles"): alterar_itens (o Alterar do
    Buscar › Selecionar) e conferir_novidades (o Conferir novidades, em segundo plano)."""

    def test_alterar_itens_muda_a_categoria_de_varios(self):
        casa = [i for i in self.store.data["items"] if not (self.store.room(i["room"]) or {}).get("kind")][:3]
        cat = next(c for c in self.store.cats() if c["id"] not in ("outros", casa[0].get("cat")))
        txt = self.chamar("alterar_itens", {"ids": [casa[0]["id"], self.store.tag(casa[1]), casa[0]["id"]], "categoria": cat["name"]})
        self.assertEqual(txt, f"2 itens alterados (categoria {cat['name']}).")
        self.assertEqual([self.store.item(i["id"])["cat"] for i in casa[:2]], [cat["id"]] * 2)
        self.assertNotEqual(self.store.item(casa[2]["id"]).get("cat"), None)
        self.erro("alterar_itens", {"ids": [casa[0]["id"]]}, "Diga o que muda")
        self.erro("alterar_itens", {"ids": []}, "Falta: ids")
        self.erro("alterar_itens", {"ids": "x", "categoria": "Outros"}, "uma lista")
        self.erro("alterar_itens", {"ids": [casa[0]["id"]], "usado_em": "Sala"}, "só dos consumíveis")
        self.erro("alterar_itens", {"ids": [casa[0]["id"]], "categoria": "Não existe"}, "ategoria")
        # os consumíveis: a categoria deles e os cômodos onde são usados; os dois lados juntos, não
        self.store.settings["consumiveis"] = True
        self.store.settings["cons_comodo"] = True
        self.chamar("cadastrar_itens", {"comodo": "Consumíveis", "itens": [{"nome": "Sabão Exemplo"}, {"nome": "Esponja Exemplo"}]})
        cons = [i for i in self.store.data["items"] if self.store.is_cons(i["room"])]
        sala = next(r for r in self.store.data["rooms"] if not r.get("kind"))
        txt = self.chamar("alterar_itens", {"ids": [c["id"] for c in cons], "usado_em": sala["name"]})
        self.assertEqual(txt, f"2 itens alterados (usados em {sala['name']}).")
        self.assertEqual([self.store.item(c["id"])["usedIn"] for c in cons], [[sala["id"]]] * 2)
        self.assertIn("sem cômodo de uso", self.chamar("alterar_itens", {"ids": [cons[0]["id"]], "usado_em": ""}))
        self.erro("alterar_itens", {"ids": [cons[0]["id"], casa[0]["id"]], "categoria": "Outros"}, "um lado só")

    def test_conferir_novidades_comeca_em_segundo_plano(self):
        self.assertTrue(F.POR_NOME["conferir_novidades"]["grava"], "gasta a IA: espera o sim")
        self.store.settings["news"] = False
        self.erro("conferir_novidades", {}, "Novidades estão desligadas")  # 1.179.5: a mesma frase do novidades
        self.store.settings["news"] = True
        with mock.patch.object(S, "news_batch_start", return_value={"id": "x"}) as lote, mock.patch.object(S, "news_job_start", return_value={"id": "y"}) as um:
            self.assertTrue(self.json("conferir_novidades")["comecou"])
            lote.assert_called_once_with(so="itens")
            r = self.json("conferir_novidades", {"id": "sal-007"})
            self.assertEqual(r["item"], self.store.item("sal-007")["name"])
            um.assert_called_once_with({"item": "sal-007"})
            S.WEB_JOBS["z" * 16] = {"kind": "lote", "stage": "busy"}
            self.addCleanup(S.WEB_JOBS.pop, "z" * 16, None)
            self.erro("conferir_novidades", {}, "andando")
        self.store.settings["ai"] = False
        self.erro("conferir_novidades", {}, "IA do InventarIA está desligada")


class Novas1113(Base):
    """1.113.0 (o dono: "foi boa a ideia do garantia, pode seguir também"; "pode seguir em todas"): a Garantia até pelas
    ferramentas e as Tarefas no ResolvIA de um item."""

    def casa(self):
        return next(i for i in self.store.data["items"] if not (self.store.room(i["room"]) or {}).get("kind"))

    def test_1_124_garantia_desligada(self):
        """1.124.0 (o dono: "Criar na tela de config a opção de controlar garantia"): desligada, a garantia some do que a IA lê,
        não se grava nem se procura por ela, e a data gravada fica guardada."""
        sala = next(r for r in self.store.data["rooms"] if not r.get("kind"))
        self.chamar("cadastrar_itens", {"comodo": sala["name"], "itens": [{"nome": "Lavadora Exemplo", "garantia_ate": "2026-12-01"}]})
        lav = next(i for i in self.store.data["items"] if i["name"] == "Lavadora Exemplo")
        self.assertTrue(self.json("resumo", {})["opcoes"]["garantia"], "uma casa que já usava: ligada")
        self.store.settings["garantia"] = False
        try:
            self.assertNotIn("garantia_ate", self.json("ver_item", {"id": lav["id"]}))
            self.erro("editar_item", {"id": lav["id"], "garantia_ate": "2027-01-01"}, "garantia está desligada")
            self.erro("buscar_itens", {"garantia_em_dias": 60}, "garantia está desligada")
            self.erro("buscar_itens", {"ordem": "garantia"}, "garantia está desligada")
            self.store.update_item(lav["id"], {"name": "Lavadora Exemplo", "warranty": ""}, "Ana")
            self.assertEqual(self.store.item(lav["id"])["warranty"], "2026-12-01", "desligada, a data gravada fica")
            self.assertFalse(self.json("resumo", {})["opcoes"]["garantia"])
        finally:
            self.store.settings.pop("garantia", None)
        self.assertEqual(self.json("ver_item", {"id": lav["id"]})["garantia_ate"], "2026-12-01", "ligada de novo, volta")

    def test_garantia_ate_ao_cadastrar_editar_ver_e_buscar(self):
        sala = next(r for r in self.store.data["rooms"] if not r.get("kind"))
        self.chamar("cadastrar_itens", {"comodo": sala["name"], "itens": [{"nome": "Lavadora Exemplo", "valor": 2000, "garantia_ate": "2026-12-01"},
                                                                          {"nome": "Forno Exemplo", "garantia_ate": "15/01/2027"}]})
        lav = next(i for i in self.store.data["items"] if i["name"] == "Lavadora Exemplo")
        forno = next(i for i in self.store.data["items"] if i["name"] == "Forno Exemplo")
        self.assertEqual((lav["warranty"], forno["warranty"]), ("2026-12-01", "2027-01-15"))
        v = self.json("ver_item", {"id": lav["id"]})
        self.assertEqual((v["garantia_ate"], v["garantia"]), ("2026-12-01", "faltam 27 dias"))
        r = self.json("buscar_itens", {"garantia_em_dias": 60})
        self.assertEqual([(i["nome"], i["garantia_dias"]) for i in r["itens"]], [("Lavadora Exemplo", 27)])
        self.assertEqual([i["nome"] for i in self.json("buscar_itens", {"garantia_em_dias": 365})["itens"]], ["Lavadora Exemplo", "Forno Exemplo"], "a que acaba antes primeiro")
        self.chamar("editar_item", {"id": lav["id"], "garantia_ate": "2026-11-04"})
        self.assertEqual(self.json("ver_item", {"id": lav["id"]})["garantia"], "acaba hoje")
        self.chamar("editar_item", {"id": lav["id"], "garantia_ate": "2026-10-01"})
        self.assertEqual(self.json("ver_item", {"id": lav["id"]})["garantia"], "acabou")
        self.assertEqual(self.json("buscar_itens", {"garantia_em_dias": 0})["itens"], [], "a que já acabou não entra")
        self.chamar("editar_item", {"id": lav["id"], "garantia_ate": ""})
        self.assertNotIn("warranty", self.store.item(lav["id"]))
        self.assertNotIn("garantia_ate", self.json("ver_item", {"id": lav["id"]}))
        self.erro("editar_item", {"id": lav["id"], "garantia_ate": "amanhã"}, "garantia_ate: uma data")
        self.erro("editar_item", {"id": lav["id"], "garantia_ate": "1990-01-01"}, "2000 a 2100")
        self.erro("buscar_itens", {"garantia_em_dias": -1}, "de 0 a 3650")
        self.erro("buscar_itens", {"ordem": "x"}, "garantia")
        # um consumível não tem garantia
        self.store.settings["consumiveis"] = True
        self.erro("cadastrar_itens", {"comodo": "Consumíveis", "itens": [{"nome": "Sabão Exemplo", "garantia_ate": "2027-01-01"}]}, "consumível não tem garantia")
        self.chamar("cadastrar_itens", {"comodo": "Consumíveis", "itens": [{"nome": "Sabão Exemplo"}]})
        sab = next(i for i in self.store.data["items"] if i["name"] == "Sabão Exemplo")
        self.erro("editar_item", {"id": sab["id"], "garantia_ate": "2027-01-01"}, "consumível não tem garantia")
        # levado para os consumíveis, a garantia sai
        self.chamar("mover_itens", {"ids": [forno["id"]], "comodo": "Consumíveis"})
        self.store.update_item(forno["id"], {"name": "Forno Exemplo"}, "Ana")
        self.assertNotIn("warranty", self.store.item(forno["id"]))

    def test_o_store_guarda_e_tira_a_garantia(self):
        it = self.casa()
        self.assertEqual(self.store.update_item(it["id"], {"warranty": "31/12/2027"}, "Ana")["warranty"], "2027-12-31")
        self.assertEqual(S.warranty_days(self.store.item(it["id"])), 422)
        self.assertNotIn("warranty", self.store.update_item(it["id"], {"warranty": ""}, "Ana"))
        self.assertIsNone(S.warranty_days({"warranty": "x"}))
        with self.assertRaises(S.ApiError):
            self.store.update_item(it["id"], {"warranty": "31/02/2027"}, "Ana")

    def test_tarefas_do_item_e_criar(self):
        it = self.casa()
        self.erro("tarefas_do_item", {"id": it["id"]}, "Ligue Usar equipamentos no ResolvIA")
        listas = [{"id": "todo.casa", "nome": "Casa", "prazo": True}, {"id": "todo.mercado", "nome": "Lista de compras", "prazo": False}]
        feitas = []

        def nova(body, user=None):
            feitas.append((body, user))
            if body["tarefa"] == "Falha":
                raise S.ApiError(400, "Essa lista não aceita prazo.")
            return {"ok": True, "tarefa": body["tarefa"], "lista": body["lista"], "nome_lista": "Casa", "ligada": not body["tarefa"].startswith("Solta"), "ja_existia": body["tarefa"] == "Velha",
                    **({"prazo_depois": True} if body["tarefa"] == "Solta com prazo" else {})}
        with mock.patch.object(S, "resolvia_on", lambda: True), mock.patch.object(S, "resolvia_listas", lambda *a: listas), mock.patch.object(S, "resolvia_nova", nova), \
                mock.patch.object(S, "resolvia_tarefas", lambda iid: [{"lista": "todo.casa", "nome_lista": "Casa", "tarefa": "Trocar o filtro", "prazo": "2026-11-20", "iguais": 2},
                                                                      {"lista": "todo.casa", "nome_lista": "Casa", "tarefa": "Limpar", "prazo": ""}]):
            r = self.json("tarefas_do_item", {"id": self.store.tag(it)})
            self.assertEqual(r["tarefas"], [{"tarefa": "Trocar o filtro", "lista": "Casa", "prazo": "2026-11-20", "iguais": 2}, {"tarefa": "Limpar", "lista": "Casa"}])
            self.assertEqual(r["listas"][0], {"id": "todo.casa", "nome": "Casa", "aceita_prazo": True})
            txt = self.chamar("criar_tarefa_do_item", {"id": it["id"], "tarefa": "Revisar", "lista": "casa", "prazo": "2026-12-01"})
            self.assertEqual(txt, f"Tarefa criada em Casa: Revisar, para 01/12/2026, ligada a {it['name']}.")
            self.assertEqual(feitas[-1][0], {"item": it["id"], "lista": "todo.casa", "tarefa": "Revisar", "prazo": "2026-12-01"})
            self.assertTrue(self.chamar("criar_tarefa_do_item", {"id": it["id"], "tarefa": "Velha", "lista": "todo.casa"}).startswith("A tarefa já existia em Casa: Velha, ligada"))
            self.assertEqual(self.chamar("criar_tarefa_do_item", {"id": it["id"], "tarefa": "Solta", "lista": "Casa"}),
                             f"Tarefa criada em Casa: Solta. O ResolvIA não respondeu: a ligação com {it['name']} vai depois.")
            self.assertEqual(self.chamar("criar_tarefa_do_item", {"id": it["id"], "tarefa": "Solta com prazo", "lista": "Casa", "prazo": "2026-12-01"}),
                             f"Tarefa criada em Casa: Solta com prazo, para 01/12/2026. O ResolvIA não respondeu: a ligação com {it['name']} e o prazo vão depois.")
            self.erro("criar_tarefa_do_item", {"id": it["id"], "tarefa": "x"}, "Diga a lista. As listas do ResolvIA: Casa, Lista de compras.")
            self.erro("criar_tarefa_do_item", {"id": it["id"], "tarefa": "x", "lista": "Jardim"}, "Lista não encontrada")
            self.erro("criar_tarefa_do_item", {"id": it["id"], "tarefa": "Falha", "lista": "Casa"}, "não aceita prazo")
            listas.pop()
            self.assertIn("Tarefa criada em Casa: Só uma", self.chamar("criar_tarefa_do_item", {"id": it["id"], "tarefa": "Só uma"}))
            self.store.settings["consumiveis"] = True
            self.chamar("cadastrar_itens", {"comodo": "Consumíveis", "itens": [{"nome": "Sabão Exemplo"}]})
            sab = next(i for i in self.store.data["items"] if i["name"] == "Sabão Exemplo")
            self.erro("tarefas_do_item", {"id": sab["id"]}, "consumível não tem tarefas")
        self.assertTrue(F.POR_NOME["criar_tarefa_do_item"]["grava"])
        self.assertFalse(F.POR_NOME["tarefas_do_item"]["grava"])

    def test_1_156_concluir_tarefa_do_item(self):
        # o ✓ das Tarefas no ResolvIA da ficha: pelo nome (exato, depois o pedaço) e, com duas iguais, pela lista
        it = self.casa()
        ts = [{"lista": "todo.casa", "nome_lista": "Casa", "tarefa": "Trocar o filtro", "prazo": "", "uid": "a"},
              {"lista": "todo.casa", "nome_lista": "Casa", "tarefa": "Limpar", "prazo": ""},
              {"lista": "todo.mercado", "nome_lista": "Mercado", "tarefa": "Limpar", "prazo": ""}]
        feitas = []

        def concluir(body, user=None):
            feitas.append((body, user))
            t = next(x for x in ts if x["lista"] == body["lista"] and x["tarefa"] == body["tarefa"])
            return {"ok": True, "tarefa": t["tarefa"], "nome_lista": t["nome_lista"]}
        with mock.patch.object(S, "resolvia_on", lambda: True), mock.patch.object(S, "resolvia_tarefas", lambda iid: ts), \
                mock.patch.object(S, "resolvia_concluir", concluir):
            self.assertEqual(self.chamar("concluir_tarefa_do_item", {"id": it["id"], "tarefa": "filtro"}), f"Tarefa concluída em Casa: Trocar o filtro ({it['name']}).")
            self.assertEqual(feitas[-1][0], {"item": it["id"], "lista": "todo.casa", "uid": "a", "tarefa": "Trocar o filtro"})
            self.erro("concluir_tarefa_do_item", {"id": it["id"], "tarefa": "limpar"}, "Diga a lista. As tarefas abertas do item: Trocar o filtro (Casa); Limpar (Casa); Limpar (Mercado).")
            self.chamar("concluir_tarefa_do_item", {"id": it["id"], "tarefa": "Limpar", "lista": "mercado"})
            self.assertEqual(feitas[-1][0], {"item": it["id"], "lista": "todo.mercado", "uid": "", "tarefa": "Limpar"})
            self.erro("concluir_tarefa_do_item", {"id": it["id"], "tarefa": "Varrer"}, "Tarefa não encontrada")
        self.assertTrue(F.POR_NOME["concluir_tarefa_do_item"]["grava"])
