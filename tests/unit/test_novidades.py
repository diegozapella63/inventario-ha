"""As novidades da versão no Sobre (novidades.py): o que sai do CHANGELOG.md."""
import os
import sys
import tempfile
import unittest

from _boot import server  # noqa: F401  (a pasta do app no sys.path)
import novidades  # noqa: E402

TEXTO = """# Mudanças

## 1.2.0

- **Lista**: agora em duas
  colunas, com o `código` e o [guia](https://exemplo.com).
- **Fotos**: maiores.

Um parágrafo solto.

## 1.1.1

  - Um item recuado.

## 1.1.0

## 0.8.0 a 0.8.5

- As primeiras.
"""


class Novidades(unittest.TestCase):
    def test_cada_versao_com_os_itens_numa_linha(self):
        v = novidades.separar(TEXTO)
        self.assertEqual([x["versao"] for x in v], ["1.2.0", "1.1.1", "0.8.0"])  # a sem linhas não aparece
        self.assertEqual(v[0]["itens"], ["**Lista**: agora em duas colunas, com o código e o guia.", "**Fotos**: maiores.", "Um parágrafo solto."])
        self.assertEqual(v[1]["itens"], ["Um item recuado."])

    def test_so_as_ultimas(self):
        t = "\r\n".join(f"## 1.{n}.0\r\n\r\n- item {n}\r\n" for n in range(20, 0, -1))
        self.assertEqual([x["versao"] for x in novidades.separar(t)], ["1.20.0", "1.19.0", "1.18.0", "1.17.0", "1.16.0", "1.15.0"])
        self.assertEqual(novidades.separar(t, 1), [{"versao": "1.20.0", "itens": ["item 20"]}])

    def test_sem_o_arquivo_ou_vazio(self):
        self.assertEqual(novidades.separar(None), [])
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(novidades.ler((os.path.join(d, "nada.md"),)), [])
            arq = os.path.join(d, "CHANGELOG.md")
            with open(arq, "w", encoding="utf-8") as f:
                f.write(TEXTO)
            self.assertEqual(novidades.ler((os.path.join(d, "nada.md"), arq))[0]["versao"], "1.2.0")

    def test_o_deste_app_comeca_pela_versao_que_esta_rodando(self):
        pasta = os.path.dirname(os.path.abspath(novidades.__file__))
        with open(os.path.join(pasta, "..", "config.yaml"), encoding="utf-8") as f:
            versao = next(x.split(":", 1)[1].strip().strip('"') for x in f if x.startswith("version:"))
        self.assertEqual(novidades.ler()[0]["versao"], versao)


if __name__ == "__main__":
    unittest.main()
