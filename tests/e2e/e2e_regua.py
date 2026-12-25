# A régua da família (tests/regua.py) no InventarIA: cada tela com nomes de 60 letras, em 320, 390 e 1280 px, nos dois temas.
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from regua import Regua
from e2e_lib import Run

vai = lambda h: f"() => {{ document.querySelectorAll('dialog[open]').forEach((d) => d.close()); location.hash = '#/{h}'; scrollTo(0, 0); }}"  # noqa: E731
TELAS = [("Agora", vai("")), ("Buscar", vai("buscar")), ("Itens", vai("itens")), ("um cômodo", vai("c/sala")), ("Bens", vai("bens")), ("Consumíveis", vai("consumiveis")), ("Vendas", vai("vendas")), ("Amados", vai("amados")), ("Gráficos", vai("graficos")),
         ("Relatório", vai("relatorio")), ("Mais", vai("mais")), ("Cômodos", vai("comodos")), ("Categorias", vai("categorias")), ("Novidades", vai("pesquisas/novidades")), ("Recursos", vai("pesquisas/recursos")), ("Opções", vai("config/opcoes")),
         ("Aparência", vai("config/aparencia")), ("Integrações", vai("config/integracoes")), ("Dados", vai("config/dados")), ("Sobre", vai("sobre")), ("um item", vai("i/sal-001")),
         ("Conversa", lambda pg: (pg.evaluate(vai("")), pg.wait_for_timeout(300), pg.evaluate("() => document.querySelector('.chat-top').click()")))]
r = Run("regua")
try:
    r.start(search=False)
    r.api("PUT", "api/settings", {"consumiveis": True, "zones": True})
    r.api("POST", "api/rooms", {"kind": "consumiveis"})
    for i, v in (("sal-001", 48000), ("sal-003", 11600)):
        r.api("PUT", f"api/items/{i}", {"sale": {"price": v}})
    erros = Regua(r.base + "/", TELAS, pronto="#view .tag, #view .card, #view .sec", fora=["Ana", "Beto", "Davi"], aceitos=[(r"^toque: .*uso-bar", "as 7 barras do Uso da IA dividem a largura do celular de 320 px")], contexto={"extra_http_headers": {"X-Remote-User-Display-Name": "Ana"}}).medir()
finally:
    if r.app:
        r.app.stop()
for e in erros:
    print("FAIL " + e)
print(f"{len(erros)} FAILED" if erros else "1 checks passed")
sys.exit(1 if erros else 0)
