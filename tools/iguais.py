#!/usr/bin/env python3
"""Os arquivos que são iguais nos apps da família (as caixas de seleção, o Sobre, o Falar, a Conversa, o PDF...): a
lista fica aqui, e este arquivo também é igual em todos os repositórios (tools/iguais.py).

  python3 tools/iguais.py            confere os deste repositório com os dos outros, ao lado (../resolvia-ha, ...)
  python3 tools/iguais.py --exigir   o mesmo, mas falta de um repositório também é erro (o GitHub baixa todos)
  python3 tools/iguais.py --raiz DIR os repositórios estão em DIR

Mudou um arquivo da lista? Copie o mesmo arquivo para os outros apps do grupo e publique todos. Um arquivo novo que
passa a ser igual entra em GRUPOS (aqui e nas cópias deste arquivo nos outros apps). Só biblioteca padrão do Python."""
import hashlib
import os
import sys

# a pasta de cada repositório (o nome no GitHub é o mesmo, menos o do CorrerIA)
REPOS = ["gerencia-ha", "inventario-ha", "economia-ha", "correria-ha", "resolvia-ha", "cronologia-ha", "memoria-ha", "odisseia"]
GITHUB = {r: "diegozapella63/" + {"correria-ha": "CorrerIA-ha", "odisseia": "OdisseIA"}.get(r, r) for r in REPOS}
LIT = ("resolvia-ha", "cronologia-ha", "memoria-ha")  # os apps em Lit (frontend/src) com servidor em Node (lib/)
LIB = {"resolvia-ha": "resolvia/rootfs/app/lib", "cronologia-ha": "cronologia/rootfs/app/lib", "memoria-ha": "memoria/rootfs/app/lib"}


def _src(nome, apps=LIT):
    return [f"{r}/frontend/src/{nome}" for r in apps]


def _lib(nome, apps=LIT):
    return [f"{r}/{LIB[r]}/{nome}" for r in apps]


# cada grupo: (o que é, [repositório/caminho de cada cópia])
GRUPOS = [
    ("os padrões da família (PADROES.md)", [f"{r}/PADROES.md" for r in REPOS]),
    *[(f"o que o Claude usa para gastar menos tokens (.claude/{c})", [f"{r}/.claude/{c}" for r in REPOS]) for c in (
        "skills/padroes-tela/SKILL.md", "skills/padroes-tela/medidas.md", "skills/padroes-ia/SKILL.md", "skills/fechar-versao/SKILL.md",
        "rules/padroes-tela.md", "rules/padroes-ia.md", "rules/fechar-versao.md", "agents/investigador.md",
        "hooks/ler-por-partes.mjs", "settings.json")],
    ("a conferência dos padrões de tela (tools/estilo.py)", [f"{r}/tools/estilo.py" for r in REPOS]),
    ("a ação que monta e guarda a imagem do app (.github/workflows/publicar.yml)", [f"{r}/.github/workflows/publicar.yml" for r in REPOS]),
    ("a régua das telas (tests/regua.py)", [f"{r}/tests/regua.py" for r in REPOS]),
    ("o teste do pé das janelas, o Salvar sempre à vista (tests/pe.py)", [f"{r}/tests/pe.py" for r in REPOS]),
    ("a conferência de que a imagem do app liga (.github/ligar.sh)", [f"{r}/.github/ligar.sh" for r in REPOS]),
    ("as caixas de seleção no visual do app", [
        "gerencia-ha/gerencia/app/www/selectsheet.js", "inventario-ha/inventario/app/web/selectsheet.js",
        "economia-ha/economia/pagina/selectsheet.js", "correria-ha/correria/app/www/selectsheet.js", "odisseia/odisseia/app/www/selectsheet.js", *_src("selectsheet.js")]),
    ("os campos de texto que a pessoa aumenta (o tamanho guardado)", [
        "gerencia-ha/gerencia/app/www/textareas.js", "inventario-ha/inventario/app/web/textareas.js",
        "economia-ha/economia/pagina/textareas.js", "correria-ha/correria/app/www/textareas.js", "odisseia/odisseia/app/www/textareas.js", *_src("textareas.js")]),
    ("o fundo e os cartões do tema do Home Assistant", [
        "gerencia-ha/gerencia/app/www/hatema.js", "inventario-ha/inventario/app/web/hatema.js",
        "economia-ha/economia/pagina/hatema.js", "correria-ha/correria/app/www/hatema.js", "odisseia/odisseia/app/www/hatema.js", *_src("hatema.js")]),
    ("o teclado no computador (o Tab na janela, as setas nas escolhas)", [
        "gerencia-ha/gerencia/app/www/teclas.js", "inventario-ha/inventario/app/web/teclas.js",
        "economia-ha/economia/pagina/teclas.js", "correria-ha/correria/app/www/teclas.js", "odisseia/odisseia/app/www/teclas.js", *_src("teclas.js")]),
    ("o Abrir tudo e o Fechar tudo", [
        "gerencia-ha/gerencia/app/www/dobrartudo.js", "inventario-ha/inventario/app/web/dobrartudo.js",
        "economia-ha/economia/pagina/dobrartudo.js", "correria-ha/correria/app/www/dobrartudo.js", "odisseia/odisseia/app/www/dobrartudo.js", *_src("dobrartudo.js")]),
    ("o texto dos botões que nunca corta", [
        "gerencia-ha/gerencia/app/www/semcorte.js", "inventario-ha/inventario/app/web/semcorte.js",
        "economia-ha/economia/pagina/semcorte.js", "correria-ha/correria/app/www/semcorte.js", "odisseia/odisseia/app/www/semcorte.js", *_src("semcorte.js")]),
    ("o título do cartão que fecha fica no lugar (o sem pular)", ["economia-ha/economia/pagina/sempular.js", *_src("sempular.js", ("resolvia-ha", "memoria-ha"))]),
    ("a cor das pessoas e pets da CronologIA (o pessoas do integracao.json, no Node)", _lib("cor-pessoas.js")),
    ("a cor das pessoas e pets da CronologIA (o pessoas do integracao.json, no Python)", [
        "inventario-ha/inventario/app/pessoas_cor.py", "odisseia/odisseia/app/pessoas_cor.py", "gerencia-ha/gerencia/app/pessoas_cor.py",
        "economia-ha/economia/app/pessoas_cor.py", "correria-ha/correria/app/pessoas_cor.py"]),
    ("só quem administra importa, restaura e apaga tudo (Node)", _lib("administra.js")),
    ("só quem administra importa, restaura e apaga tudo (Python)", [
        "gerencia-ha/gerencia/app/administra.py", "inventario-ha/inventario/app/administra.py", "economia-ha/economia/app/administra.py",
        "correria-ha/correria/app/administra.py", "odisseia/odisseia/app/administra.py"]),
    ("a tela numa aba nova (o botão do meio do mouse)", [
        "gerencia-ha/gerencia/app/www/abanova.js", "inventario-ha/inventario/app/web/abanova.js",
        "economia-ha/economia/pagina/abanova.js", "correria-ha/correria/app/www/abanova.js", "odisseia/odisseia/app/www/abanova.js", *_src("abanova.js")]),
    ("Mais › Sobre", _src("about.js")),
    ("a janela da Conversa", _src("chat.js")),
    ("o Falar (microfone)", _src("voice.js")),
    ("a cor do app e a Cor do dia", _src("look.js")),
    ("arrastar para voltar", _src("swipe.js")),
    ("a escolha de equipamentos", _src("equip-picker.js")),
    ("o campo de data (Outra data e o mês)", _src("calendar.js", ("resolvia-ha", "cronologia-ha"))),
    ("a data escrita no nome", _src("data-no-nome.js", ("resolvia-ha", "cronologia-ha"))),
    ("o Uso da IA (a tela)", _src("usage-panel.js")),
    ("o Lit", [f"{r}/frontend/vendor/lit-all.min.js" for r in LIT]),
    ("a fala para texto do Home Assistant (Node)", _lib("voice.js")),
    ("o WebSocket do Home Assistant (Node)", _lib("ws.js")),
    ("o ZIP da exportação", _lib("zip.js")),
    ("a API do Home Assistant (Node)", _lib("ha.js")),
    ("o Uso da IA (o servidor)", _lib("usage.js")),
    ("os celulares de cada pessoa", _lib("phones.js", ("resolvia-ha", "cronologia-ha"))),
    ("o Lembrar alguém", _lib("lembrar.js", ("resolvia-ha", "cronologia-ha"))),
    ("os feriados nacionais, a conta sem internet (Node)", _lib("feriados.js", ("resolvia-ha", "cronologia-ha"))),
    ("os feriados nacionais da BrasilAPI, guardados por ano (Node)", _lib("feriados-api.js", ("resolvia-ha", "cronologia-ha"))),
    ("a ligação com o CorrerIA, o integracao.json e a central do CorrerIA (o Claude e o Gemini de lá, Node)", _lib("correria.js")),
    ("as fotos e o PDF que vão para a IA (Node)", _lib("anexos.js")),
    ("a Memória da IA, de todos os apps (Node)", _lib("memoria-ia.js")),
    ("a Memória da IA (o cartão, Lit)", _src("memoria-ia.js")),
    ("o escolhido ao lado do título do campo fechado (Lit)", _src("campovalor.js")),
    ("a busca rápida, o campo no alto da lista (Lit)", _src("busca.js")),
    ("o arquivo dos dados que não abre e a gravação que falha (a tela, Lit)", _src("dados-aviso.js")),
    ("o «Vamos começar» da casa nova (a tela, Lit)", _src("comeco.js")),
    ("o arquivo dos dados que não abre e a gravação que falha (o servidor, Node)", _lib("dados-aviso.js")),
    ("perguntar de novo a outro app que não respondeu (Node)", _lib("de-novo.js")),
    ("as novidades da versão no Sobre (Node)", _lib("novidades.js")),
    ("o teste das novidades da versão (Node)", [f"{r}/tests/novidades.test.mjs" for r in LIT]),
    ("as novidades da versão no Sobre (Python)", [
        "gerencia-ha/gerencia/app/novidades.py", "inventario-ha/inventario/app/novidades.py", "economia-ha/economia/app/novidades.py",
        "correria-ha/correria/app/novidades.py", "odisseia/odisseia/app/novidades.py"]),
    *[(f"o teste do arquivo dos dados que não abre ({t})", [f"{r}/tests/{t}.test.mjs" for r in LIT]) for t in ("dados-aviso", "dados-servidor")],
    ("a pergunta de salvar as mudanças ao fechar uma janela (Lit)", _src("guarda.js")),
    ("a Memória da IA, de todos os apps (Python)", ["correria-ha/correria/app/memoria_ia.py", "inventario-ha/inventario/app/memoria_ia.py",
                                                    "gerencia-ha/gerencia/app/memoria_ia.py", "economia-ha/economia/app/memoria_ia.py",
                                                    "odisseia/odisseia/app/memoria_ia.py"]),
    ("a CSP das páginas, com o hash dos scripts da própria página (Python)", [
        "correria-ha/correria/app/seguranca.py", "inventario-ha/inventario/app/seguranca.py", "gerencia-ha/gerencia/app/seguranca.py",
        "economia-ha/economia/app/seguranca.py", "odisseia/odisseia/app/seguranca.py"]),
    ("a CSP das páginas, com o hash dos scripts da própria página (Node)", _lib("seguranca.js")),
    ("o PDF do relatório, com os ícones da tela (Node)", _lib("pdf.js")),
    ("o teste dos ícones no PDF (Node)", [f"{r}/tests/pdf-icones.test.mjs" for r in LIT]),
    ("o teste do que é igual nos três em Node", [f"{r}/tests/comum-do-trio.test.mjs" for r in LIT]),
    ("o PDF do relatório, com os ícones da tela (Python)", ["correria-ha/correria/app/pdf.py", "gerencia-ha/gerencia/app/pdf.py",
                                                         "inventario-ha/inventario/app/pdf.py", "odisseia/odisseia/app/pdf.py",
                                                         "economia-ha/economia/app/pdf.py"]),
    ("a fala para texto do Home Assistant (Python, a do CorrerIA)", ["correria-ha/correria/app/fala.py", "odisseia/odisseia/app/fala.py"]),
    ("o Uso da IA (Python, o do CorrerIA)", ["correria-ha/correria/app/uso.py", "odisseia/odisseia/app/uso.py"]),
    ("o Falar e o WebSocket do Home Assistant (Python)", ["gerencia-ha/gerencia/app/voz.py", "economia-ha/economia/app/voz.py"]),
    ("o pedido que chega duas vezes é feito uma só", ["gerencia-ha/gerencia/app/uma_vez.py", "correria-ha/correria/app/uma_vez.py", "odisseia/odisseia/app/uma_vez.py"]),
    ("o teste do pedido que chega duas vezes", ["gerencia-ha/tests/test_uma_vez.py", "correria-ha/tests/test_uma_vez.py", "odisseia/tests/test_uma_vez.py"]),
    # o Claude e o Gemini do CorrerIA nas caixas das IAs, como o correria.js dos apps em Node (o CorrerIA não tem: é ele quem
    # serve a central)
    ("a central do CorrerIA: o Claude e o Gemini de lá nas caixas das IAs (Python)", [
        "gerencia-ha/gerencia/app/central_ia.py", "inventario-ha/inventario/app/central_ia.py",
        "economia-ha/economia/app/central_ia.py", "odisseia/odisseia/app/central_ia.py"]),
    ("o QR Code novo das embalagens, o GS1 (a tela)", ["economia-ha/economia/pagina/gs1.js", "inventario-ha/inventario/app/web/gs1.js"]),
    ("o erro do servidor em português, com o que fazer (Node)", _lib("falha.js", ("cronologia-ha", "memoria-ha"))),
    ("os recados que esperam o outro app abrir (Node)", _lib("recados.js", ("cronologia-ha", "resolvia-ha"))),
    ("esta conferência", [f"{r}/tools/iguais.py" for r in REPOS]),
]


def _hash(caminho):
    with open(caminho, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def conferir(raiz, este, exigir=False):
    """(erros, avisos, conferidos): as cópias de cada grupo em que este repositório está, comparadas com a daqui."""
    erros, avisos, n = [], [], 0
    for oque, copias in GRUPOS:
        minhas = [c for c in copias if c.split("/", 1)[0] == este]
        if not minhas:
            continue
        base = minhas[0]
        caminho = os.path.join(raiz, base)
        if not os.path.isfile(caminho):
            erros.append(f"{base} ({oque}) não existe aqui.")
            continue
        h = _hash(caminho)
        for outra in copias:
            if outra == base:
                continue
            repo = outra.split("/", 1)[0]
            if not os.path.isdir(os.path.join(raiz, repo)):
                (erros if exigir else avisos).append(f"{repo} não está em {raiz}: {outra} ({oque}) não foi conferido.")
                continue
            p = os.path.join(raiz, outra)
            if not os.path.isfile(p):
                erros.append(f"{outra} ({oque}) não existe.")
            elif _hash(p) != h:
                erros.append(f"{base} e {outra} ({oque}) estão diferentes: copie o mais novo para o outro.")
            else:
                n += 1
    return erros, avisos, n


def main(args):
    aqui = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    este = os.path.basename(aqui)
    raiz = args[args.index("--raiz") + 1] if "--raiz" in args else os.path.dirname(aqui)
    if este not in REPOS:
        print(f"Este repositório ({este}) não está na lista REPOS de tools/iguais.py.")
        return 1
    erros, avisos, n = conferir(raiz, este, "--exigir" in args)
    for a in avisos:
        print("aviso:", a)
    for e in erros:
        print("ERRO:", e)
    print(f"{n} cópias iguais às daqui" + (f", {len(erros)} com problema." if erros else "."))
    return 1 if erros else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
