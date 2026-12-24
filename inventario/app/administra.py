"""Só quem administra o Home Assistant importa, restaura e apaga tudo (o combinado dos 8 apps; igual nos cinco em Python, e o
lib/administra.js é o mesmo nos três em Node). A tela esconde os botões de quem não administra; quem decide é o servidor."""

SO = "Só quem administra o Home Assistant"
SO_QUEM = {
    "importar": f"{SO} importa dados.",
    "restaurar": f"{SO} restaura uma cópia.",
    "zerar": f"{SO} apaga tudo.",
}
NAO_SEI = "Não consegui conferir quem administra o Home Assistant. Espere um pouco e tente de novo."


def administra(ws, user_id, dev=False):
    """A pessoa administra o Home Assistant? True, False ou, sem a resposta dele, None. ws(comando) devolve o resultado de um
    comando do WebSocket do Home Assistant. Sem ninguém identificado (a prévia e os testes), sim só no modo de
    desenvolvimento (dev)."""
    if not user_id:
        return bool(dev)
    try:
        usuarios = ws({"type": "config/auth/list"})
    except Exception:
        return None
    if not isinstance(usuarios, list):
        return None
    u = next((x for x in usuarios if isinstance(x, dict) and x.get("id") == user_id), None)
    return bool(u and (u.get("is_owner") or "system-admin" in (u.get("group_ids") or [])))


def recusa(ws, user_id, acao, dev=False):
    """None quando a pessoa pode; senão, (status, frase) do que responder a ela. acao: importar, restaurar ou zerar."""
    sim = administra(ws, user_id, dev)
    if sim:
        return None
    return (503, NAO_SEI) if sim is None else (403, SO_QUEM[acao])
