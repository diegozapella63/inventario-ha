#!/bin/bash
# Liga a imagem do app do jeito que o Home Assistant liga e confere que ela responde (a ação Publicar, no Ubuntu do GitHub):
#   sudo bash .github/ligar.sh <pasta do app> <imagem>
# Com um apparmor.txt na pasta, o app liga com esse perfil, e qualquer coisa que o perfil barrar reprova: um perfil errado
# impede o app de abrir. Igual nos 8 apps (tools/iguais.py).
set -euo pipefail
pasta=$1; imagem=$2; nome=app_em_teste
dados=$(mktemp -d)
mkdir -p "$dados"/{data,share,media,ssl}
# o arquivo de recados dos outros apps (lib/recados.js): o app que lê algum deles tem de poder, pelo perfil
for outro in cronologia resolvia; do mkdir -p "$dados/share/$outro"; echo '{}' > "$dados/share/$outro/recados.json"; done
echo '{}' > "$dados/data/options.json"
opcoes=(--name "$nome" -e SUPERVISOR_TOKEN=teste -e TZ=America/Sao_Paulo -p 127.0.0.1:8099:8099
  -v "$dados/data:/data" -v "$dados/share:/share" -v "$dados/media:/media" -v "$dados/ssl:/ssl")
# init: false no config.yaml é o s6 da imagem do Home Assistant; nos outros, o Home Assistant põe o init do Docker
grep -q '^init: false' "$pasta/config.yaml" || opcoes+=(--init)
if [ -f "$pasta/apparmor.txt" ]; then
  # o Home Assistant troca o nome do perfil pelo do app ao carregar; aqui, pelo do teste
  test "$(grep -c '^profile ' "$pasta/apparmor.txt")" = 1
  sed "s/^profile [^ ]*/profile $nome/; s/\*_[a-z_]*\b/*$nome/" "$pasta/apparmor.txt" > "$dados/perfil"
  apparmor_parser -r "$dados/perfil"
  sysctl -qw kernel.printk_ratelimit=0  # sem isto, o registro junta as mensagens e uma barrada pode não aparecer
  opcoes+=(--security-opt "apparmor=$nome")
  echo "com o perfil de $pasta/apparmor.txt"
fi
antes=$(date '+%Y-%m-%d %H:%M:%S')
docker run -d "${opcoes[@]}" "$imagem" >/dev/null
codigo=000
for _ in $(seq 90); do
  codigo=$(curl -s -m 5 -o /dev/null -w '%{http_code}' http://127.0.0.1:8099/ || true)
  if [ "$codigo" != 000 ]; then break; fi
  sleep 1
done
sleep 5
ligado=$(docker inspect -f '{{.State.Running}} {{.RestartCount}}' "$nome")
echo "--- o registro do app"; docker logs "$nome" 2>&1 | tail -n 40
barrados=$(journalctl -k --since "$antes" --no-pager 2>/dev/null | grep 'apparmor="DENIED"' | grep "$nome" || true)
docker rm -f "$nome" >/dev/null
rm -rf "$dados"
echo "--- resposta $codigo, ligado: $ligado"
if [ -n "$barrados" ]; then echo "::error title=O perfil barrou o app::$(echo "$barrados" | head -n 5 | cut -c1-300 | tr '\n' ' ')"; echo "$barrados" | head -n 40; exit 1; fi
if [ "$codigo" = 000 ] || [ "$codigo" -ge 500 ] || [ "$ligado" != "true 0" ]; then echo "::error title=O app não ligou::resposta $codigo, ligado: $ligado"; exit 1; fi
