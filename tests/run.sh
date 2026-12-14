#!/usr/bin/env bash
# Testes do InventarIA (só Python 3, sem instalar nada; usa o python3.12 se houver, como o app):
#
#   tests/run.sh               unitários e de integração
#   tests/run.sh unit          só os unitários
#   tests/run.sh integration   só os de integração
#   tests/run.sh e2e [nomes]   os visuais (precisam do playwright; veja tests/e2e/run.sh)
set -u
HERE="$(cd "$(dirname "$0")" && pwd)"
export TZ="${TZ:-America/Sao_Paulo}"
what="${1:-all}"
if [ "$what" = e2e ]; then shift; exec "$HERE/e2e/run.sh" "$@"; fi  # a pasta dos visuais é a do e2e/run.sh
# o que os testes criam na pasta temporária fica numa pasta desta rodada, que sai no fim (também com falha ou Ctrl+C);
# cada processo de teste ainda apaga a sua (tests/helpers.py, RAIZ_TEMP)
RODADA="$(mktemp -d)"
trap 'rm -rf "$RODADA"' EXIT
trap 'exit 130' INT TERM
command -v cygpath > /dev/null && RODADA="$(cygpath -m "$RODADA")"
export TMPDIR="$RODADA" TEMP="$RODADA" TMP="$RODADA"
code=0
PY="${PYTHON:-$(command -v python3.12 || echo python3)}"
run() {
  echo "== $1"
  (cd "$HERE/$1" && "$PY" -W error::ResourceWarning -m unittest discover -s . -t . -p 'test_*.py' "${@:2}") || code=1
}
case "$what" in
  unit) run unit ;;
  integration) run integration ;;
  all) run unit; run integration ;;
  *) echo "uso: $0 [unit|integration|e2e]"; exit 2 ;;
esac
exit $code
