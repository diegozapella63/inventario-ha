"""1.225.0, IN-R43 (num roubo ou incêndio, a seguradora pede a lista com a foto, o valor e a nota): o Relatório para o seguro
(seguro.py): só os itens a partir de um valor, do mais caro para o mais barato, a loja e o dia da compra (o que a leitura de uma
nota e o Ler com a IA escrevem), o total, as notas em imagem no fim, uma por página, e o arquivo gravado aos poucos, com uma
imagem de cada vez na memória. No servidor: a cópia menor de cada nota (o tmp), os anexos que são nota e a data do valor com a
hora. Lojas, marcas e notas inventadas."""
import errno
import io
import json
import os
import re
import shutil
import tempfile
import tracemalloc
import unittest
import zlib
from datetime import datetime
from unittest import mock

from _boot import UnitBase, helpers, server as S

import ferramentas as F
import pdf
import relatorio
import seguro

AGORA = datetime(2026, 12, 25, 21, 30)
FOTOS = os.path.join(helpers.FIXTURE, "thumbs")
with open(os.path.join(helpers.FIXTURE, "inventario.json"), encoding="utf-8") as _f:
    CASA = json.load(_f)
SALAS = {r["id"]: r for r in CASA["rooms"]}


# o que está nos detalhes, a data do valor, e a loja e o dia da compra que saem daí. A tela faz a mesma conta (o compraDe do
# app.js): o tests/e2e/e2e_seguro.py lê esta lista
COMPRAS = [
    ("Nota fiscal · EAN 7891000100103 · Loja Exemplo · 12/03/2025", "", "Loja Exemplo", "12/03/2025"),
    ("Nota fiscal · Loja Exemplo · 13/03/2025", "", "Loja Exemplo", "13/03/2025"),  # sem o código de barras
    ("Nota fiscal · Casa · e Lar · 14/03/2025", "", "Casa · e Lar", "14/03/2025"),  # um ponto no nome da loja
    ("Nota fiscal · Loja Exemplo", "", "Loja Exemplo", ""),
    ("Nota fiscal · EAN 7891000100103 · 15/03/2025", "", "", "15/03/2025"),
    ("Azul, 3 lugares.\nNota fiscal · Loja Exemplo · 16/03/2025\nPé de madeira.", "", "Loja Exemplo", "16/03/2025"),
    ("Nota fiscal · Estabelecimento · 17/03/2025", "", "", "17/03/2025"),  # a nota que não diz de quem é
    ("Porta à direita.\nLoja: Eletro Modelo", "2025-11-20", "Eletro Modelo", "20/11/2025"),  # o Ler com a IA de um anexo
    ("Loja: Eletro Modelo", "", "Eletro Modelo", ""),  # o valor digitado leva a hora em que foi digitado: não é o dia da compra
    ("Cupom fiscal · EAN 7891000100103 · Loja Exemplo · 18/03/2025", "", "Loja Exemplo", "18/03/2025"),  # os nomes de antes da 1.216.0
    ("NF-e · Loja Exemplo · 19/03/2025", "", "Loja Exemplo", "19/03/2025"),
    ("Comprei sem nota fiscal na viagem", "", "", ""),
    ("Nota fiscal", "", "", ""),
    ("", "2024-02-29", "", "29/02/2024"),
]


def jpg(larg, alt, peso=0, marca=0):
    """Um JPG de mentira, com as medidas no cabeçalho e o peso pedido (o pdf.py só lê as medidas)."""
    cab = b"\xff\xd8\xff\xc0\x00\x11\x08" + alt.to_bytes(2, "big") + larg.to_bytes(2, "big") + b"\x03" + b"\x00" * 12
    return cab + marca.to_bytes(4, "big") + b"\x00" * max(0, peso - len(cab) - 4)


def onde(it):
    return f"{SALAS[it['room']]['code']}-{it['seq']:03d}", SALAS[it["room"]]["name"]


def anexo(nome, letra, tipo="image/jpeg"):
    return {"file": letra * 24 + (".pdf" if tipo == "application/pdf" else ".jpg"), "nome": nome, "tipo": tipo, "tam": 1, "em": ""}


def item(nome, valor, **mais):
    return {"id": f"x-{nome}", "name": nome, "value": valor, "qty": "1", "room": "sala", "seq": 1, "details": "", "photos": [], "createdAt": "2026-10-02T09:15:00-03:00", **mais}


def objetos(raw):
    """O PDF pela tabela dele (o xref): {número: (o cabeçalho, o conteúdo)}. Um endereço que não aponta para o objeto certo ou um
    tamanho errado falham aqui: é o que um leitor de PDF confere."""
    comeco = int(re.search(rb"startxref\n(\d+)\n%%EOF\n\Z", raw)[1])
    cab = re.match(rb"xref\n0 (\d+)\n", raw[comeco:comeco + 40])
    tabela, total, out = raw[comeco + cab.end():], int(cab[1]), {}
    assert tabela[:20] == b"0000000000 65535 f \n", tabela[:20]
    for n in range(1, total):
        linha = tabela[n * 20:n * 20 + 20]
        assert re.fullmatch(rb"\d{10} 00000 n \n", linha), (n, linha)
        pos, abre = int(linha[:10]), b"%d 0 obj\n" % n
        assert raw[pos:pos + len(abre)] == abre, (n, raw[pos:pos + 20])
        pos += len(abre)
        corpo = raw[pos:pos + 4096]
        m = re.match(rb"([^\n]*/Length (\d+)[^\n]*)\nstream\n", corpo)
        if m:
            fim = pos + m.end() + int(m[2])
            assert raw[fim:fim + 18] == b"\nendstream\nendobj\n", (n, raw[fim:fim + 18])
            out[n] = (m[1].decode("latin-1"), raw[pos + m.end():fim])
        else:
            out[n] = (corpo[:corpo.index(b"\nendobj\n")].decode("latin-1"), None)
    assert re.match(rb"trailer\n<< /Size %d /Root 1 0 R" % total, tabela[total * 20:]), tabela[total * 20:][:60]
    return out


def paginas(raw):
    """Os comandos de cada página, na ordem do documento."""
    o = objetos(raw)
    assert o[1][0] == "<< /Type /Catalog /Pages 2 0 R >>"
    filhas = [int(n) for n in re.findall(r"(\d+) 0 R", re.search(r"/Kids \[(.*?)\]", o[2][0])[1])]
    assert f"/Count {len(filhas)} " in o[2][0]
    return [zlib.decompress(o[int(re.search(r"/Contents (\d+) 0 R", o[n][0])[1])][1]).decode("latin-1") for n in filhas]


class Compra(unittest.TestCase):
    """A loja e o dia da compra: não são campos do item. Só aparecem quando o app sabe, pelo que uma leitura escreveu."""

    def test_o_que_cada_leitura_escreve(self):
        for detalhes, dia_do_valor, loja, dia in COMPRAS:
            em = f"{dia_do_valor}T00:00:00-03:00" if dia_do_valor else "2026-10-02T09:15:00-03:00"
            self.assertEqual(seguro.compra({"details": detalhes, "valueAt": em}), (loja, dia), detalhes)

    def test_sem_nada(self):
        self.assertEqual(seguro.compra({}), ("", ""))
        self.assertEqual(seguro.compra({"details": None, "valueAt": None}), ("", ""))


class Dados(unittest.TestCase):
    def test_a_partir_de_do_mais_caro_para_o_mais_barato(self):
        d = seguro.dados(CASA["items"], onde, 500, agora=AGORA)
        valores = [i["valor"] for i in d["itens"]]
        self.assertEqual((len(valores), min(valores), valores[0]), (16, 520, 3800))
        self.assertEqual(valores, sorted(valores, reverse=True))
        iguais = [i["onde"] for i in d["itens"] if i["valor"] == 650]
        self.assertEqual(iguais, sorted(iguais), "com o mesmo valor, pelo código")
        self.assertEqual((d["total"], d["numeros"]), (23330, [("Total", "R$ 23.330"), ("Itens", "16")]))
        self.assertEqual(d["linha"], "Para o seguro · a partir de R$ 500 · 25/12/2026 às 21:30")
        self.assertEqual(seguro.nome_arquivo(d), "inventario-seguro-2026-12-25.pdf")
        self.assertEqual(len(seguro.dados(CASA["items"], onde, 3800, agora=AGORA)["itens"]), 1, "o valor exato entra")
        nada = seguro.dados(CASA["items"], onde, 5000, agora=AGORA)
        self.assertEqual((nada["itens"], nada["total"], nada["vazio"]), ([], 0, "Nenhum item a partir de R$ 5.000."))
        self.assertEqual(seguro.dados([item("Sem valor", None), item("Zero", 0)], onde, 1, agora=AGORA)["itens"], [])

    def test_so_o_que_o_item_tem(self):
        cheio, vazio = item("Notebook", 3800, brand="Marca Exemplo", model="NB-14", qty="2 UN", details="Nota fiscal · Loja Exemplo · 12/03/2025"), item("Mesa", 900, seq=2)
        a, b = seguro.dados([vazio, cheio], onde, 500, agora=AGORA)["itens"]
        self.assertEqual((a["nome"], a["onde"]), ("Notebook", "SAL-001 · Sala de estar"))
        self.assertEqual(a["pares"], [("Marca", "Marca Exemplo"), ("Modelo", "NB-14"), ("Comprado em", "12/03/2025"), ("Loja", "Loja Exemplo"), ("Quantidade", relatorio.qtd("2 UN"))])
        self.assertEqual((b["pares"], b["notas"], b["era"], b["foto"], b["ilustra"]), ([], [], "", None, ""), "a quantidade 1 não aparece")

    def test_as_notas(self):
        its = [item("TV", 2000, notas=[anexo("nota.jpg", "a"), anexo("garantia estendida.pdf", "b", "application/pdf")]), item("Sofá", 3000, seq=2, notas=[anexo("cupom.png", "c")])]
        d = seguro.dados(its, onde, 500, notas=lambda i: i["notas"], agora=AGORA)
        self.assertEqual([i["notas"] for i in d["itens"]], [["cupom.png"], ["nota.jpg", "garantia estendida.pdf"]], "o nome de todas")
        self.assertEqual([(n["titulo"], n["sub"]) for n in d["imagens"]], [("Sofá", "SAL-002 · cupom.png"), ("TV", "SAL-001 · nota.jpg")], "no fim, só as em imagem, na ordem dos itens")

    def test_o_valor_de_hoje(self):
        """Com a depreciação do GerencIA, o valor é o de hoje, e o gravado fica ao lado, com a data dele."""
        hoje, igual = item("TV", 1600, valueAt="2025-03-12T00:00:00-03:00"), item("Anel", 1000, seq=2)
        d = seguro.dados([hoje, igual], onde, 500, agora=AGORA, cheio={hoje["id"]: 2000, igual["id"]: 1000})
        self.assertEqual([i["era"] for i in d["itens"]], ["R$ 2.000 em 12/03/2025", ""])
        self.assertIn(" · valor de hoje · ", d["linha"])
        sem_data = seguro.dados([item("TV", 1600)], onde, 500, agora=AGORA, cheio={"x-TV": 2000})
        self.assertEqual(sem_data["itens"][0]["era"], "R$ 2.000 em 02/10/2026", "sem a data do valor, a do cadastro")
        self.assertEqual(seguro.dados([item("TV", 499.99)], onde, 500, agora=AGORA, cheio={"x-TV": 700})["itens"], [], "conta o de hoje")

    def test_a_foto_da_internet_diz_de_onde_e(self):
        d = seguro.dados([item("TV", 900, photos=["f1.jpg", "f2.jpg"], photoSrc={"f1.jpg": "https://loja.exemplo/tv"})], onde, 500, agora=AGORA, site=lambda u: "loja.exemplo" if u else "")
        self.assertEqual((d["itens"][0]["foto"], d["itens"][0]["ilustra"]), ("f1.jpg", "loja.exemplo"))


class Linhas(unittest.TestCase):
    def test_a_palavra_maior_que_a_linha_e_partida(self):
        nome = "nota-fiscal-geladeira-duplex-" + "x" * 60 + ".pdf"
        partes = seguro.linhas(nome, 120, 9.5)
        self.assertGreater(len(partes), 2)
        self.assertEqual("".join(partes), nome, "nada se perde")
        self.assertTrue(all(pdf.largura(t, 9.5) <= 120 for t in partes))
        self.assertEqual(seguro.linhas("WW", 1, 9.5), ["W", "W"], "nem uma letra cabe: uma por linha, sem ficar rodando")
        self.assertEqual(seguro.linhas("Sofá de três lugares", 400, 9.5), ["Sofá de três lugares"])

    def test_o_que_passa_das_linhas_ganha_reticencias(self):
        partes = seguro.linhas("Mesa de jantar de madeira com seis cadeiras estofadas e o vidro por cima", 90, 12, True, 3)
        self.assertEqual(len(partes), 3)
        self.assertTrue(partes[-1].endswith("…"), partes)
        self.assertTrue(all(pdf.largura(t, 12, True) <= 90 for t in partes))


class Arquivo(unittest.TestCase):
    """O PDF gravado aos poucos: a tabela dos objetos certa, as páginas, as imagens uma vez só, o total com o último item."""

    def setUp(self):
        self.pasta = tempfile.mkdtemp(prefix="inv-seg-")
        self.addCleanup(shutil.rmtree, self.pasta, True)

    def arq(self, nome, dado):
        p = os.path.join(self.pasta, nome)
        with open(p, "wb") as f:
            f.write(dado)
        return p

    def pdf(self, itens, minimo=500, foto=lambda n: os.path.join(FOTOS, n), nota=lambda a: None, **kw):
        d = seguro.dados(itens, onde, minimo, agora=AGORA, notas=lambda i: i.get("anexos") or [], **kw)
        f = io.BytesIO()
        seguro.gravar(f, d, "#f5c400", "#7a5c00", foto, nota)
        return f.getvalue()

    def test_a_casa_inteira(self):
        raw = self.pdf(CASA["items"])
        ps = paginas(raw)
        self.assertGreater(len(ps), 2)
        for t in ("(Para o seguro \xb7 a partir de R$ 500 \xb7 25/12/2026 \xe0s 21:30)", "(R$ 23.330)", "(Notebook 14 polegadas)", "(ESC-001 \xb7 Escrit\xf3rio)"):
            self.assertIn(t, ps[0])
        junto = "\n".join(ps)
        nomes = [i["name"] for i in sorted(CASA["items"], key=lambda i: (-i["value"], onde(i)[0])) if i["value"] >= 500]
        lugar = [junto.index("(" + n.encode("cp1252").decode("latin-1") + ")") for n in nomes]
        self.assertEqual(lugar, sorted(lugar), "do mais caro para o mais barato")
        self.assertIn("(Total)", ps[-1])
        self.assertIn("(" + nomes[-1].encode("cp1252").decode("latin-1") + ")", ps[-1], "o total nunca fica sozinho numa página")
        fotos = {i["photos"][0] for i in CASA["items"] if i["value"] >= 500 and i.get("photos")}
        self.assertEqual(raw.count(b"/Subtype /Image"), len(fotos), "a mesma foto em vários itens entra uma vez só")

    def test_o_mesmo_desenho_do_documento(self):
        """O grava() é o bytes() do pdf.py noutra ordem: as mesmas páginas e as mesmas imagens."""
        d1, d2 = jpg(40, 30, 500, 1), jpg(30, 40, 700, 2)
        p1, p2 = self.arq("a.jpg", d1), self.arq("b.jpg", d2)
        um, dois = pdf.Documento("Teste ç", "InventarIA"), seguro.EmArquivo("Teste ç", "InventarIA")
        for doc in (um, dois):
            doc.texto(40, 60, "Olá", 12)
            for x, p, dado in ((40, p1, d1), (140, p2, d2), (240, p1, d1)):
                self.assertTrue(doc.foto(x, 80, 90, 90, p, 8) if doc is dois else doc.imagem(x, 80, 90, 90, dado, 8))
            doc.nova_pagina()
            doc.texto(40, 60, "Fim", 12)
        f = io.BytesIO()
        dois.grava(f)
        a, b = objetos(um.bytes()), objetos(f.getvalue())
        self.assertEqual(sorted(str(c) for _, c in a.values() if c), sorted(str(c) for _, c in b.values() if c))
        self.assertEqual(paginas(f.getvalue())[1].count("Fim"), 1)
        self.assertTrue(any("/Title" in c and "/Producer" in c for c, _ in b.values()))

    def test_as_notas_no_fim_uma_por_pagina(self):
        its = [item("TV", 2000, anexos=[anexo("nota.jpg", "a"), anexo("nota.pdf", "b", "application/pdf")]), item("Sofá", 3000, seq=2, anexos=[anexo("cupom.jpg", "c")]),
               item("Mesa", 900, seq=3, anexos=[anexo("recibo.jpg", "d")])]
        copias = {"a" * 24 + ".jpg": self.arq("a.jpg", jpg(900, 1600, 4000, 1)), "c" * 24 + ".jpg": self.arq("c.jpg", jpg(200, 100, 3000, 2)),
                  "d" * 24 + ".jpg": self.arq("d.jpg", b"isto nao e um jpg")}
        raw = self.pdf(its, nota=copias.get)
        ps = paginas(raw)
        self.assertEqual(len(ps), 3, "a lista e as duas notas que abrem")
        self.assertIn("(nota.jpg, nota.pdf)", ps[0], "todas pelo nome, a que é PDF também")
        self.assertIn("(recibo.jpg)", ps[0], "a cópia que não é um JPG: só o nome")
        self.assertIn("(SAL-002 \xb7 cupom.jpg)", ps[1])
        self.assertIn("(SAL-001 \xb7 nota.jpg)", ps[2])
        self.assertIn("(TV)", ps[2])
        larg, alt = [float(n) for n in re.search(r"([\d.]+) 0 0 ([\d.]+) [\d.]+ [\d.]+ cm", ps[1]).groups()]
        self.assertEqual((larg, alt), (200, 100), "uma imagem pequena não é esticada")
        larg, alt = [float(n) for n in re.search(r"([\d.]+) 0 0 ([\d.]+) [\d.]+ [\d.]+ cm", ps[2]).groups()]
        self.assertAlmostEqual(larg / alt, 900 / 1600, places=2)
        self.assertLess(alt, 842 - 2 * relatorio.M, "inteira na página")

    def test_sem_foto_sem_copia_e_vazio(self):
        raw = self.pdf([item("TV", 2000, photos=["sumiu.jpg"], anexos=[anexo("nota.jpg", "a")]), item("Mesa", 900, seq=2)], foto=lambda n: None)
        self.assertEqual((len(paginas(raw)), raw.count(b"/Subtype /Image")), (1, 0))
        self.assertIn("(nota.jpg)", paginas(raw)[0])
        nao = self.arq("x.png", b"\x89PNG\r\n\x1a\n" + b"\x00" * 40)
        self.assertEqual(self.pdf([item("TV", 2000, photos=["x.png"])], foto=lambda n: nao).count(b"/Subtype /Image"), 0, "uma foto que não é JPG: o quadro cinza")
        vazio = paginas(self.pdf(CASA["items"], 5000))
        self.assertEqual(len(vazio), 1)
        self.assertIn("(Nenhum item a partir de R$ 5.000.)", vazio[0])
        self.assertNotIn("(Total)", vazio[0])

    def test_a_foto_da_internet(self):
        p, = paginas(self.pdf([item("TV", 2000, photos=["sala-1.jpg"], photoSrc={"sala-1.jpg": "https://loja.exemplo/tv"})], site=lambda u: "loja.exemplo"))
        self.assertIn("(Foto ilustrativa, de loja.exemplo)", p)

    def test_nomes_compridos_ficam_na_pagina(self):
        its = [item("Geladeira " * 19, 3000, brand="M" * 60, model="modelo-" + "9" * 50, details="Loja: " + "Loja Exemplo " * 30, lentTo="",
                    anexos=[anexo("nota-" + c * 70 + ".pdf", c, "application/pdf") for c in "abcdef"])]
        p, = paginas(self.pdf(its))
        for n in "abcdef":
            self.assertIn(n * 30, p, "as seis notas pelo nome")
        fim = max(float(x) + pdf.largura(t.replace("\\(", "(").replace("\\)", ")"), float(l)) for l, x, t in re.findall(r"/F1 ([\d.]+) Tf[^()]*?([\d.]+) [\d.]+ Td \(((?:[^()\\]|\\.)*)\) Tj", p))
        self.assertLessEqual(fim, 595.3 - relatorio.M + 1)

    def test_o_teto_das_notas(self):
        its = [item(f"Item {n}", 1000 + n, seq=n + 1, anexos=[anexo(f"nota {n}.jpg", "0123456789abcdef"[n])]) for n in range(5)]
        p = self.arq("n.jpg", jpg(900, 1200, 1000))
        com = seguro.IMAGENS
        self.addCleanup(setattr, seguro, "IMAGENS", com)
        seguro.IMAGENS = 3000
        ps = paginas(self.pdf(its, nota=lambda a: p))
        self.assertEqual(sum(bool(re.search(r"\(SAL-00\d \xb7 nota \d\.jpg\)", x)) for x in ps), 3, "as primeiras, até o teto")
        self.assertIn("(2 notas n\xe3o couberam neste arquivo. O nome de cada uma est\xe1 no item.)", ps[-1])
        seguro.IMAGENS = 4000
        self.assertIn("(1 nota n\xe3o coube neste arquivo. O nome de cada uma est\xe1 no item.)", paginas(self.pdf(its, nota=lambda a: p))[-1])

    def test_60_itens_com_foto_e_60_notas_na_memoria(self):
        """Num Home Assistant pequeno: 60 fotos de 60 KB e 60 notas de 800 KB fazem um arquivo de 50 MB, e na memória fica pouco mais
        que uma imagem."""
        fotos = [self.arq(f"f{n}.jpg", jpg(480, 360, 60_000, n)) for n in range(60)]
        notas = {f"{n:024x}.jpg": self.arq(f"n{n}.jpg", jpg(1200, 1600, 800_000, 100 + n)) for n in range(60)}
        its = [item(f"Item {n:02d}", 1000 + n, seq=n + 1, brand="Marca Exemplo", photos=[f"f{n}.jpg"], anexos=[{"file": f"{n:024x}.jpg", "nome": f"nota {n}.jpg", "tipo": "image/jpeg"}]) for n in range(60)]
        d = seguro.dados(its, onde, 500, agora=AGORA, notas=lambda i: i["anexos"])
        saida = os.path.join(self.pasta, "saida.pdf")
        tracemalloc.start()
        self.addCleanup(tracemalloc.stop)
        with open(saida, "wb") as f:
            seguro.gravar(f, d, "#f5c400", None, lambda n: fotos[int(n[1:-4])], notas.get)
        pico = tracemalloc.get_traced_memory()[1]
        with open(saida, "rb") as f:
            raw = f.read()
        self.assertGreater(len(raw), 50_000_000)
        self.assertEqual(raw.count(b"/Subtype /Image"), 120)
        self.assertEqual(sum("nota " in p and "(SAL-" in p for p in paginas(raw)[-60:]), 60)
        self.assertLess(pico, 4_000_000, f"o pico: {pico / 1e6:.1f} MB")


class Servidor(UnitBase):
    def setUp(self):
        super().setUp()
        self.store.settings["anexos"] = True

    def test_a_data_do_valor_com_a_hora(self):
        """O Ler com a IA de um anexo põe a data da compra (à meia-noite); o Desfazer devolve a de antes, com a hora: senão, ela
        passaria por uma data de compra."""
        self.assertEqual(S.com_hora("2026-10-02T09:15:00-03:00"), "2026-10-02T09:15:00-03:00")
        for v in ("2026-10-02", "2026-10-02T09:15:00", "ontem às nove e quinze da manhã", "2026-13-40T09:15:00-03:00", None, 5, "2026-10-02T09:15:00-03:00" + " " * 30):
            self.assertEqual(S.com_hora(v), "", v)
        antes = self.store.item("sal-001").get("valueAt") or "2026-10-02T09:15:00-03:00"
        it = self.store.update_item("sal-001", {"value": 1899.9, "valueAt": "2026-03-14"}, "Ana")
        self.assertEqual((it["valueAt"][:19], seguro.compra(it)[1]), ("2026-03-14T00:00:00", "14/03/2026"))
        it = self.store.update_item("sal-001", {"value": 480, "valueAt": antes}, "Ana")
        self.assertEqual((it["valueAt"], seguro.compra(it)[1]), (antes, ""))
        self.assertApiError(400, self.store.update_item, "sal-001", {"valueAt": "2099-01-01T10:00:00-03:00"}, "Ana", msg_part="até hoje")

    def test_os_anexos_que_sao_nota(self):
        its = {"anexos": [anexo("Nota da TV.pdf", "a", "application/pdf"), anexo("Garantia.pdf", "b", "application/pdf"), anexo("IMG_2041.jpg", "c"), anexo("Garantia e nota.jpg", "d"), None]}
        self.assertEqual([a["nome"] for a in F.notas_de(S, its)], ["Nota da TV.pdf", "IMG_2041.jpg", "Garantia e nota.jpg"], "um nome que não diz nada vale como nota")
        self.assertEqual(F.notas_de(S, {}), [])
        self.assertTrue(F.tem_nota(S, its))
        self.assertFalse(F.tem_nota(S, {"anexos": its["anexos"][1:2]}))

    def test_a_copia_menor_sai_com_o_anexo(self):
        it = S.anexo_guardar("sal-001", jpg(900, 1200, 400), "nota.jpg")
        a = it["anexos"][-1]["file"]
        p = S.nota_menor(a)
        self.assertEqual(os.path.dirname(p), S.TMP_DIR, "fora do backup: dá para refazer")
        for q in (p, os.path.join(S.TMP_DIR, "nota-" + "0" * 24 + ".jpg"), os.path.join(S.TMP_DIR, "outra.jpg")):
            with open(q, "wb") as f:
                f.write(jpg(90, 120))
        S.anexos_varrer()
        self.assertTrue(os.path.exists(p), "com o anexo no lugar, fica")
        self.assertFalse(os.path.exists(os.path.join(S.TMP_DIR, "nota-" + "0" * 24 + ".jpg")), "sem o anexo, sai")
        self.assertTrue(os.path.exists(os.path.join(S.TMP_DIR, "outra.jpg")), "o que não é nota não é daqui")
        S.anexo_apagar("sal-001", a)
        self.assertFalse(os.path.exists(p), "o Apagar leva a cópia junto")
        S.anexo_apagar("sal-001", S.anexo_guardar("sal-001", jpg(900, 1200, 401), "nota.jpg")["anexos"][-1]["file"])  # sem a cópia, nada

    def test_a_copia_menor_com_o_disco_cheio(self):
        a = S.anexo_guardar("sal-001", jpg(900, 1200, 402), "nota.jpg")["anexos"][-1]["file"]
        h = mock.Mock(read_raw=lambda teto: jpg(900, 1200))
        with mock.patch.object(S.os, "replace", side_effect=OSError(errno.ENOSPC, "cheio")), self.assertLogs("inventario", "ERROR"):
            self.assertApiError(507, S.r_nota_menor_guardar, h, "sal-001", a, {})
        self.assertEqual([n for n in os.listdir(S.TMP_DIR) if n.startswith("nota-")], [], "nada fica pela metade")
        S.r_nota_menor_guardar(h, "sal-001", a, {})
        self.assertTrue(os.path.isfile(S.nota_menor(a)))

    def test_a_foto_do_relatorio(self):
        self.assertTrue(S.caminho_foto("sala-1.jpg").endswith(os.path.join("thumbs", "sala-1.jpg")), "a miniatura")
        os.unlink(S.caminho_foto("sala-1.jpg"))
        self.assertTrue(S.caminho_foto("sala-1.jpg").endswith(os.path.join("photos", "sala-1.jpg")), "sem ela, a foto")
        for n in (None, "", "../data/settings.json", "nao-existe.jpg"):
            self.assertIsNone(S.caminho_foto(n), n)


if __name__ == "__main__":
    unittest.main()
