"""O relatório em PDF (o Baixar PDF):

- **Mostrar itens** (o dono, com o print da tabela de um cômodo: "criar opção lá em cima para mostrar os equipamentos,
  marcado por padrão"): desligado, o relatório sai sem as tabelas de cada cômodo; ficam o cabeçalho, os números e os
  gráficos.
- Os gráficos no **mosaico** (o dono, com o print dos gráficos: "os bens cabiam abaixo ali no lado esquerdo, pq ele foi
  para o final?"): cada cartão entra na coluna mais curta, na ordem; nenhum fica cortado entre duas páginas (o que não cabe
  vai para a página seguinte, e um mais alto que uma página vai em partes); no fim de cada página, o último de cada coluna
  estica até o fim do mais comprido.
A casa de teste e gráficos inventados."""
import re
import unittest
import zlib

from _boot import helpers  # noqa: F401  (põe o app no caminho)
import pdf
import relatorio
from test_u_relatorio import AGORA, CASA, CATS, textos, thumb

M, ALTO = 40, pdf.A4[1]
FIM, INICIO = ALTO - 64, M + 26  # o pé e o começo de uma página nova, como no gerar_pdf
# onde começa o título do cartão em cada coluna (depois do ícone num quadrado, desde os ícones no PDF: 24 a mais)
ESQ, DIR = M + 12 + 24, M + 12 + (pdf.A4[0] - 2 * M - 12) / 2 + 12 + 24


def paginas(raw):
    """O conteúdo de cada página, na ordem (as fotos não abrem com o zlib)."""
    out = []
    for m in re.finditer(rb"stream\n(.*?)\nendstream", raw, re.S):
        try:
            out.append(zlib.decompress(m.group(1)).decode("latin-1"))
        except zlib.error:
            pass
    return out


def titulos(raw):
    """Os títulos dos cartões dos gráficos (12,5 pt, negrito): {título: (página, x, y de cima para baixo)}."""
    out = {}
    for k, pg in enumerate(paginas(raw)):
        for m in re.finditer(r"BT /F2 12\.50 Tf [\d. ]+ rg ([\d.]+) ([\d.]+) Td \((.*?)\) Tj ET", pg):
            out[m.group(3).replace(r"\(", "(").replace(r"\)", ")")] =(k, float(m.group(1)), round(ALTO - float(m.group(2)), 2))
    return out


def linhas(n, nome="Coisa"):
    return [{"nome": f"{nome} {k}", "sub": "", "v": 1000 - k} for k in range(n)]


def com_graficos(graficos, valor=()):
    """O relatório da casa de teste com estes gráficos (e, 1.182.0, estas partes do Onde está o valor)."""
    d = relatorio.dados(CASA["rooms"], CASA["items"], CATS, agora=AGORA)
    d["graficos"], d["valor"] = [{"id": "acaba", **g} for g in graficos], list(valor)
    return d


def serie(n=24):
    return [{"v": 1000 + k, "rotulo": f"m{k}"} for k in range(n)]


class MostrarItens(unittest.TestCase):
    def test_desligado_sai_sem_as_tabelas_dos_comodos(self):
        d = relatorio.dados(CASA["rooms"], CASA["items"], CATS, agora=AGORA, itens=False)
        self.assertEqual(d["secoes"], [], "sem as seções dos cômodos")
        self.assertFalse(d["vazio"], "a casa tem itens")
        todos = relatorio.dados(CASA["rooms"], CASA["items"], CATS, agora=AGORA)
        self.assertEqual((d["contagem"], d["numeros"], d["graficos"], d["valor"]), (todos["contagem"], todos["numeros"], todos["graficos"], todos["valor"]),
                         "o cabeçalho, os números e os gráficos ficam iguais")
        raw = relatorio.gerar_pdf(d, ler_foto=thumb)
        t = textos(raw)
        for s in ("(Relat\xf3rio) Tj", "(38 itens em 6 c\xf4modos \xb7 07/11/2026 \xe0s 17:05) Tj", "(Patrim\xf4nio) Tj",
                  "(Onde est\xe1 o valor) Tj", "(C\xf4modos) Tj", "(Categorias) Tj", "(Itens mais valiosos) Tj", "(DESENVOLVIMENTO DE SOFTWARES) Tj"):
            self.assertIn(s, t)
        # 14 pt: o nome de cada cômodo no alto da tabela dele
        for s in ("(SAL-001) Tj", "(Subtotal) Tj", "(C\xd3DIGO) Tj", "(ITEM) Tj", "(Nenhum item cadastrado.) Tj", "BT /F2 14.00 Tf"):
            self.assertFalse(s in t, f"sem {s}")
        self.assertFalse(b"/Subtype /Image" in raw, "sem as tabelas, sem as fotos dos itens")
        self.assertEqual(int(re.search(rb"/Count (\d+)", raw).group(1)), 1, "uma página só: os números e os gráficos")
        self.assertNotIn("(p\xe1gina 1 de 1) Tj", t)

    def test_ligado_continua_com_as_tabelas(self):
        d = relatorio.dados(CASA["rooms"], CASA["items"], CATS, agora=AGORA)
        self.assertEqual(len(d["secoes"]), 6)
        t = textos(relatorio.gerar_pdf(d, ler_foto=thumb))
        self.assertIn("(SAL-001) Tj", t)
        self.assertIn("(Subtotal) Tj", t)

    def test_a_casa_vazia_diz_que_nao_ha_itens_com_ou_sem_a_opcao(self):
        for itens in (True, False):
            d = relatorio.dados([], [], CATS, agora=AGORA, itens=itens)
            self.assertTrue(d["vazio"])
            self.assertIn("(Nenhum item cadastrado.) Tj", textos(relatorio.gerar_pdf(d)))


class Mosaico(unittest.TestCase):
    def test_cada_um_na_coluna_mais_curta(self):
        """O caso do print: à esquerda as Faixas, curtas; à direita os Mais valiosos, longos; os Bens entram embaixo das Faixas."""
        alt = [110, 110, 144, 278, 86]  # Cômodos, Categorias, Faixas, Mais valiosos, Bens
        pos = relatorio.mosaico(alt, 216, FIM, INICIO)
        self.assertEqual([c for _, c, _, _ in pos], [0, 1, 0, 1, 0], "os Bens na coluna da esquerda, a mais curta")
        self.assertEqual([p for p, _, _, _ in pos], [0] * 5, "tudo na mesma página")
        self.assertEqual([y for _, _, y, _ in pos], [216, 216, 338, 338, 494], "cada um logo embaixo do anterior da coluna, com o vão")
        self.assertEqual([h for _, _, _, h in pos[:4]], [110, 110, 144, 278], "os do meio com a altura deles")
        self.assertEqual(pos[4][2] + pos[4][3], pos[3][2] + pos[3][3], "no fim, o último de cada coluna termina na mesma linha")

    def test_no_empate_a_esquerda_e_a_ordem_de_leitura(self):
        pos = relatorio.mosaico([100, 100, 100, 100], 216, FIM, INICIO)
        self.assertEqual([(c, y) for _, c, y, _ in pos], [(0, 216), (1, 216), (0, 328), (1, 328)], "dois a dois, como antes")

    def test_o_que_nao_cabe_vai_para_a_pagina_seguinte(self):
        pos = relatorio.mosaico([300, 280, 250, 260], 216, FIM, INICIO)
        # 216+300+12 = 528 (esquerda) e 216+280+12 = 508 (direita): o terceiro, 250, cabe na direita (até 758 ≤ 777,89)
        self.assertEqual(pos[2][:3], (0, 1, 508))
        # o quarto (260) não cabe na esquerda (528+260 = 788 > 777,89): página nova, no alto, à esquerda
        self.assertEqual(pos[3][:3], (1, 0, INICIO))
        for p, _, y, h in pos:
            self.assertLessEqual(y + h, FIM, "nenhum cartão passa do pé da página")
        self.assertEqual(pos[0][2] + pos[0][3], pos[2][2] + pos[2][3], "na primeira página, o último de cada coluna estica até o mais comprido")
        self.assertEqual(pos[3][3], 260, "sozinho na página, fica com a altura dele")

    def test_um_mais_alto_que_a_pagina_vai_em_partes(self):
        g = {"titulo": "Cômodos", "linhas": linhas(70, "Cômodo"), "total": 70000}
        ps = relatorio.partes(g, FIM - INICIO)
        self.assertGreater(len(ps), 2)
        self.assertEqual([l["nome"] for p in ps for l in p["linhas"]], [l["nome"] for l in g["linhas"]], "todas as linhas, na ordem")
        self.assertEqual([p["titulo"] for p in ps[:2]], ["Cômodos", "Cômodos (continuação)"])
        self.assertTrue(all(relatorio.altura(p) <= FIM - INICIO for p in ps), "cada parte cabe numa página")
        self.assertTrue(all(p["mx"] == 1000 for p in ps), "as barras na escala do gráfico todo")
        self.assertEqual(relatorio.partes({"titulo": "Valor no tempo", "serie": []}, 10), [{"titulo": "Valor no tempo", "serie": []}], "sem linhas, inteiro")
        curto = {"titulo": "Bens", "linhas": linhas(3)}
        self.assertEqual(relatorio.partes(curto, FIM - INICIO), [curto])


class MosaicoNoPdf(unittest.TestCase):
    def test_os_bens_embaixo_do_curto(self):
        curto = {"titulo": "Valor no tempo", "serie": serie()}
        self.assertEqual(relatorio.altura(curto), 152)
        d = com_graficos([{"titulo": "Cômodos", "linhas": linhas(3, "Cômodo"), "total": 3000},
                          {"titulo": "Categorias", "linhas": linhas(3, "Categoria"), "total": 3000},
                          curto,
                          {"titulo": "Itens mais valiosos", "linhas": linhas(10, "Item"), "total": 10000},
                          {"titulo": "Bens", "linhas": linhas(2, "Terreno"), "total": 2000}])
        t = titulos(relatorio.gerar_pdf(d, ler_foto=thumb))
        x = {k: round(v[1]) for k, v in t.items()}
        self.assertEqual((x["C\xf4modos"], x["Valor no tempo"], x["Bens"]), (ESQ, ESQ, ESQ), "à esquerda: os Cômodos, o curto e os Bens")
        self.assertEqual((x["Categorias"], x["Itens mais valiosos"]), (round(DIR),) * 2, "à direita: as Categorias e os Mais valiosos")
        self.assertEqual({v[0] for v in t.values()}, {0}, "os cinco na primeira página")
        y = {k: v[2] for k, v in t.items()}
        self.assertLess(y["Bens"], y["Itens mais valiosos"] + 278, "os Bens começam antes do fim dos Mais valiosos, sem o vão")
        self.assertAlmostEqual(y["Bens"] - y["Valor no tempo"], 152 + 12, delta=0.05, msg="logo embaixo do curto, com o vão de sempre")

    def test_onde_esta_o_valor_depois_dos_graficos(self):
        """1.182.0: o título na largura toda, depois dos gráficos que levam a uma ação, e as partes no mosaico, embaixo; sem
        espaço para o título e a primeira parte, os dois vão juntos para a página seguinte."""
        partes_ = [{"titulo": "Cômodos", "linhas": linhas(3, "Cômodo"), "total": 3000}, {"titulo": "Bens", "linhas": linhas(2, "Terreno"), "total": 2000}]
        d = com_graficos([{"titulo": "Valor no tempo", "serie": serie()}], partes_)
        raw = relatorio.gerar_pdf(d, ler_foto=thumb)
        t, pg = titulos(raw), paginas(raw)
        cab = re.search(r"BT /F2 15\.00 Tf [\d. ]+ rg ([\d.]+) ([\d.]+) Td \(Onde est\xe1 o valor\) Tj ET", pg[0])
        self.assertTrue(cab, "o título, 15 pt")
        y_cab = ALTO - float(cab.group(2))
        self.assertLess(t["Valor no tempo"][2], y_cab, "depois dos gráficos")
        self.assertEqual((t["C\xf4modos"][1], round(t["Bens"][1])), (ESQ, round(DIR)), "as partes lado a lado, no mosaico")
        self.assertGreater(min(t["C\xf4modos"][2], t["Bens"][2]), y_cab, "embaixo do título")
        alto = com_graficos([{"titulo": "Comprido", "linhas": linhas(21, "Linha"), "total": 21000}], partes_)
        raw = relatorio.gerar_pdf(alto, ler_foto=thumb)
        t, pg = titulos(raw), paginas(raw)
        cab = [k for k, p in enumerate(pg) if "(Onde est\xe1 o valor) Tj" in p]
        self.assertEqual((cab, t["C\xf4modos"][0]), ([1], 1), "sem lugar no fim da página: o título e as partes na seguinte")
        self.assertNotIn("(Onde est\xe1 o valor) Tj", textos(relatorio.gerar_pdf(com_graficos([]), ler_foto=thumb)), "sem partes, sem o título")

    def test_nenhum_cartao_cortado_entre_paginas(self):
        d = com_graficos([{"titulo": "Cômodos", "linhas": linhas(70, "Cômodo"), "total": 70000},
                          {"titulo": "Categorias", "linhas": linhas(12, "Categoria"), "total": 12000}])
        raw = relatorio.gerar_pdf(d, ler_foto=thumb)
        ps = paginas(raw)
        self.assertGreaterEqual(int(re.search(rb"/Count (\d+)", raw).group(1)), 4, "os gráficos e os cômodos em várias páginas")
        t = titulos(raw)
        self.assertIn("C\xf4modos (continua\xe7\xe3o)", t)
        nomes = re.findall(r"\((C\xf4modo \d+)\) Tj", "\n".join(ps))
        self.assertEqual(nomes, [f"C\xf4modo {k}" for k in range(70)], "cada linha uma vez, na ordem")
        for k, pg in enumerate(ps):
            for m in re.finditer(r"BT /F2 9\.50 Tf [\d. ]+ rg [\d.]+ ([\d.]+) Td \((C\xf4modo \d+)\) Tj", pg):
                self.assertLess(ALTO - float(m.group(1)), FIM, f"{m.group(2)} acima do pé da página {k + 1}")


class OrdemDosCartoes(unittest.TestCase):
    """1.223.0 (o dono: «RELATORIOS DEIXAR TER ORDEM DOS CARTÕES EM TODOS OS APPS»): o PDF na ordem da casa e sem os escondidos."""
    MARCAS = {"kpis": "(Na casa) Tj", "acaba": "(O que acaba e quando) Tj", "garantias": "(Garantias vencendo) Tj",
              "valiosos": "(Valiosos sem foto) Tj", "deprec": "(Valor dos bens daqui a um ano) Tj", "valor": "(Onde est\xe1 o valor) Tj",
              "comodos": "(SAL-001) Tj", "bens": "(BEN-001) Tj", "cons": "(CON-001) Tj"}
    TITULOS = {"acaba": "O que acaba e quando", "garantias": "Garantias vencendo", "valiosos": "Valiosos sem foto", "deprec": "Valor dos bens daqui a um ano"}

    def casa(self, cartoes=None, **mais):
        rooms = CASA["rooms"] + [{"id": "bens", "name": "Bens", "code": "BEN", "kind": "bens", "order": 90}]
        items = CASA["items"] + [{"id": "b1", "room": "bens", "seq": 1, "name": "Terreno na serra", "cat": "imoveis", "value": 90000, "qty": "1"}]
        cons = [{"id": "c1", "room": "cons", "seq": 1, "name": "Café em grãos", "cat": "c-alimentos", "dur": 30}]
        novos = [{"id": k, "titulo": t, "linhas": linhas(2, t[:5]), "total": 2000} for k, t in self.TITULOS.items()]
        return relatorio.dados(rooms, items, CATS, agora=AGORA, fotos=False, novos=novos, consumiveis=cons,
                               cons_room={"id": "cons", "name": "Consumíveis", "code": "CON", "kind": "cons"}, cons_cats={"c-alimentos": "Alimentos"},
                               cartoes=cartoes, **mais)

    def ordem(self, d):
        """Os cartões que saíram no PDF, na ordem em que aparecem."""
        t = textos(relatorio.gerar_pdf(d, ler_foto=thumb))
        return [k for _, k in sorted((t.index(s), k) for k, s in self.MARCAS.items() if s in t)]

    def test_sem_nada_guardado_a_ordem_de_sempre(self):
        self.assertEqual(set(self.MARCAS), set(relatorio.CARTOES))
        self.assertEqual(self.ordem(self.casa()), list(relatorio.CARTOES))

    def test_a_ordem_da_casa(self):
        for nova in (list(reversed(relatorio.CARTOES)), ["comodos", "acaba", "kpis", "garantias", "cons", "valor", "valiosos", "deprec", "bens"]):
            self.assertEqual(self.ordem(self.casa(nova)), nova)

    def test_os_escondidos_nao_saem(self):
        for fora in relatorio.CARTOES:
            fica = [k for k in relatorio.CARTOES if k != fora]
            self.assertEqual(self.ordem(self.casa(fica)), fica, fora)

    def test_tudo_escondido_diz_como_mostrar(self):
        t = textos(relatorio.gerar_pdf(self.casa([]), ler_foto=thumb))
        self.assertIn("(Todos os cart\xf5es est\xe3o escondidos. Mostre algum em Ordem dos cart\xf5es.) Tj", t)
        self.assertIn("(Relat\xf3rio) Tj", t, "o cabeçalho fica")
        self.assertIn("(DESENVOLVIMENTO DE SOFTWARES) Tj", t, "e a marca do pé")
        self.assertFalse([k for k, s in self.MARCAS.items() if s in t])

    def test_so_a_vista_o_que_o_filtros_tirou_diz_como_mostrar(self):
        """Só os Itens por cômodo à vista, com o Mostrar itens desligado: a folha não sai sem nada."""
        frase = "(Todos os cart\xf5es est\xe3o escondidos."
        self.assertIn(frase, textos(relatorio.gerar_pdf(self.casa(["comodos", "bens"], itens=False), ler_foto=thumb)))
        self.assertNotIn(frase, textos(relatorio.gerar_pdf(self.casa(["comodos", "bens"]), ler_foto=thumb)))
        self.assertNotIn(frase, textos(relatorio.gerar_pdf(self.casa(["comodos", "acaba"], itens=False), ler_foto=thumb)))

    def test_os_graficos_seguidos_ficam_lado_a_lado(self):
        t = titulos(relatorio.gerar_pdf(self.casa(["acaba", "garantias", "kpis", "valiosos", "deprec"]), ler_foto=thumb))
        x = {k: round(t[v][1]) for k, v in self.TITULOS.items()}
        self.assertEqual((x["acaba"], x["garantias"], x["valiosos"], x["deprec"]), (ESQ, round(DIR), ESQ, round(DIR)), "dois a dois, dos dois lados dos números")
        y = {k: t[v][2] for k, v in self.TITULOS.items()}
        self.assertEqual((y["acaba"], y["valiosos"]), (y["garantias"], y["deprec"]))
        self.assertGreater(y["valiosos"] - y["acaba"], relatorio.altura({"linhas": linhas(2)}) + 74, "entre os dois pares, os números")

    def test_um_cartao_sem_nada_nao_separa_os_graficos(self):
        """Os bens entre dois gráficos, numa casa sem bens: os dois continuam lado a lado, como na tela."""
        d = com_graficos([{"id": "acaba", "titulo": "Um", "linhas": linhas(2), "total": 2000}, {"id": "garantias", "titulo": "Dois", "linhas": linhas(2), "total": 2000}])
        d["cartoes"] = ["acaba", "bens", "valor", "cons", "garantias"]
        t = titulos(relatorio.gerar_pdf(d, ler_foto=thumb))
        self.assertEqual((round(t["Um"][1]), round(t["Dois"][1]), t["Um"][2]), (ESQ, round(DIR), t["Dois"][2]))

    def test_os_numeros_no_fim_da_pagina_vao_para_a_seguinte(self):
        d = com_graficos([{"id": "acaba", "titulo": "Alto", "linhas": linhas(23, "Linha"), "total": 23000}])
        d["cartoes"] = ["acaba", "kpis"]
        pg = paginas(relatorio.gerar_pdf(d, ler_foto=thumb))
        self.assertEqual([k for k, p in enumerate(pg) if "(Patrim\xf4nio) Tj" in p], [1], "inteiros, sem passar do pé da página")

    def test_a_casa_vazia_com_a_ordem_mudada(self):
        for cartoes in (["comodos", "kpis"], []):
            t = textos(relatorio.gerar_pdf(relatorio.dados([], [], CATS, agora=AGORA, cartoes=cartoes)))
            self.assertIn("(Nenhum item cadastrado.) Tj", t)
            self.assertNotIn("est\xe3o escondidos", t)


if __name__ == "__main__":
    unittest.main()
