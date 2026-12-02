#!/usr/bin/env python3
"""Cobertura da tela do InventarIA (inventario/app/web/*.js): linhas, caminhos e funções, pelos testes que desenham a
tela no Chromium (os visuais, tests/e2e/e2e_*.py, pelo tests/e2e/run.sh). A medida é a do tests/cobertura_tela.py (o V8
pelo CDP, igual em todos os apps em Python da família): com COBERTURA_TELA=<pasta> no ambiente, o tests/e2e/e2e_lib.py
importa o tests/cobertura_tela.py, que liga a medida em cada página (aqui, pela API assíncrona do Playwright).

    python3 tools/cobertura_tela.py                   roda os testes visuais e mostra a tabela
    python3 tools/cobertura_tela.py e2e_itens e2e_mais    só esses
    python3 tools/cobertura_tela.py --linhas          e as linhas e os caminhos que nenhum teste percorre
    python3 tools/cobertura_tela.py --funcoes         e as funções que nenhum teste chama
    python3 tools/cobertura_tela.py --juntar PASTA    só junta o que os testes já mediram (COBERTURA_TELA=PASTA tests/e2e/run.sh)
    python3 tools/cobertura_tela.py --minimo 95       falha (código 1) se linhas, caminhos ou funções ficarem abaixo de 95%
    python3 tools/cobertura_tela.py --resumo ARQ      também escreve a tabela em Markdown no ARQ (no GitHub: $GITHUB_STEP_SUMMARY)

O E2E_JOBS, o E2E_PARTE e o E2E_PARTES do ambiente valem como no tests/e2e/run.sh.
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(RAIZ, "inventario", "app", "web")
ALVOS = [(f"{n}.js", rf"/{n}\.js$", os.path.join(WEB, f"{n}.js"))
         for n in ("app", "selectsheet", "hatema", "textareas", "teclas", "abanova", "dobrartudo")]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("nomes", nargs="*", help="só esses testes visuais (e2e_itens, e2e_mais...)")
    ap.add_argument("--linhas", action="store_true")
    ap.add_argument("--funcoes", action="store_true")
    ap.add_argument("--minimo", type=float, default=0)
    ap.add_argument("--juntar", default="")
    ap.add_argument("--resumo", default="")
    a = ap.parse_args()

    sys.path.insert(0, RAIZ)
    falhou = False
    pasta = a.juntar
    if not pasta:
        pasta = tempfile.mkdtemp(prefix="cobertura-tela-")
        env = dict(os.environ, COBERTURA_TELA=pasta, E2E_TMP=os.path.join(pasta, "e2e"))
        falhou = subprocess.call(["bash", os.path.join(RAIZ, "tests", "e2e", "run.sh"), *a.nomes], env=env) != 0
        print()
    from tests import cobertura_tela
    menor = cobertura_tela.imprimir(cobertura_tela.juntar(pasta, ALVOS), a.linhas, a.funcoes, a.resumo)
    if not a.juntar:
        shutil.rmtree(pasta, ignore_errors=True)
    if falhou:
        sys.exit(1)
    if menor < a.minimo:
        print(f"Cobertura da tela {menor:.1f}% abaixo do mínimo de {a.minimo:g}%.")
        sys.exit(1)


if __name__ == "__main__":
    main()
