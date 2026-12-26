"""O Relatório para o seguro (1.225.0; no Relatório, Filtros › Tipo › Para o seguro): num roubo ou incêndio, a seguradora pede a
lista com a foto, o valor e a nota. Só os itens da casa a partir de um valor, do mais caro para o mais barato, cada um com a
foto, a marca, o modelo, a data da compra, a loja e o valor; depois o total e, no fim, as notas anexadas em imagem, uma por
página (as que são PDF, só o nome). O viewSeguro do app.js mostra o mesmo na tela, com as mesmas contas.

Num Home Assistant pequeno, com muitas fotos: o arquivo é gravado aos poucos, com uma imagem de cada vez na memória, e a foto do
item é a miniatura. Uma nota anexada tem até 15 MB, e o servidor não mexe em imagem (só a biblioteca padrão): ela entra numa
cópia menor, que a tela faz antes de baixar e fica no tmp (o nota_menor do server.py). Sem a cópia, só o nome."""
import os
import re
import shutil
import zlib
from datetime import datetime

import pdf
import relatorio
from relatorio import FG, LIN, LIN2, M, MUT

MINIMO, MAXIMO = 500, 10_000_000  # a partir de quanto: o de início e o maior que se escolhe
FOTO = 84  # o lado da foto de cada item, em pontos
ROTULO = 66  # a coluna dos nomes (Marca, Modelo...)
TOTAL = 40  # a linha do total
IMAGENS = 60 * 1024 * 1024  # as notas até aqui: um arquivo maior ninguém consegue mandar
# o que a leitura de uma nota escreve nos detalhes (Nota fiscal · EAN … · LOJA · DIA; até a 1.215.0, Cupom fiscal ou NF-e) e o que o Ler
# com a IA de um anexo escreve
NOTA_LINHA = re.compile(r"^(?:Nota fiscal|Cupom fiscal|NF-e)(?: · EAN \d+)?(?: · (.+?))??(?: · (\d{2}/\d{2}/\d{4}))?\s*$", re.M)
LOJA_LINHA = re.compile(r"^Loja: (.+?)\s*$", re.M)
SEM_LOJA = "Estabelecimento"  # o que o nfce.py põe quando a nota não diz de quem é


def compra(it) -> tuple:
    """(a loja, o dia) da compra, quando o app sabe. O dia é o da nota lida ou o do valor, se foi o Ler com a IA de um anexo
    que o gravou (à meia-noite); o valor digitado leva a hora em que foi digitado, que não é a da compra."""
    det, em = str(it.get("details") or ""), str(it.get("valueAt") or "")
    nota, loja = NOTA_LINHA.search(det), LOJA_LINHA.search(det)
    return ((nota and nota[1] != SEM_LOJA and nota[1]) or (loja and loja[1]) or "",
            (nota and nota[2]) or (f"{em[8:10]}/{em[5:7]}/{em[:4]}" if em[11:19] == "00:00:00" else ""))


def dados(itens, onde, minimo=MINIMO, notas=lambda it: [], agora=None, cheio=None, site=lambda url: ""):
    """O que vai no relatório. itens: os da casa, com o valor que conta (o de hoje, com a depreciação do GerencIA); onde(it):
    (o código, o cômodo); notas(it): os anexos que são nota; cheio: {id: o valor gravado}, só com a depreciação ligada."""
    agora = agora or datetime.now()
    lista = sorted((i for i in itens if (i.get("value") or 0) >= minimo), key=lambda i: (-i["value"], onde(i)[0]))
    out, imagens = [], []
    for it in lista:
        (cod, sala), (loja, dia), minhas, foto = onde(it), compra(it), notas(it), (it.get("photos") or [None])[0]
        era, em, q = (cheio or {}).get(it["id"], it["value"]), str(it.get("valueAt") or it.get("createdAt") or ""), relatorio.qtd(it.get("qty"))
        out.append({
            "nome": it.get("name") or "", "onde": f"{cod} · {sala}", "valor": it["value"], "foto": foto,
            "era": f"{relatorio.brl(era)} em {em[8:10]}/{em[5:7]}/{em[:4]}" if abs(era - it["value"]) >= 0.005 and em else "",
            "pares": [(k, v) for k, v in (("Marca", it.get("brand")), ("Modelo", it.get("model")), ("Comprado em", dia), ("Loja", loja),
                                          ("Quantidade", "" if q == "1" else q)) if v],
            "notas": [a["nome"] for a in minhas],
            "ilustra": site((it.get("photoSrc") or {}).get(foto) or "") if foto else "",
        })
        imagens += [{"titulo": it.get("name") or "", "sub": f"{cod} · {a['nome']}", "file": a["file"]} for a in minhas if a["tipo"] != "application/pdf"]
    total = sum(i["value"] for i in lista)
    return {
        "dia": agora.strftime("%Y-%m-%d"), "itens": out, "imagens": imagens, "total": total,
        "linha": f"Para o seguro · a partir de {relatorio.brl(minimo)}" + (" · valor de hoje" if cheio is not None else "")
                 + f" · {agora:%d/%m/%Y} às {agora:%H:%M}",
        "numeros": [("Total", relatorio.brl(total, False)), ("Itens", relatorio._milhar(len(lista)))],
        "vazio": f"Nenhum item a partir de {relatorio.brl(minimo)}.",
    }


def nome_arquivo(d):
    return f"inventario-seguro-{d['dia']}.pdf"


class EmArquivo(pdf.Documento):
    """O Documento do pdf.py (igual nos apps) gravado direto num arquivo: de cada imagem fica só o caminho, e ela é lida na hora
    de gravar."""

    def foto(self, x, y, w, h, caminho, raio=0) -> bool:
        """O imagem() do Documento com um arquivo; False se ele não for um JPG."""
        with open(caminho, "rb") as f:
            if not self.imagem(x, y, w, h, f.read(), raio):
                return False
        if isinstance(self.imagens[-1][0], bytes):  # uma nova (a mesma imagem duas vezes entra uma vez só)
            self.imagens[-1] = (caminho, self.imagens[-1][1])
        return True

    def grava(self, f):
        """O mesmo arquivo do bytes(), um objeto de cada vez; o 2 (a lista das páginas) vai depois delas."""
        onde = {}

        def obj(n, *partes):
            onde[n] = f.tell()
            f.write(b"%d 0 obj\n" % n)
            for p in partes:
                if isinstance(p, str):
                    with open(p, "rb") as im:
                        shutil.copyfileobj(im, f)
                else:
                    f.write(p)
            f.write(b"\nendobj\n")
            return n
        f.write(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        obj(1, b"<< /Type /Catalog /Pages 2 0 R >>")
        for n, fonte in ((3, b"Helvetica /Encoding /WinAnsiEncoding"), (4, b"Helvetica-Bold /Encoding /WinAnsiEncoding"), (5, b"Symbol")):
            obj(n, b"<< /Type /Font /Subtype /Type1 /BaseFont /" + fonte + b" >>")
        n = 5
        for caminho, (iw, ih, comp) in self.imagens:
            n += 1
            cs = {1: "/DeviceGray", 3: "/DeviceRGB", 4: "/DeviceCMYK /Decode [1 0 1 0 1 0 1 0]"}[comp]
            obj(n, (f"<< /Type /XObject /Subtype /Image /Width {iw} /Height {ih} /ColorSpace {cs} /BitsPerComponent 8 "
                    f"/Filter /DCTDecode /Length {os.path.getsize(caminho)} >>\nstream\n").encode("ascii"), caminho, b"\nendstream")
        xobj = (" /XObject << " + " ".join(f"/Im{k + 1} {k + 6} 0 R" for k in range(len(self.imagens))) + " >>") if self.imagens else ""
        filhas = []
        for ops in self.paginas:
            conteudo = zlib.compress(b"\n".join(ops))
            obj(n + 1, b"<< /Length %d /Filter /FlateDecode >>\nstream\n" % len(conteudo), conteudo, b"\nendstream")
            obj(n + 2, (f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {self.tamanho[0]:.2f} {self.tamanho[1]:.2f}] /Resources << /Font "
                        f"<< /F1 3 0 R /F2 4 0 R /F3 5 0 R >>{xobj} >> /Contents {n + 1} 0 R >>").encode("ascii"))
            n += 2
            filhas.append(n)
        obj(2, f"<< /Type /Pages /Kids [{' '.join(f'{k} 0 R' for k in filhas)}] /Count {len(filhas)} >>".encode("ascii"))
        n = obj(n + 1, b"<< /Title (" + pdf._texto_pdf(self.titulo) + b") /Producer (" + pdf._texto_pdf(self.autor) + b") >>")
        xref = f.tell()
        f.write(b"xref\n0 %d\n0000000000 65535 f \n" % (n + 1) + b"".join(b"%010d 00000 n \n" % onde[k] for k in range(1, n + 1)))
        f.write(b"trailer\n<< /Size %d /Root 1 0 R /Info %d 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (n + 1, n, xref))


def linhas(texto, larg, letra, forte=False, ate=0) -> list:
    """O quebrar do pdf.py, com a palavra maior que a linha partida (o nome de um arquivo, um modelo) e, com ate, no máximo esse
    número de linhas (a última com "…")."""
    out = []
    for t in pdf.quebrar(texto, larg, letra, forte):
        while len(t) > 1 and pdf.largura(t, letra, forte) > larg:
            n = next((n for n in range(len(t) - 1, 1, -1) if pdf.largura(t[:n], letra, forte) <= larg), 1)
            out.append(t[:n])
            t = t[n:]
        out.append(t)
    return out if not ate or len(out) <= ate else out[:ate - 1] + [pdf.cortar(" ".join(out[ate - 1:]), larg, letra, forte)]


def bloco(it, larg) -> tuple:
    """O texto de um item, ao lado da foto: [(x, y, texto, letra, negrito, cor, alinhar)], a contar do alto à esquerda, e a altura."""
    valor = relatorio.brl(it["valor"])
    ops = [(larg, 12, valor, 13, True, FG, "direita")] + ([(larg, 25, it["era"], 8, False, MUT, "direita")] if it["era"] else [])
    y = 12
    for t in linhas(it["nome"], larg - 14 - max(pdf.largura(valor, 13, True), pdf.largura(it["era"], 8)), 12, True, 3):
        ops.append((0, y, t, 12, True, FG, "esquerda"))
        y += 14.5
    ops.append((0, y, it["onde"], 9, False, MUT, "esquerda"))
    y += 17
    meia = (larg - 16) / 2
    pares = [[(c * (meia + 16), k, v, meia, 4) for c, (k, v) in enumerate(it["pares"][i:i + 2])] for i in range(0, len(it["pares"]), 2)]
    if it["notas"]:
        pares.append([(0, "Nota" if len(it["notas"]) == 1 else "Notas", ", ".join(it["notas"]), larg, 0)])
    for par in pares:
        alto = 1
        for x, nome, texto, w, ate in par:
            ops.append((x, y, nome, 9, False, MUT, "esquerda"))
            quebrado = linhas(texto, w - ROTULO, 9.5, ate=ate)
            ops += [(x + ROTULO, y + k * 12, t, 9.5, False, FG, "esquerda") for k, t in enumerate(quebrado)]
            alto = max(alto, len(quebrado))
        y += alto * 12 + 3
    if it["ilustra"]:
        ops.append((0, y, f"Foto ilustrativa, de {it['ilustra']}", 8.5, False, MUT, "esquerda"))
        y += 14
    return ops, max(FOTO, y - 10)


def gravar(f, d, cor="", tinta=None, foto=lambda nome: None, nota=lambda arquivo: None):
    """O PDF, gravado em f. foto(nome) e nota(arquivo): o caminho do JPG, ou None (sem a foto, o quadro cinza; sem a nota, só o
    nome dela no item)."""
    A, T = relatorio.cores_do_app(cor, tinta)
    doc = EmArquivo("Relatório para o seguro · InventarIA", "InventarIA")
    W, fim = doc.largura_pagina - 2 * M, relatorio.fim_da_pagina(doc)
    y = relatorio.cabecalho(doc, d["linha"], A, T)
    if d["itens"]:
        y = relatorio.quadros(doc, y, d["numeros"], A, T)
    else:
        doc.texto(M, y + 12, d["vazio"], 11, False, MUT)
    for k, it in enumerate(d["itens"]):
        ops, h = bloco(it, W - FOTO - 14)
        if y + h + 22 + (TOTAL if k == len(d["itens"]) - 1 else 0) > fim:  # o total fica com o último item
            y = relatorio.pagina_nova(doc)
        p = foto(it["foto"]) if it["foto"] else None
        if not (p and doc.foto(M, y, FOTO, FOTO, p, 8)):
            doc.retangulo(M, y, FOTO, FOTO, fundo=LIN2, raio=8)
            doc.icone(M + FOTO / 2 - 13, y + FOTO / 2 - 13, 26, relatorio.ICONES["image"], MUT)
        for dx, dy, t, letra, forte, cor_t, alinhar in ops:
            doc.texto(M + FOTO + 14 + dx, y + dy, t, letra, forte, cor_t, alinhar)
        y += h + 11
        doc.linha(M, y, M + W, y, LIN, 0.8)
        y += 11
    if d["itens"]:
        doc.texto(M, y + 14, "Total", 13, True, FG)
        doc.texto(M + W, y + 14, relatorio.brl(d["total"]), 15, True, FG, "direita")

    # as notas em imagem: uma por página, inteira, com o nome do item
    peso, fora = 0, 0
    for n in d["imagens"]:
        p = nota(n["file"])
        if not p:
            continue
        peso += os.path.getsize(p)
        if peso > IMAGENS:
            fora += 1
            continue
        with open(p, "rb") as im:
            info = pdf.jpeg_info(im.read())
        if not info:
            continue
        y = relatorio.pagina_nova(doc)
        doc.texto(M, y + 12, pdf.cortar(n["titulo"], W, 14, True), 14, True, FG)
        doc.texto(M, y + 27, pdf.cortar(n["sub"], W, 9), 9, False, MUT)
        y += 38
        esc = min(W / info[0], (fim - y) / info[1], 1)  # sem aumentar uma imagem pequena
        w, h = info[0] * esc, info[1] * esc
        doc.foto(M + (W - w) / 2, y, w, h, p)
        doc.retangulo(M + (W - w) / 2, y, w, h, borda=LIN)
    if fora:
        y = relatorio.pagina_nova(doc)
        doc.texto(M, y + 12, relatorio.plural(fora, "nota não coube", "notas não couberam") + " neste arquivo. O nome de cada uma está no item.", 11, False, MUT)
    relatorio.pe(doc, A, T)
    doc.grava(f)
