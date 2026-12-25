"""As novidades da versão, no Sobre: o que o CHANGELOG.md diz da versão que está rodando e das de antes. Este arquivo é igual
nos apps em Python da família (tools/iguais.py); o dos apps em Node é o lib/novidades.js, com a mesma leitura.

Na imagem, o CHANGELOG.md fica ao lado do server.py (o Dockerfile copia); no computador e nos testes, uma pasta acima."""
import os
import re

AQUI = os.path.dirname(os.path.abspath(__file__))
LUGARES = (os.path.join(AQUI, "CHANGELOG.md"), os.path.join(AQUI, "..", "CHANGELOG.md"))
QUANTAS = 6  # a que está rodando e as cinco de antes


def _limpa(t):
    """Uma linha só, sem as crases e com o nome de cada link; o **negrito** fica, para a tela."""
    return re.sub(r"\s+", " ", re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", t).replace("`", "")).strip()


def separar(texto, quantas=QUANTAS):
    """[{"versao": "1.2.3", "itens": ["**Nome**: o que mudou"]}], da mais nova para a mais velha."""
    versoes, aberto = [], False
    for linha in str(texto or "").splitlines():
        m = re.match(r"##\s+(\d[\d.]*)", linha)
        if m:
            if len(versoes) == quantas:
                break
            versoes.append({"versao": m[1], "itens": []})
        elif versoes and linha.strip():
            itens, m = versoes[-1]["itens"], re.match(r"\s*[-*]\s+(.*)$", linha)
            if m or not aberto:
                itens.append(m[1] if m else linha)
            else:  # a linha quebrada continua o item
                itens[-1] += " " + linha
        aberto = bool(versoes and linha.strip() and not linha.startswith("##"))
    for v in versoes:
        v["itens"] = [x for x in map(_limpa, v["itens"]) if x]
    return [v for v in versoes if v["itens"]]


def ler(lugares=LUGARES, quantas=QUANTAS):
    """As versões do CHANGELOG.md; [] sem o arquivo: o cartão não aparece."""
    for arq in lugares:
        try:
            with open(arq, encoding="utf-8") as f:
                return separar(f.read(), quantas)
        except (OSError, UnicodeDecodeError):
            continue
    return []
