// Hook do Claude (PreToolUse em Read, Bash e PowerShell), igual em todos os apps (tools/iguais.py): barra a leitura
// inteira dos arquivos grandes de consulta (PADROES.md, HISTORICO.md, CHANGELOG.md, DOCS.md), a do código com mais de
// 40 KB e a dos gerados pelo build. Ler só o trecho do assunto gasta uma fração dos tokens. Só módulos do Node.
// Saída 2 = barrado, e o texto do stderr vai para o Claude; qualquer outro problema deixa passar (saída 0).
import { statSync } from "node:fs";

const CONSULTA = /(^|[\\/])(PADROES|HISTORICO|CHANGELOG|DOCS)\.md$/i;
const GERADO = /([\\/]rootfs[\\/]app[\\/]www[\\/]|[\\/]preview[\\/][^\\/]+\.html$|[\\/]frontend[\\/]vendor[\\/]|[\\/]economia[\\/]app[\\/]www[\\/]index\.html$)/i;
const MINIMO = 20 * 1024; // abaixo disso, ler inteiro sai barato
const TEXTO = /\.(m?js|py|css|html|json|ya?ml|sh|txt|md)$/i;
const FONTE_MAX = 40 * 1024; // código acima disso se lê em blocos

function kb(caminho) {
  try { return statSync(caminho).size; } catch { return 0; }
}

function barrar(texto) {
  process.stderr.write(texto + "\n");
  process.exit(2);
}

function conferirArquivo(caminho, temLimite) {
  if (!caminho || temLimite) return;
  if (GERADO.test(caminho)) {
    barrar(`${caminho} é gerado pelo build (linhas enormes, repete o código-fonte). Leia a fonte (frontend/src, ` +
      `economia/pagina) ou, se precisa mesmo dele, um trecho: grep -n "palavra" e depois offset e limit.`);
  }
  const tamanho = kb(caminho);
  if (CONSULTA.test(caminho) && tamanho > MINIMO) {
    barrar(`${caminho} tem ${Math.round(tamanho / 1024)} KB: leia só o trecho do assunto. Ache a linha com ` +
      `grep -n "palavra" (no PADROES.md, o título em negrito da seção, ex.: grep -n -F "**Abas**") e leia com offset ` +
      `e limit (ou sed -n 'A,Bp'). CHANGELOG.md: só o topo (limit 40). HISTORICO.md: grep pela tela, função ou versão. ` +
      `Para ler tudo de propósito, passe limit.`);
  }
  if (TEXTO.test(caminho) && tamanho > FONTE_MAX) {
    barrar(`${caminho} tem ${Math.round(tamanho / 1024)} KB: código se lê em blocos. Ache a função com grep -n e leia ` +
      `100 a 300 linhas em volta (offset e limit, ou sed -n 'A,Bp'); não releia o que não mudou. Para ler tudo de ` +
      `propósito, passe limit.`);
  }
}

let entrada = "";
process.stdin.setEncoding("utf8");
process.stdin.on("data", (d) => { entrada += d; });
process.stdin.on("end", () => {
  let e;
  try { e = JSON.parse(entrada); } catch { process.exit(0); }
  const i = (e && e.tool_input) || {};
  if (e.tool_name === "Read") {
    conferirArquivo(i.file_path, Boolean(i.limit));
  } else if (e.tool_name === "Bash" || e.tool_name === "PowerShell") {
    // cat/type/Get-Content de um arquivo inteiro, sem pipe depois (com | head, | grep… passa)
    const cmd = String(i.command || "");
    const re = /(?:^|[;&|(]\s*|\s)(?:cat|type|gc|Get-Content)\s+((?:[^;&|\n]*?\s)?["']?([^\s"';&|]+\.(?:md|html|js))["']?)\s*(?=$|[;&\n)])/gi;
    for (const m of cmd.matchAll(re)) {
      if (/-(TotalCount|Head|Tail|First|Last)\b/i.test(m[1])) continue;
      if (/[<>]/.test(m[1])) continue; // cat > arquivo, cat <<EOF: escreve, não lê
      let caminho = m[2].replace(/^\/([a-z])\//i, "$1:/"); // /c/… do Git Bash
      if (!/^([a-z]:|[\\/])/i.test(caminho) && e.cwd) caminho = `${e.cwd}/${caminho}`;
      conferirArquivo(caminho, false);
    }
  }
  process.exit(0);
});
