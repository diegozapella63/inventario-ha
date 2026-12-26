"""1.196.0: leitura de cupom fiscal (NFC-e e NF-e) pelo Chrome virtual (via CorrerIA) ou arquivo XML/HTML,
com identificação automática por código EAN/GTIN via Open Food Facts / Open Beauty Facts (grátis, sem chave).

Não burla CAPTCHA nem faz scraping em massa: o usuário abre a nota no Chrome virtual, resolve qualquer
verificação da SEFAZ manualmente e aciona a leitura da página aberta, ou importa o XML/HTML baixado.
"""
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
import http.client
import ipaddress
import json
import os
import re
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

import busca

PORTAIS_UF = {
    "12": "https://www.sefaznet.ac.gov.br/nfce/consulta",
    "27": "https://nfce.sefaz.al.gov.br/portalNFCE/",
    "13": "https://sistemas.sefaz.am.gov.br/nfceweb/formConsulta.do",
    "29": "https://nfe.sefaz.ba.gov.br/servicos/nfce/default.aspx",
    "23": "https://nfce.sefaz.ce.gov.br/pages/consultaNota.jsf",
    "53": "https://dec.fazenda.df.gov.br/nfce/",
    "32": "https://app.sefaz.es.gov.br/ConsultaNFCe/",
    "52": "https://nfeweb.sefaz.go.gov.br/nfeweb/sites/nfce/danfeNFCe",
    "21": "https://www.nfce.sefaz.ma.gov.br/portal/consultarnfce.jsp",
    "51": "https://www.sefaz.mt.gov.br/nfce/consultanfce",
    "50": "https://www.dfe.ms.gov.br/nfce/consulta/",
    "31": "https://portalsped.fazenda.mg.gov.br/portalnfce",
    "15": "https://appnfc.sefa.pa.gov.br/portal/view/consultas/nfce/consultanfce.seam",
    "25": "https://www.sefaz.pb.gov.br/nfce",
    "41": "https://www.fazenda.pr.gov.br/nfce/consulta",
    "26": "https://nfce.sefaz.pe.gov.br/nfce/consulta",
    "22": "https://www.sefaz.pi.gov.br/nfce/consulta",
    "33": "https://consultadfe.fazenda.rj.gov.br/consultaNFCe/paginas/consultaQRCode.faces",
    "24": "https://nfce.set.rn.gov.br/consultarNFCe.aspx",
    "43": "https://www.sefaz.rs.gov.br/NFCE/NFCE-COM.aspx",
    "11": "https://www.nfce.sefin.ro.gov.br/consultanfce/consulta.jsp",
    "14": "https://www.sefaz.rr.gov.br/nfce/servlet/wp_consulta_nfce",
    "42": "https://sat.sef.sc.gov.br/nfce/consulta",
    "35": "https://www.nfce.fazenda.sp.gov.br/NFCeConsultaPublica/Paginas/ConsultaPublica.aspx",
    "28": "https://www.nfce.se.gov.br/portal/portalNoticias.jsp",
    "17": "https://www.sefaz.to.gov.br/nfce/consulta",
}
PORTAL_NFE_NACIONAL = "https://www.nfe.fazenda.gov.br/portal/consultaRecaptcha.aspx?tipoConsulta=resumo&tipoConteudo=7PhJ+gAVw2g="

PALAVRAS_ITEM = (
    "pano copa", "pano de prato", "jarra", "pote", "potes", "conj.potes", "conjunto de potes",
    "panela", "frigideira", "copo", "copos", "taca", "taça", "prato", "talher", "garfo", "faca",
    "colher", "toalha", "travesseiro", "lencol", "lençol", "cobertor", "edredom", "lampada", "lâmpada",
    "cabo ", "adaptador", "carregador", "extensao", "extensão", "regua", "régua", "tomada", "fone ",
    "ferramenta", "chave de fenda", "martelo", "alicate", "balde", "vassoura", "rodo", "cabide",
    "organizador", "caixa plast", "lixeira", "escorredor", "forma ", "assadeira", "garrafa term",
    "garrafa térm", "mop ", "tapete", "cortina", "vaso ", "tesoura", "pilha recarreg",
    "notebook", "monitor", "teclado", "mouse", "ssd", "hd externo", "roteador", "impressora",
    "smartphone", "celular", "tablet", "smartwatch", "relogio", "relógio", "televis", "smart tv",
    "geladeira", "fogao", "fogão", "microondas", "micro-ondas", "air fryer", "airfryer", "cafeteira",
    "liquidificador", "aspirador", "furadeira", "parafusadeira", "ventilador", "ar condicionado",
    "cadeira", "mesa ", "sofa", "sofá", "colchao", "colchão", "armario", "armário", "estante",
    "mochila", "mala ", "bicicleta", "camera", "câmera", "caixa de som", "fechadura", "interruptor",
    "sensor ", "placa ", "memoria ram", "memória ram", "gabinete", "fonte atx", "nobreak",
)

PALAVRAS_CONSUMIVEL = (
    "racao", "ração", "petisco", "areia higien", "tapete higien", "detergente", "sabao", "sabão",
    "amaciante", "desinfetante", "agua sanitaria", "água sanitária", "papel higien", "papel toalha",
    "guardanapo", "shampoo", "xampu", "condicionador", "sabonete", "creme dental", "pasta de dente",
    "desodorante", "protetor solar", "fralda", "lenco umed", "lenço umed", "cafe ", "café ",
    "leite ", "arroz", "feijao", "feijão", "macarrao", "macarrão", "azeite", "oleo ", "óleo ",
    "acucar", "açúcar", "farinha", "biscoito", "chocolate", "refrigerante", "cerveja", "vinho ",
    "suco ", "agua mineral", "água mineral", "whey", "creatina", "vitamina", "suplemento",
    "comprimido", "capsula", "cápsula", "pomada", "colirio", "colírio", "xarope", "remedio",
    "remédio", "medicamento", "pilha alcalina", "cartucho tinta", "toner ", "filtro de agua",
    "filtro de água", "refil ", "saco de lixo", "esponja", "alcool", "álcool",
)

SIGLAS_CURTAS = {"KG", "G", "MG", "ML", "L", "UN", "CX", "PC", "PCT", "LT", "GF", "LED", "USB", "HDMI", "UV", "TV", "HD", "SSD", "PET", "BOV", "FGO", "SC", "RS", "PR", "SP", "RJ", "MG"}
PREPOSICOES = {"de", "da", "do", "das", "dos", "e", "em", "com", "sem", "para", "por", "a", "ao", "na", "no"}
UNIDADES_DISCRETAS = {"UN", "UND", "UNID", "CX", "PC", "PÇ", "PCT", "FR", "LT", "GF", "FD", "DZ", "PT", "EMB", "BD", "SC"}
URL_NOTA_RE = re.compile(r"(nfce|nfe|sefaz|sef\.|fazenda\.|sat\.sef|svrs|dfe\.|sefin|sefa\.|danfe)", re.I)

# 1.228.1: a API v3 das bases abertas (a v2 está marcada como antiga). Com product_type=all, um pedido só procura nas quatro:
# o Open Food Facts responde ou manda para a base certa, e o product_type diz qual foi. A versão fica presa na 3.6.
EAN_API = ("https://world.openfoodfacts.org/api/v3.6/product/{ean}?product_type=all&fields=product_type,product_name,"
           "product_name_pt,brands,quantity,categories_tags,image_front_url,image_url")
EAN_BASES = {"food": "Open Food Facts", "beauty": "Open Beauty Facts", "product": "Open Products Facts", "petfood": "Open Pet Food Facts"}
# 1.212.0 (o dono: "Ler NFCe ver se tem como pegar imagem do produto"): a NFC-e não traz foto; as bases abertas e a SI5
# Global trazem o endereço de uma, pelo código de barras. Só https, até 400 letras.
IMG_URL_RE = re.compile(r"^https://[^\s\"'<>]{8,392}$")


def imagem_url(v) -> str:
    u = str(v or "").strip()
    return u if IMG_URL_RE.match(u) else ""


def _sa(s) -> str:
    s = unicodedata.normalize("NFKD", str(s or "").lower())
    return " ".join("".join(c for c in s if not unicodedata.combining(c)).split())


def regras_ignorar(v) -> list:
    """1.212.0 (o dono: "deixar fora alguns ncms e tipos por padrão, tipo alface, nunca vou querer controlar"): a lista do
    Nunca controlar: um NCM (de 2 a 8 números: vale para os que começam com ele), um EAN (1.214.0: de 12 a 14 números, o
    código de barras inteiro) ou um pedaço do nome. Até 100, cada um com até 60 letras, sem repetir."""
    out = []
    for x in v if isinstance(v, list) else []:
        t = " ".join(str(x or "").split())[:60]
        so = re.sub(r"[\s.]", "", t)
        t = so if so.isdigit() else t
        if (t.isdigit() and (2 <= len(t) <= 8 or 12 <= len(t) <= 14)) or (not t.isdigit() and len(_sa(t)) >= 2):
            if _sa(t) not in {_sa(y) for y in out}:
                out.append(t)
    return out[:100]


def ignorado(it, regras) -> str:
    """A regra do Nunca controlar que pega este item da nota ('' se nenhuma)."""
    ncm = re.sub(r"\D", "", str((it or {}).get("ncm") or ""))
    ean = re.sub(r"\D", "", str((it or {}).get("ean") or ""))
    nomes = " | ".join(_sa((it or {}).get(k)) for k in ("nome", "nome_original"))
    for r in regras or []:
        if r.isdigit() and len(r) >= 12:  # 1.214.0: o EAN, o código inteiro
            if ean and ean.lstrip("0") == r.lstrip("0"):
                return r
        elif r.isdigit():
            if ncm and ncm.startswith(r):
                return r
        elif re.search(r"(?<![a-z0-9])" + re.escape(_sa(r)), nomes):
            return r
    return ""


def marcar_ignorados(itens, regras) -> int:
    n = 0
    for it in itens or []:
        r = ignorado(it, regras)
        if r:
            it["ignorado"] = r
            n += 1
        else:
            it.pop("ignorado", None)
    return n
SI5_API = os.environ.get("INV_SI5_API", "https://global.si5.com.br/api").rstrip("/")
# 1.211.0 (o dono: "Deixar guardando o ean por 150 dias, e esses dias devem se renovar se eu usar de novo o mesmo ean da base
# local"): o achado fica 150 dias, e cada uso do mesmo EAN conta os 150 dias de novo (_renovar)
EAN_CACHE_TTL = 150 * 86400
EAN_CACHE_MISS_TTL = 86400  # 1 dia para não achados (evita travar por timeout pontual)
EAN_LOCK = threading.Lock()


class SI5Error(Exception):
    def __init__(self, status: int, msg: str):
        super().__init__(msg)
        self.status = status
        self.msg = msg


def ean_valido(cod) -> str:
    """Confere se um código é um GTIN/EAN válido (8, 12, 13 ou 14 dígitos com dígito verificador GS1).
    Normaliza GTIN-14 com zero à esquerda (ex.: 0789… usado na SEFAZ) para EAN-13."""
    dig = re.sub(r"\D", "", str(cod or ""))
    if len(dig) not in (8, 12, 13, 14) or dig == "0" * len(dig):
        return ""
    soma = 0
    for i, ch in enumerate(reversed(dig[:-1])):
        soma += int(ch) * (3 if i % 2 == 0 else 1)
    dv = (10 - (soma % 10)) % 10
    if dv != int(dig[-1]):
        return ""
    if len(dig) == 14 and dig.startswith("0"):
        return dig[1:]
    return dig


def _url_segura(url):
    p = urllib.parse.urlparse(url)
    if p.scheme not in ("http", "https") or not p.hostname:
        raise ValueError("Endereço inválido. Cole um link http:// ou https:// da nota fiscal.")
    host = p.hostname.lower().strip("[]")
    if host in ("localhost", "127.0.0.1", "::1", "0.0.0.0") or host.endswith((".local", ".internal")):
        raise ValueError("Endereço local não é aceito.")
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
            raise ValueError("Endereço de rede interna não é aceito.")
    except ValueError as e:
        if "rede interna" in str(e):
            raise
    return url


def normalizar_destino(texto):
    """Recebe o link do QR Code ou a chave de acesso de 44 dígitos (NF-e 55 ou NFC-e 65) e devolve {url, chave, modelo}."""
    t = " ".join(str(texto or "").split())
    if not t:
        raise ValueError("Cole o link do QR Code ou os 44 números da nota.")
    if re.match(r"^https?://", t, re.I):
        url = _url_segura(t)
        m = re.search(r"(\d{44})", url)
        chave = m.group(1) if m else ""
        modelo = chave[20:22] if len(chave) == 44 else ("55" if "nfe.fazenda.gov.br" in url.lower() else "")
        return {"url": url, "chave": chave, "modelo": modelo}
    dig = re.sub(r"\D", "", t)
    if len(dig) == 44:
        uf, modelo = dig[:2], dig[20:22]
        if modelo == "55":
            return {"url": PORTAL_NFE_NACIONAL, "chave": dig, "modelo": "55"}
        return {"url": PORTAIS_UF.get(uf, PORTAL_NFE_NACIONAL), "chave": dig, "modelo": modelo}
    raise ValueError("Cole o link inteiro do QR Code (https://…) ou os 44 números da nota.")


def _num_br(txt):
    s = re.sub(r"[^\d.,-]", "", str(txt or ""))
    if not s:
        return None
    if "," in s:
        s = s.replace(".", "").replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def limpar_nome(nome):
    """Transforma nomes em CAIXA ALTA de cupom fiscal em texto legível, preservando siglas e medidas."""
    t = " ".join(str(nome or "").split())
    if not t:
        return ""
    letras = [c for c in t if c.isalpha()]
    if not letras or sum(1 for c in letras if c.isupper()) / len(letras) < 0.75:
        return t[:140]
    palavras = t.split(" ")
    out = []
    for i, w in enumerate(palavras):
        limpa = re.sub(r"[^A-Za-zÀ-ÿ0-9]", "", w)
        up = limpa.upper()
        if up in SIGLAS_CURTAS or re.match(r"^\d+[A-Z]{1,3}$", up):
            out.append(w.upper())
        elif i > 0 and w.lower() in PREPOSICOES:
            out.append(w.lower())
        else:
            out.append(w.capitalize())
    return " ".join(out)[:140]


def sugerir_destino(nome, modelo=""):
    s = " " + str(nome or "").lower() + " "
    if str(modelo or "") == "55":
        for kw in PALAVRAS_CONSUMIVEL:
            if kw in s:
                return "consumivel"
        return "item"
    for kw in PALAVRAS_ITEM:
        if kw in s:
            return "item"
    return "consumivel"


_PAG_MEIOS = {
    "01": ("dinheiro", "Dinheiro"), "1": ("dinheiro", "Dinheiro"),
    "02": ("cheque", "Cheque"), "2": ("cheque", "Cheque"),
    "03": ("credito", "Cartão de crédito"), "3": ("credito", "Cartão de crédito"),
    "04": ("debito", "Cartão de débito"), "4": ("debito", "Cartão de débito"),
    "10": ("vale", "Vale alimentação"), "11": ("vale", "Vale refeição"),
    "17": ("pix", "PIX"), "20": ("pix", "PIX"),
}
_PAG_BANDEIRAS = {
    "01": "Visa", "1": "Visa", "02": "Mastercard", "2": "Mastercard",
    "03": "American Express", "04": "Sorocred", "05": "Diners Club",
    "06": "Elo", "07": "Hipercard", "08": "Aura", "09": "Cabal",
}


def _normalizar_pagamento(meio_txt="", band_txt=""):
    m = " ".join(str(meio_txt or "").split())
    b = " ".join(str(band_txt or "").split())
    meio, rot = "", ""
    m_cod = re.match(r"^(\d{1,2})\b", m)
    if m_cod and m_cod.group(1) in _PAG_MEIOS:
        meio, rot = _PAG_MEIOS[m_cod.group(1)]
    else:
        ml = m.lower()
        if "crédito" in ml or "credito" in ml:
            meio, rot = "credito", "Cartão de crédito"
        elif "débito" in ml or "debito" in ml:
            meio, rot = "debito", "Cartão de débito"
        elif "pix" in ml or "instantân" in ml or "instantan" in ml:
            meio, rot = "pix", "PIX"
        elif "dinheiro" in ml:
            meio, rot = "dinheiro", "Dinheiro"
        elif "vale" in ml:
            meio, rot = "vale", "Vale"
    band = ""
    b_cod = re.match(r"^(\d{1,2})\b", b)
    if b_cod and b_cod.group(1) in _PAG_BANDEIRAS:
        band = _PAG_BANDEIRAS[b_cod.group(1)]
    elif b and not re.match(r"^99\b", b):
        band = re.sub(r"^\d+\s*-\s*", "", b).strip()[:30]
    if rot and band and meio in ("credito", "debito"):
        rot = f"{rot} ({band})"
    return {"meio": meio, "rotulo": rot}


def _formatar_chave(ch):
    dig = re.sub(r"\D", "", str(ch or ""))
    return dig if len(dig) == 44 else ""


def _agrupar_itens(itens):
    agrupados, por_chave = [], {}
    for it in itens:
        cod = str(it.get("ean") or it.get("codigo") or "").strip()
        un = str(it.get("un") or "UN").upper().strip() or "UN"
        pu = round(float(it.get("preco_unit") or 0), 4)
        chave = (cod, str(it.get("nome_original") or "").upper(), un, pu) if cod and un in UNIDADES_DISCRETAS else None
        if chave and chave in por_chave:
            dest = por_chave[chave]
            dest["qtd"] = round(dest["qtd"] + float(it["qtd"]), 3)
            dest["preco_total"] = round(dest["preco_total"] + float(it["preco_total"]), 2)
        else:
            copia = dict(it)
            agrupados.append(copia)
            if chave:
                por_chave[chave] = copia
    return agrupados


def _finalizar_item(nome_orig, codigo="", ean="", qtd=1.0, un="UN", preco_unit=0.0, preco_total=0.0, modelo="", ncm=""):
    orig = " ".join(str(nome_orig or "").split())
    if not orig:
        return None
    orig, saiu = busca.sem_ids(orig)  # 1.216.0: muita loja escreve o IMEI ou a série no nome do produto
    orig = orig or "Item da nota"
    q = round(float(qtd), 3) if qtd and qtd > 0 else 1.0
    if q == int(q):
        q = int(q)
    pu = round(float(preco_unit or 0), 2)
    pt = round(float(preco_total or 0), 2)
    if not pt and pu:
        pt = round(pu * float(q), 2)
    if not pu and pt and q:
        pu = round(pt / float(q), 2)
    ean_ok = ean_valido(ean) or ean_valido(codigo)
    return {
        "nome": limpar_nome(orig),
        "nome_original": orig[:160],
        "codigo": str(codigo or "").strip()[:40],
        "ean": ean_ok,
        "qtd": q,
        "un": (str(un or "UN").strip().upper() or "UN")[:10],
        "preco_unit": pu,
        "preco_total": pt,
        "destino": sugerir_destino(orig, modelo=modelo),
        **({"tirei": saiu} if saiu else {}),  # o que saiu do nome, para a tela dizer; não vai para a nota guardada
        **({"ncm": re.sub(r"\D", "", str(ncm))[:8]} if re.sub(r"\D", "", str(ncm or "")) else {}),
    }


def parse_xml(conteudo):
    """Lê um XML oficial de NF-e ou NFC-e (nfeProc / NFe / infNFe)."""
    txt = str(conteudo or "").strip()
    if "<!DOCTYPE" in txt.upper() or "<!ENTITY" in txt.upper():
        raise ValueError("XML com declarações externas não é aceito.")
    try:
        raiz = ET.fromstring(txt)
    except ET.ParseError as e:
        raise ValueError("Não consegui ler este XML. Baixe o arquivo da nota de novo.") from e

    def tag(el):
        return el.tag.rsplit("}", 1)[-1] if isinstance(el.tag, str) else ""

    def achar(el, caminho):
        atual = el
        for parte in caminho.split("/"):
            if atual is None:
                return None
            atual = next((c for c in atual if tag(c) == parte), None)
        return atual

    def txt_de(el, caminho):
        n = achar(el, caminho)
        return " ".join((n.text or "").split()) if n is not None and n.text else ""

    inf = next((el for el in raiz.iter() if tag(el) == "infNFe"), None)
    if inf is None:
        raise ValueError("Este XML não é de uma nota fiscal.")

    chave = _formatar_chave(str(inf.attrib.get("Id") or "").removeprefix("NFe"))
    emit = achar(inf, "emit")
    ide = achar(inf, "ide")
    tot = achar(inf, "total/ICMSTot")
    emitente = txt_de(emit, "xFant") or txt_de(emit, "xNome")
    cnpj = txt_de(emit, "CNPJ")
    if len(cnpj) == 14:
        cnpj = f"{cnpj[:2]}.{cnpj[2:5]}.{cnpj[5:8]}/{cnpj[8:12]}-{cnpj[12:]}"
    dh = txt_de(ide, "dhEmi") or txt_de(ide, "dEmi")
    data_br = f"{dh[8:10]}/{dh[5:7]}/{dh[:4]}" if re.match(r"^\d{4}-\d{2}-\d{2}", dh) else dh[:10]
    numero = txt_de(ide, "nNF")
    serie = txt_de(ide, "serie")
    modelo = txt_de(ide, "mod") or (chave[20:22] if len(chave) == 44 else "")
    total = _num_br(txt_de(tot, "vNF")) or 0.0
    pag = achar(inf, "pag/detPag")
    pagamento = _normalizar_pagamento(txt_de(pag, "tPag"), txt_de(pag, "card/tBand")) if pag is not None else {"meio": "", "rotulo": ""}

    itens = []
    for det in (c for c in inf if tag(c) == "det"):
        prod = achar(det, "prod")
        if prod is None:
            continue
        ean = txt_de(prod, "cEAN")
        if ean.upper() == "SEM GTIN":
            ean = ""
        item = _finalizar_item(
            txt_de(prod, "xProd"),
            codigo=txt_de(prod, "cProd"),
            ean=ean,
            qtd=_num_br(txt_de(prod, "qCom")) or 1.0,
            un=txt_de(prod, "uCom") or "UN",
            preco_unit=_num_br(txt_de(prod, "vUnCom")) or 0.0,
            preco_total=_num_br(txt_de(prod, "vProd")) or 0.0,
            modelo=modelo,
            ncm=txt_de(prod, "NCM"),
        )
        if item:
            itens.append(item)
    if not itens:
        raise ValueError("Nenhum item encontrado no XML da nota.")
    itens = _agrupar_itens(itens)
    if not total:
        total = round(sum(i["preco_total"] for i in itens), 2)
    return {
        "origem": "xml",
        "modelo": modelo,
        "emitente": limpar_nome(emitente) or "Estabelecimento",
        "cnpj": cnpj,
        "data": data_br,
        "numero": numero,
        "serie": serie,
        "chave": chave,
        "total": round(total, 2),
        "pagamento": pagamento,
        "qtd_linhas": len(itens),
        "itens": itens,
    }


_VOID_TAGS = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"}


class _ParserDanfeHtml(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.emitente = ""
        self.chave = ""
        self.total = None
        self.itens = []
        self.texto_tudo = []
        self._em_script = False
        self._pilha = []
        self._em_tabela = False
        self._tab_prof = 0
        self._tr_atual = None
        self._span_alvo = None
        self._buf = []

    def _tem_classe(self, attrs, *nomes):
        cls = set((attrs.get("class") or "").split())
        return any(n in cls for n in nomes)

    def handle_starttag(self, tag, attrs_list):
        attrs = dict(attrs_list)
        t = tag.lower()
        if t in ("script", "style"):
            self._em_script = True
            return
        if t in _VOID_TAGS:
            return
        self._pilha.append(t)
        aid = attrs.get("id") or ""
        if t == "table" and (aid in ("tabResult", "myTable") or "tabResult" in aid):
            self._em_tabela = True
            self._tab_prof = len(self._pilha)
        elif t == "tr" and (self._em_tabela or aid.lower().startswith("item")):
            self._tr_atual = {"nome": "", "cod": "", "qtd": "", "un": "", "unit": "", "valor": ""}
        elif self._tr_atual is not None and t in ("span", "td"):
            if self._tem_classe(attrs, "txtTit", "txtTit2") and not self._tr_atual["nome"]:
                self._span_alvo, self._buf = "nome", []
            elif self._tem_classe(attrs, "RCod"):
                self._span_alvo, self._buf = "cod", []
            elif self._tem_classe(attrs, "Rqtd"):
                self._span_alvo, self._buf = "qtd", []
            elif self._tem_classe(attrs, "RUN"):
                self._span_alvo, self._buf = "un", []
            elif self._tem_classe(attrs, "RvlUnit"):
                self._span_alvo, self._buf = "unit", []
            elif self._tem_classe(attrs, "valor"):
                self._span_alvo, self._buf = "valor", []
        elif not self.emitente and (aid == "u20" or self._tem_classe(attrs, "txtTopo")):
            self._span_alvo, self._buf = "emitente", []
        elif not self.chave and self._tem_classe(attrs, "chave"):
            self._span_alvo, self._buf = "chave", []
        elif self.total is None and self._tem_classe(attrs, "txtMax"):
            self._span_alvo, self._buf = "total", []

    def handle_endtag(self, tag):
        t = tag.lower()
        if t in ("script", "style"):
            self._em_script = False
            return
        if t in _VOID_TAGS:
            return
        if self._span_alvo and t in ("span", "div", "td"):
            val = " ".join("".join(self._buf).split())
            if self._span_alvo == "emitente" and val:
                self.emitente = val
            elif self._span_alvo == "chave" and val:
                self.chave = _formatar_chave(val) or self.chave
            elif self._span_alvo == "total" and val:
                self.total = _num_br(val)
            elif self._tr_atual is not None and self._span_alvo in self._tr_atual and val:
                self._tr_atual[self._span_alvo] = val
            self._span_alvo, self._buf = None, []
        if t == "tr" and self._tr_atual is not None:
            r = self._tr_atual
            if r["nome"]:
                self.itens.append(r)
            self._tr_atual = None
        if self._em_tabela and len(self._pilha) == self._tab_prof and t == "table":
            self._em_tabela = False
        if self._pilha:
            self._pilha.pop()

    def handle_data(self, data):
        if self._em_script:
            return
        if self._span_alvo:
            self._buf.append(data)
        if data.strip():
            self.texto_tudo.append(data.strip())


class _ParserNfePortalHtml(HTMLParser):
    """Lê o HTML da consulta pública de NF-e (modelo 55) do Portal Nacional (nfe.fazenda.gov.br — #Prod)."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.itens = []
        self.pares = []  # (label, span_val) globais para emitente/cnpj/data/total/chave
        self._em_script = False
        self._em_prod = False
        self._prod_prof = 0
        self._pilha = []
        self._modo_tab = ""  # "toggle" | "toggable"
        self._tab_prof = 0
        self._atual = None
        self._td_alvo = None
        self._em_label = False
        self._em_span = False
        self._lbl_buf = []
        self._val_buf = []
        self._ultimo_lbl = ""

    def handle_starttag(self, tag, attrs_list):
        attrs = dict(attrs_list)
        t = tag.lower()
        if t in ("script", "style"):
            self._em_script = True
            return
        if t in _VOID_TAGS:
            return
        self._pilha.append(t)
        aid = attrs.get("id") or ""
        cls = set((attrs.get("class") or "").split())
        if aid == "Prod":
            self._em_prod = True
            self._prod_prof = len(self._pilha)
        if t == "table" and self._em_prod:
            if "toggle" in cls:
                self._modo_tab, self._tab_prof = "toggle", len(self._pilha)
                self._atual = {"nome": "", "qtd": "", "un": "", "valor": "", "codigo": "", "ean": "", "unit": "", "ncm": ""}
            elif "toggable" in cls and self.itens:
                self._modo_tab, self._tab_prof = "toggable", len(self._pilha)
                self._atual = self.itens[-1]
        elif self._modo_tab == "toggle" and self._atual is not None and t == "td":
            for c, campo in (("fixo-prod-serv-descricao", "nome"), ("fixo-prod-serv-qtd", "qtd"),
                             ("fixo-prod-serv-uc", "un"), ("fixo-prod-serv-vb", "valor")):
                if c in cls:
                    self._td_alvo, self._val_buf = campo, []
                    break
        elif t == "label":
            self._em_label, self._lbl_buf = True, []
        elif t == "span" and not self._td_alvo:
            self._em_span, self._val_buf = True, []

    def handle_endtag(self, tag):
        t = tag.lower()
        if t in ("script", "style"):
            self._em_script = False
            return
        if t in _VOID_TAGS:
            return
        if t == "td" and self._td_alvo and self._atual is not None:
            val = " ".join("".join(self._val_buf).split())
            if val:
                self._atual[self._td_alvo] = val
            self._td_alvo, self._val_buf = None, []
        elif t == "label" and self._em_label:
            self._ultimo_lbl = " ".join("".join(self._lbl_buf).split())
            self._em_label, self._lbl_buf = False, []
        elif t == "span" and self._em_span:
            val = " ".join("".join(self._val_buf).split())
            self._em_span, self._val_buf = False, []
            if self._ultimo_lbl and val:
                lbl_l = self._ultimo_lbl.lower()
                if self._modo_tab == "toggable" and self._atual is not None:
                    if "ean comercial" in lbl_l:
                        self._atual["ean"] = val
                    elif "ean tribut" in lbl_l and (not self._atual.get("ean") or str(self._atual.get("ean")).upper() == "SEM GTIN"):
                        self._atual["ean"] = val
                    elif "código do produto" in lbl_l or "codigo do produto" in lbl_l:
                        self._atual["codigo"] = val
                    elif "código ncm" in lbl_l or "codigo ncm" in lbl_l or lbl_l == "ncm":  # 1.223.0: para o Nunca controlar
                        self._atual["ncm"] = val
                    elif "valor unitário de comercialização" in lbl_l or "valor unitario de comercializacao" in lbl_l:
                        self._atual["unit"] = val
                else:
                    self.pares.append((lbl_l, val))
                self._ultimo_lbl = ""
        if t == "table" and self._modo_tab and len(self._pilha) == self._tab_prof:
            if self._modo_tab == "toggle" and self._atual and self._atual["nome"]:
                self.itens.append(self._atual)
            self._modo_tab, self._atual = "", None
        if self._em_prod and len(self._pilha) == self._prod_prof:
            self._em_prod = False
        if self._pilha:
            self._pilha.pop()

    def handle_data(self, data):
        if self._em_script:
            return
        if self._td_alvo or self._em_span:
            self._val_buf.append(data)
        elif self._em_label:
            self._lbl_buf.append(data)


def parse_html(html, url=""):
    """Lê o HTML renderizado de uma página pública de NFC-e (XSLT 2.07) ou NF-e (Portal Nacional)."""
    bruto = str(html or "")
    if not bruto.strip():
        raise ValueError("A página aberta está vazia.")
    p = _ParserDanfeHtml()
    p.feed(bruto)
    texto = " ".join(p.texto_tudo)

    modelo = ""
    emitente = p.emitente
    chave = p.chave
    total_html = p.total
    cnpj_extra, data_extra, num_extra, ser_extra = "", "", "", ""
    pag_meio_txt, pag_band_txt = "", ""
    itens = []
    for r in p.itens:
        m_cod = re.search(r"(\d+)", r["cod"])
        m_qtd = re.search(r"(\d[\d.,]*)", r["qtd"])
        un = re.sub(r"^UN\s*:\s*", "", r["un"], flags=re.I).strip() or "UN"
        m_unit = re.search(r"(\d[\d.,]*)", r["unit"])
        m_val = re.search(r"(\d[\d.,]*)", r["valor"])
        item = _finalizar_item(
            r["nome"],
            codigo=m_cod.group(1) if m_cod else "",
            qtd=_num_br(m_qtd.group(1)) if m_qtd else 1.0,
            un=un,
            preco_unit=_num_br(m_unit.group(1)) if m_unit else 0.0,
            preco_total=_num_br(m_val.group(1)) if m_val else 0.0,
            modelo="65",
        )
        if item:
            itens.append(item)

    if itens:
        modelo = "65"
    else:
        # Tenta o formato detalhado (Portal Nacional da NF-e 55 e consulta detalhada da NFC-e 65, ex.: SC)
        pn = _ParserNfePortalHtml()
        pn.feed(bruto)
        if pn.itens:
            modelo_pn = ""
            for lbl, val in pn.pares:
                if not emitente and ("nome / razão social" in lbl or "nome / razao social" in lbl or "nome fantasia" in lbl):
                    emitente = val
                elif not cnpj_extra and lbl == "cnpj":
                    cnpj_extra = val
                elif not data_extra and ("data de emissão" in lbl or "data de emissao" in lbl):
                    data_extra = val[:10]
                elif not num_extra and lbl in ("número", "numero"):
                    num_extra = val
                elif not ser_extra and lbl in ("série", "serie"):
                    ser_extra = val
                elif not modelo_pn and lbl == "modelo" and val.strip() in ("55", "65"):
                    modelo_pn = val.strip()
                elif total_html is None and (
                    "valor total da nfe" in lbl or "valor total da nf-e" in lbl or "valor total da nota fiscal" in lbl
                ):
                    total_html = _num_br(val)
                elif not chave and "chave de acesso" in lbl:
                    chave = _formatar_chave(val)
                elif not pag_meio_txt and "meio de pagamento" in lbl:
                    pag_meio_txt = val
                elif not pag_band_txt and "bandeira" in lbl:
                    pag_band_txt = val
            modelo = modelo_pn or (chave[20:22] if len(chave) == 44 else "") or "55"
            for r in pn.itens:
                ean = "" if str(r.get("ean") or "").upper() == "SEM GTIN" else r.get("ean") or ""
                item = _finalizar_item(
                    r["nome"],
                    codigo=r.get("codigo") or "",
                    ean=ean,
                    qtd=_num_br(r.get("qtd")) or 1.0,
                    un=r.get("un") or "UN",
                    preco_unit=_num_br(r.get("unit")) or 0.0,
                    preco_total=_num_br(r.get("valor")) or 0.0,
                    modelo=modelo,
                    ncm=r.get("ncm") or "",
                )
                if item:
                    itens.append(item)

    if not itens:
        baixo = texto.lower()
        if any(k in baixo for k in ("captcha", "não sou um robô", "nao sou um robo", "recaptcha", "hcaptcha", "verificação", "digite o código")):
            raise ValueError("A página ainda pede a verificação. Resolva no Chrome virtual, espere os itens aparecerem e toque em Ler nota aberta.")
        if "nfe.fazenda.gov.br" in str(url or "").lower() or ("dados da nf-e" in baixo and "produtos e serviços" in baixo):
            raise ValueError("No Chrome virtual, abra Produtos e Serviços e toque em Ler nota aberta. Ou importe o XML da nota.")
        raise ValueError("Não achei os itens na página aberta. Abra a nota no Chrome virtual e espere a lista aparecer.")

    itens = _agrupar_itens(itens)
    m_cnpj = re.search(r"CNPJ\s*:\s*([\d./-]+)", texto, re.I)
    m_data = re.search(r"Emiss[ãa]o\s*:\s*(\d{2}/\d{2}/\d{4})", texto, re.I)
    m_num = re.search(r"N[úu]mero\s*:\s*(\d+)", texto, re.I)
    m_ser = re.search(r"S[ée]rie\s*:\s*(\d+)", texto, re.I)
    if not chave:
        m_ch = re.search(r"(\d{4}(?:\s*\d{4}){10})", texto) or re.search(r"(\d{44})", str(url or ""))
        if m_ch:
            chave = _formatar_chave(m_ch.group(1))
    if not modelo and len(chave) == 44:
        modelo = chave[20:22]
    if not pag_meio_txt:
        m_pag = re.search(r"Forma\s+de\s+pagamento\s*:?\s*([^\n]+)", texto, re.I)
        if m_pag:
            pag_meio_txt = m_pag.group(1)[:60]
    pagamento = _normalizar_pagamento(pag_meio_txt, pag_band_txt)
    total = total_html if total_html is not None else round(sum(i["preco_total"] for i in itens), 2)
    return {
        "origem": "html",
        "modelo": modelo,
        "emitente": limpar_nome(emitente) or "Estabelecimento",
        "cnpj": cnpj_extra or (m_cnpj.group(1) if m_cnpj else ""),
        "data": data_extra or (m_data.group(1) if m_data else ""),
        "numero": num_extra or (m_num.group(1) if m_num else ""),
        "serie": ser_extra or (m_ser.group(1) if m_ser else ""),
        "chave": chave,
        "total": round(float(total), 2),
        "pagamento": pagamento,
        "qtd_linhas": len(itens),
        "itens": itens,
    }


def parse_conteudo(conteudo, url=""):
    txt = str(conteudo or "").lstrip("\ufeff \t\r\n")
    if not txt:
        raise ValueError("Nenhum conteúdo recebido da nota.")
    inicio = txt[:600].lower()
    if "<nfeproc" in inicio or "<infnfe" in inicio or (inicio.startswith("<?xml") and "<html" not in inicio and "<!doctype" not in inicio):
        return parse_xml(txt)
    return parse_html(txt, url=url)


# ---------- Identificação por EAN/GTIN (SI5 Global + Open Food/Beauty/Products/Pet Facts) ----------
def _categoria_off(tags, fonte):
    if fonte == "Open Beauty Facts":
        return "c-higiene"
    if fonte == "Open Pet Food Facts":
        return "c-pets"
    t = " ".join(str(x).lower() for x in (tags or []))
    if any(k in t for k in ("clean", "deterg", "limp", "laundry", "dish")):
        return "c-limpeza"
    if any(k in t for k in ("hygiene", "soap", "shampoo", "tooth", "cosmet", "body-care")):
        return "c-higiene"
    if any(k in t for k in ("pet", "dog", "cat-food")):
        return "c-pets"
    if any(k in t for k in ("supplement", "vitamin", "medicine", "pharma")):
        return "c-farmacia"
    return "c-despensa"


def _categoria_si5(cat, nome=""):
    t = f"{cat or ''} {nome or ''}".lower()
    if any(k in t for k in ("limpez", "deterg", "desinf", "amaciant", "sabão em pó", "sabao em po", "alvejant")):
        return "c-limpeza"
    if any(k in t for k in ("higien", "cosmet", "cosmét", "perfum", "shampoo", "xampu", "sabonet", "dental", "fralda")):
        return "c-higiene"
    if any(k in t for k in ("pet", "ração", "racao", "cães", "caes", "gatos", "animal")):
        return "c-pets"
    if any(k in t for k in ("farm", "medicam", "suplement", "vitamin", "saúde", "saude")):
        return "c-farmacia"
    return "c-despensa"


def consultar_si5(ean, token, abrir=None, timeout=5, base_url=None):
    """Consulta um código EAN/GTIN na API SI5 Global (Bearer token).
    Devolve {nome, marca, quantidade, categoria, ncm, imagem_url, fonte} ou None (404).
    Levanta SI5Error em erro de autenticação, cota ou conexão."""
    cod = ean_valido(ean)
    tok = str(token or "").strip()
    if not cod or not tok:
        return None
    base = (base_url or SI5_API).rstrip("/")
    url = f"{base}/produtos/{cod}"
    req = urllib.request.Request(
        url,
        headers={
            "Authorization": f"Bearer {tok}",
            "Accept": "application/json",
            "User-Agent": "InventarIA-HA/1.0",
        },
    )
    fn = abrir or urllib.request.urlopen
    try:
        with fn(req, timeout=timeout) as r:
            dado = json.loads(r.read(2_000_000).decode("utf-8", "replace") or "{}")
    except urllib.error.HTTPError as e:
        if e.code == 404:
            return None
        if e.code in (401, 403):
            raise SI5Error(e.code, "A SI5 Global recusou a chave. Confira em global.si5.com.br.") from e
        if e.code == 429:
            raise SI5Error(429, "O limite diário da SI5 Global foi atingido.") from e
        raise SI5Error(e.code, "A SI5 Global falhou. Tente de novo mais tarde.") from e
    except (urllib.error.URLError, http.client.HTTPException, OSError, TimeoutError) as e:
        raise SI5Error(502, "Não consegui falar com a SI5 Global agora.") from e
    except ValueError as e:
        raise SI5Error(502, "A SI5 Global devolveu uma resposta inválida.") from e
    if isinstance(dado.get("data"), dict):
        dado = dado["data"]
    if not isinstance(dado, dict):
        return None
    nome = " ".join(str(dado.get("produto") or dado.get("descricao") or dado.get("nome") or "").split())
    marca = " ".join(str(dado.get("marca") or "").split())[:60]
    if not nome:
        return None
    if marca and marca.lower() not in nome.lower():
        nome = f"{nome} {marca}"
    nome = nome[:140]
    return {
        "nome": nome,
        "marca": marca,
        "quantidade": "",
        "categoria": _categoria_si5(dado.get("categoria"), nome),
        "ncm": re.sub(r"\D", "", str(dado.get("ncm") or ""))[:12],
        "imagem_url": imagem_url(dado.get("imagem_url") or dado.get("imagem")),
        "fonte": "SI5 Global",
    }


def _montar_nome_ean(prod):
    nome = " ".join(str(prod.get("product_name_pt") or prod.get("product_name") or "").split())
    marca = " ".join(str(prod.get("brands") or "").split(",")[0].split())
    qtd = " ".join(str(prod.get("quantity") or "").split())
    if not nome:
        return ""
    baixo = nome.lower()
    partes = [nome]
    if marca and marca.lower() not in baixo:
        partes.append(marca)
    if qtd and qtd.lower().replace(" ", "") not in baixo.replace(" ", ""):
        partes.append(qtd)
    return " ".join(partes)[:140]


def _produto_aberto(cod, fn, timeout):
    """O produto nas bases abertas ({} se não está lá, com a internet fora ou com a resposta estragada). O código que não
    existe vem como 404; o 429 (muitos pedidos) e o 503 ganham mais uma tentativa."""
    req = urllib.request.Request(EAN_API.format(ean=cod), headers={
        "User-Agent": "InventarIA-HA/1.0 (https://github.com/diegozapella63/inventario-ha)", "Accept": "application/json"})
    for tent in range(2):
        try:
            with fn(req, timeout=timeout) as r:
                dado = json.loads(r.read().decode("utf-8", "replace") or "{}")
        except urllib.error.HTTPError as e:
            if e.code in (429, 503) and tent == 0:
                time.sleep(0.7)
                continue
            return {}
        except (urllib.error.URLError, http.client.HTTPException, OSError, ValueError, TimeoutError):
            return {}
        prod = dado.get("product") if isinstance(dado, dict) and str(dado.get("status") or "").startswith("success") else None
        return prod if isinstance(prod, dict) else {}
    return {}


def consultar_ean(ean, abrir=None, timeout=6, si5_fn=None):
    """Consulta um código EAN/GTIN: tenta primeiro as bases abertas ilimitadas (Open Food/Beauty/Products/Pet Facts)
    e só consome a cota diária da SI5 Global (30/dia) nos produtos não encontrados.
    Devolve {nome, marca, quantidade, categoria, fonte} ou None."""
    cod = ean_valido(ean)
    if not cod:
        return None
    prod = _produto_aberto(cod, abrir or urllib.request.urlopen, timeout)
    nome = _montar_nome_ean(prod)
    if nome:
        fonte = EAN_BASES.get(str(prod.get("product_type") or "food"), "Open Food Facts")
        return {
            "nome": nome,
            "marca": " ".join(str(prod.get("brands") or "").split(",")[0].split())[:60],
            "quantidade": " ".join(str(prod.get("quantity") or "").split())[:40],
            "categoria": _categoria_off(prod.get("categories_tags"), fonte),
            "imagem_url": imagem_url(prod.get("image_front_url") or prod.get("image_url")),
            "fonte": fonte,
        }
    if callable(si5_fn):
        try:
            achado = si5_fn(cod)
            if isinstance(achado, dict) and achado.get("nome"):
                return achado
        except Exception:  # noqa: BLE001
            pass
    return None


def _ler_cache(arq):
    if not arq:
        return {}
    try:
        with open(arq, encoding="utf-8") as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}


def _gravar_cache(arq, d):
    if not arq:
        return
    try:
        os.makedirs(os.path.dirname(arq), exist_ok=True)
        # limita cache a 2000 EANs mais recentes
        if len(d) > 2000:
            ordenado = sorted(d.items(), key=lambda kv: float((kv[1] or {}).get("em") or 0), reverse=True)
            d = dict(ordenado[:2000])
        tmp = f"{arq}.{os.getpid()}.tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(d, f, ensure_ascii=False)
        os.replace(tmp, arq)
    except OSError:
        pass


def _renovar(cache_arq, cods, agora):
    """Conta o prazo de novo para os EANs achados que vieram da base local (o «em» vira agora)."""
    if not cache_arq or not cods:
        return
    with EAN_LOCK:
        cache = _ler_cache(cache_arq)
        mudou = False
        for cod in cods:
            reg = cache.get(cod)
            if isinstance(reg, dict) and reg.get("info") is not None:
                reg["em"] = round(agora)
                mudou = True
        if mudou:
            _gravar_cache(cache_arq, cache)


def buscar_ean_com_cache(ean, cache_arq=None, abrir=None, timeout=6, si5_fn=None):
    """Consulta um único EAN usando o cache local (ean_cache.json) primeiro; se não estiver válido no cache,
    busca nas bases Open Facts e na SI5 Global (se configurada) e salva o resultado no cache."""
    cod = ean_valido(ean)
    if not cod:
        return None
    agora = time.time()
    usa_si5 = callable(si5_fn)
    with EAN_LOCK:
        cache = _ler_cache(cache_arq)
    reg = cache.get(cod)
    if isinstance(reg, dict):
        ttl = EAN_CACHE_TTL if reg.get("info") is not None else EAN_CACHE_MISS_TTL
        if agora - float(reg.get("em") or 0) < ttl and (reg.get("info") is not None or not usa_si5 or reg.get("si5")):
            _renovar(cache_arq, [cod], agora)
            return reg.get("info")
    info = consultar_ean(cod, abrir=abrir, timeout=timeout, si5_fn=si5_fn)
    with EAN_LOCK:
        cache = _ler_cache(cache_arq)
        cache[cod] = {"em": round(agora), "info": info, **({"si5": True} if usa_si5 else {})}
        _gravar_cache(cache_arq, cache)
    return info


def aplicar_cache_ean(itens, cache_arq=None):
    """Aplica nos itens apenas o que já existe na base local de EAN (sem fazer nenhuma consulta externa).
    Devolve quantos itens foram preenchidos pela base local."""
    if not cache_arq or not itens:
        return 0
    agora = time.time()
    with EAN_LOCK:
        cache = _ler_cache(cache_arq)
    achados = 0
    usados = []
    for it in itens:
        if not isinstance(it, dict) or it.get("ean_achado") or it.get("ia_achado"):
            continue
        cod = ean_valido(it.get("ean") or it.get("codigo"))
        if not cod:
            continue
        it["ean"] = cod
        reg = cache.get(cod)
        info = reg.get("info") if isinstance(reg, dict) and agora - float(reg.get("em") or 0) < EAN_CACHE_TTL else None
        if isinstance(info, dict) and info.get("nome"):
            it["nome"] = info["nome"]
            it["ean_achado"] = True
            it["ean_fonte"] = info.get("fonte") or "Open Food Facts"
            if info.get("marca"):
                it["marca"] = info["marca"]
            if info.get("categoria") and it.get("destino") != "item":
                it["cat"] = info["categoria"]
            _foto_e_ncm(it, info)
            achados += 1
            usados.append(cod)
    _renovar(cache_arq, usados, agora)
    return achados


def enriquecer_por_ean(itens, cache_arq=None, abrir=None, timeout=6, si5_fn=None):
    """Completa o nome completo dos itens que possuem EAN válido usando SI5 Global (se configurada) e Open Facts (com cache).
    Devolve quantos itens foram identificados pelo EAN."""
    agora = time.time()
    usa_si5 = callable(si5_fn)
    with EAN_LOCK:
        cache = _ler_cache(cache_arq)
    faltam, usados = [], []
    for it in itens or []:
        cod = ean_valido(it.get("ean") or it.get("codigo"))
        if not cod:
            continue
        it["ean"] = cod
        reg = cache.get(cod)
        if isinstance(reg, dict):
            ttl = EAN_CACHE_TTL if reg.get("info") is not None else EAN_CACHE_MISS_TTL
            if agora - float(reg.get("em") or 0) < ttl and (reg.get("info") is not None or not usa_si5 or reg.get("si5")):
                if reg.get("info") is not None and cod not in usados:
                    usados.append(cod)
                continue
        if cod not in faltam:
            faltam.append(cod)

    _renovar(cache_arq, usados, agora)
    novos = {}
    if faltam:
        with ThreadPoolExecutor(max_workers=min(3, len(faltam))) as pool:
            futs = {pool.submit(consultar_ean, cod, abrir, timeout, si5_fn): cod for cod in faltam[:40]}
            for fut, cod in futs.items():
                try:
                    novos[cod] = fut.result()
                except Exception:  # noqa: BLE001
                    novos[cod] = None
        with EAN_LOCK:
            cache = _ler_cache(cache_arq)
            for cod, info in novos.items():
                cache[cod] = {"em": round(agora), "info": info, **({"si5": True} if usa_si5 else {})}
            _gravar_cache(cache_arq, cache)

    achados = 0
    for it in itens or []:
        cod = it.get("ean") or ""
        reg = cache.get(cod) if cod else None
        info = reg.get("info") if isinstance(reg, dict) else None
        if isinstance(info, dict) and info.get("nome"):
            it["nome"] = info["nome"]
            it["ean_achado"] = True
            it["ean_fonte"] = info.get("fonte") or "Open Food Facts"
            if info.get("marca"):
                it["marca"] = info["marca"]
            if info.get("categoria") and it.get("destino") != "item":
                it["cat"] = info["categoria"]
            _foto_e_ncm(it, info)
            achados += 1
    return achados


def _foto_e_ncm(it, info):
    """1.212.0: o produto achado pelo código de barras tem foto (a tela mostra e o Adicionar guarda) e, na SI5, o NCM."""
    if imagem_url(info.get("imagem_url")):
        it["foto"] = True
    if not it.get("ncm") and re.sub(r"\D", "", str(info.get("ncm") or "")):
        it["ncm"] = re.sub(r"\D", "", str(info["ncm"]))[:8]


def foto_do_ean(ean, cache_arq=None) -> str:
    """O endereço da foto do produto guardado na base local do código de barras ('' sem ela)."""
    cod = ean_valido(ean)
    if not cod or not cache_arq:
        return ""
    with EAN_LOCK:
        reg = _ler_cache(cache_arq).get(cod)
    info = reg.get("info") if isinstance(reg, dict) else None
    return imagem_url(info.get("imagem_url")) if isinstance(info, dict) else ""
