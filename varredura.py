#!/usr/bin/env python3
"""varredura-duas-ias — duas IAs de empresas diferentes revisam o código novo da semana.

Para cada repositório git que mudou nos últimos N dias:
  1. pega o que entrou (git diff), só arquivos de código, com teto de tamanho;
  2. roda uma checagem fixa, sem IA (chave no código, shell=True, eval, porta aberta...);
  3. manda o mesmo trecho para o Codex e para o Claude, cada um sem ver o outro;
  4. cruza: o que as DUAS acharam no mesmo arquivo e perto da mesma linha = confiança alta.

Só lê. Não corrige, não faz commit, não envia código para lugar nenhum além das duas IAs
pela SUA assinatura (codex exec e claude -p). Nenhuma API.

Uso:
  python3 varredura.py --raiz ~/projetos --dias 7 --saida ~/varredura/$(date +%F)
  python3 varredura.py --repo ~/meu-app --dias 30 --saida ~/varredura/app
"""
import argparse
import concurrent.futures as cf
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

VERSAO = "1.0.0"
EXT_CODIGO = {".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".sh", ".bash", ".php", ".rb", ".go",
              ".rs", ".java", ".kt", ".sql", ".yml", ".yaml", ".toml", ".service", ".timer", ".conf",
              ".env.example", ".dockerfile"}
NOMES_CODIGO = {"Dockerfile", "docker-compose.yml", "Makefile", "package.json", ".htaccess", "nginx.conf"}
IGNORAR = re.compile(r"(node_modules/|/vendor/|\.min\.(js|css)$|package-lock\.json$|yarn\.lock$|pnpm-lock|"
                     r"/dist/|/build/|__pycache__|\.lock$)")
GRAVIDADES = ["alta", "media", "baixa"]

# ---------- checagem fixa (sem IA) ----------
REGRAS_FIXAS = [
    ("alta", "chave/token escrito no código",
     re.compile(r"(sk[-_](?:live_|test_|proj-)?[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|AKIA[0-9A-Z]{16}|"
                r"xox[bap]-[A-Za-z0-9-]{20,}|AIza[0-9A-Za-z_-]{30,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|"
                r"\b\d{8,10}:AA[A-Za-z0-9_-]{30,})")),
    ("alta", "senha/segredo atribuído direto no código",
     re.compile(r"""(?i)\b(password|passwd|senha|secret|api_?key|token)\s*[:=]\s*["'][^"'\s$<{]{8,}["']""")),
    ("media", "shell=True (risco de injeção de comando)", re.compile(r"shell\s*=\s*True")),
    ("media", "eval/exec com texto dinâmico", re.compile(r"\b(eval|exec)\s*\((?!\s*['\"])")),
    ("media", "serviço ouvindo em todas as interfaces (0.0.0.0)", re.compile(r"0\.0\.0\.0")),
    ("media", "CORS liberado para qualquer site", re.compile(r"""Access-Control-Allow-Origin['"]?\s*[:,]\s*['"]\*""")),
    ("media", "permissão 777", re.compile(r"chmod\s+(-R\s+)?777")),
    ("media", "verificação de certificado desligada", re.compile(r"verify\s*=\s*False|rejectUnauthorized\s*:\s*false|curl\s+[^\n]*-k\b")),
    ("baixa", "innerHTML com valor dinâmico (risco de XSS)", re.compile(r"\.innerHTML\s*=\s*(?!['\"`]\s*['\"`]?;)")),
    ("media", "SQL montado com f-string/concatenação", re.compile(r"""(?i)(f["']\s*(select|insert|update|delete)\b|["']\s*(select|insert|update|delete)\b[^"']*["']\s*\+)""")),
]


def checagem_fixa(diff):
    """Olha só as linhas adicionadas (+) do diff. Devolve achados com arquivo e linha nova."""
    achados, arquivo, linha = [], None, 0
    for l in diff.splitlines():
        if l.startswith("+++ "):
            arquivo = l[6:] if l.startswith("+++ b/") else l[4:]
            continue
        m = re.match(r"@@ -\d+(?:,\d+)? \+(\d+)", l)
        if m:
            linha = int(m.group(1)) - 1
            continue
        if l.startswith("+") and not l.startswith("+++"):
            linha += 1
            texto = l[1:]
            for grav, nome, rx in REGRAS_FIXAS:
                if rx.search(texto):
                    achados.append({"arquivo": arquivo, "linha": linha, "gravidade": grav, "problema": nome,
                                    "trecho": mascara(texto.strip())[:160], "fonte": "fixa"})
        elif not l.startswith("-"):
            linha += 1
    return achados


def mascara(s):
    """Nunca grava o segredo inteiro no relatório."""
    return re.sub(r"([A-Za-z0-9_\-]{6})[A-Za-z0-9_\-]{10,}", r"\1…", s)


# ---------- git ----------

def git(repo, *args, timeout=60):
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, timeout=timeout)
    return r.stdout if r.returncode == 0 else ""


def e_codigo(caminho):
    p = Path(caminho)
    if IGNORAR.search(caminho):
        return False
    return p.name in NOMES_CODIGO or p.suffix.lower() in EXT_CODIGO or "".join(p.suffixes[-2:]) in EXT_CODIGO


def repos_que_mudaram(raiz, dias, max_repos):
    achados = []
    for g in sorted(Path(raiz).expanduser().glob("*/.git")):
        repo = g.parent
        ult = git(repo, "log", "-1", "--format=%ct", f"--since={dias} days ago").strip()
        if ult:
            achados.append((int(ult), repo))
    achados.sort(reverse=True)
    return [r for _, r in achados[:max_repos]]


def diff_da_janela(repo, dias, teto):
    """Diff de tudo que entrou na janela (base = último commit antes dela), só código."""
    base = git(repo, "rev-list", "-1", f"--before={dias} days ago", "HEAD").strip()
    if not base:
        base = git(repo, "hash-object", "-t", "tree", "/dev/null").strip()  # árvore vazia: repo novo
    nomes = [n for n in git(repo, "diff", "--name-only", "--diff-filter=AM", base, "HEAD").splitlines() if e_codigo(n)]
    if not nomes:
        return "", [], False
    diff = git(repo, "diff", "-U3", "--diff-filter=AM", base, "HEAD", "--", *nomes, timeout=120)
    cortado = len(diff) > teto
    return diff[:teto], nomes, cortado


# ---------- IAs ----------

PROMPT = """Você é revisor de segurança. Abaixo está o código que ENTROU nesta semana no repositório "{repo}" (formato git diff; linhas com + são novas).
Procure só problemas de SEGURANÇA reais nas linhas novas: segredo exposto, injeção (comando, SQL, caminho), XSS, autenticação ou permissão fraca,
serviço exposto à rede, dado pessoal vazando, download/execução sem conferência, dependência suspeita. Não comente estilo nem desempenho.
Se não houver nada, devolva lista vazia. Não invente: cite o arquivo e a linha nova (número do lado +).

Responda SÓ com JSON, sem texto antes ou depois:
{{"achados": [{{"arquivo": "caminho", "linha": 0, "gravidade": "alta|media|baixa", "problema": "uma frase", "como_corrigir": "uma frase"}}]}}

```diff
{diff}
```"""


def extrair_json(texto):
    m = re.search(r"\{.*\}", texto or "", re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except json.JSONDecodeError:
        return None


def chamar(ia, prompt, timeout):
    if os.environ.get("VARREDURA_FALSA"):
        return os.environ.get(f"VARREDURA_FALSA_{ia.upper()}", '{"achados": []}'), 0.0
    if ia == "codex":
        cmd = ["codex", "exec", "-s", "read-only", "--skip-git-repo-check"]
        if os.environ.get("VARREDURA_CODEX_MODELO"):
            cmd += ["-m", os.environ["VARREDURA_CODEX_MODELO"]]
        cmd.append("-")
    else:
        cmd = ["claude", "-p", "--safe-mode", "--disable-slash-commands",
               "--model", os.environ.get("VARREDURA_CLAUDE_MODELO", "sonnet")]
    t0 = time.time()
    try:
        r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, timeout=timeout,
                           cwd=os.environ.get("TMPDIR", "/tmp"))
        return r.stdout, time.time() - t0
    except subprocess.TimeoutExpired:
        return "", time.time() - t0


def normaliza(achados, fonte):
    out = []
    for a in achados or []:
        if not isinstance(a, dict) or not a.get("arquivo"):
            continue
        g = str(a.get("gravidade", "baixa")).lower().replace("é", "e")
        try:
            linha = int(a.get("linha") or 0)
        except (TypeError, ValueError):
            linha = 0
        out.append({"arquivo": str(a["arquivo"]).removeprefix("b/"), "linha": linha,
                    "gravidade": g if g in GRAVIDADES else "baixa",
                    "problema": str(a.get("problema", ""))[:300],
                    "como_corrigir": str(a.get("como_corrigir", ""))[:300], "fonte": fonte})
    return out


def cruzar(a_codex, a_claude, perto=6):
    """Junta os achados. Mesmo arquivo e linhas a até `perto` de distância = as duas acharam."""
    usados, juntos = set(), []
    for x in a_codex:
        par = None
        for i, y in enumerate(a_claude):
            if i in usados or y["arquivo"] != x["arquivo"]:
                continue
            if abs(y["linha"] - x["linha"]) <= perto:
                par = i
                break
        if par is not None:
            usados.add(par)
            y = a_claude[par]
            g = min(x["gravidade"], y["gravidade"], key=GRAVIDADES.index)  # fica a mais grave
            juntos.append({**x, "gravidade": g, "fonte": "as duas", "problema_claude": y["problema"],
                           "confianca": "alta"})
        else:
            juntos.append({**x, "confianca": "uma só"})
    for i, y in enumerate(a_claude):
        if i not in usados:
            juntos.append({**y, "confianca": "uma só"})
    ordem = {"alta": 0, "uma só": 1}
    juntos.sort(key=lambda a: (ordem[a["confianca"]], GRAVIDADES.index(a["gravidade"]), a["arquivo"], a["linha"]))
    return juntos


def varrer_repo(repo, a):
    diff, nomes, cortado = diff_da_janela(repo, a.dias, a.teto)
    res = {"repo": str(repo), "nome": repo.name, "arquivos": len(nomes), "cortado": cortado,
           "fixa": [], "ias": [], "erros": []}
    if not diff:
        return res
    res["fixa"] = checagem_fixa(diff)
    prompt = PROMPT.format(repo=repo.name, diff=diff)
    brutos = {}
    with cf.ThreadPoolExecutor(2) as ex:
        fut = {ia: ex.submit(chamar, ia, prompt, a.timeout) for ia in a.ias}
        for ia, f in fut.items():
            brutos[ia] = f.result()
    listas = {}
    for ia, (txt, seg) in brutos.items():
        d = extrair_json(txt)
        if d is None:
            res["erros"].append(f"{ia} não devolveu JSON ({round(seg)} s)")
            listas[ia] = []
        else:
            listas[ia] = normaliza(d.get("achados"), ia)
        res[f"segundos_{ia}"] = round(seg, 1)
    res["ias"] = cruzar(listas.get("codex", []), listas.get("claude", []))
    return res


# ---------- relatório ----------

def contar(resultados):
    c = {"alta_as_duas": 0, "alta_uma": 0, "fixa_alta": 0, "total_ias": 0, "total_fixa": 0}
    for r in resultados:
        c["total_ias"] += len(r["ias"])
        c["total_fixa"] += len(r["fixa"])
        c["fixa_alta"] += sum(1 for x in r["fixa"] if x["gravidade"] == "alta")
        for x in r["ias"]:
            if x["gravidade"] == "alta":
                c["alta_as_duas" if x["confianca"] == "alta" else "alta_uma"] += 1
    return c


def relatorio(resultados, a, c):
    L = [f"# Varredura de segurança — {time.strftime('%d/%m/%Y')}", "",
         f"Janela: últimos {a.dias} dias · repositórios com código novo: {sum(1 for r in resultados if r['arquivos'])} · "
         f"IAs: {', '.join(a.ias)} · kit v{VERSAO}", "",
         "## Resumo", "",
         f"- **Graves que as duas IAs acharam:** {c['alta_as_duas']}  ← olhe primeiro",
         f"- Graves que só uma achou: {c['alta_uma']}",
         f"- Graves da checagem fixa (sem IA): {c['fixa_alta']}",
         f"- Total: {c['total_ias']} achados das IAs, {c['total_fixa']} da checagem fixa", ""]
    for r in resultados:
        if not r["arquivos"]:
            continue
        L.append(f"## {r['nome']} — {r['arquivos']} arquivo(s) de código" + (" · diff cortado no teto" if r["cortado"] else ""))
        for e in r["erros"]:
            L.append(f"- ⚠️ {e}")
        if not r["ias"] and not r["fixa"]:
            L.append("- nada encontrado")
        for x in r["ias"]:
            marca = "🔴" if x["gravidade"] == "alta" else ("🟠" if x["gravidade"] == "media" else "⚪")
            L.append(f"- {marca} [{x['confianca']}] `{x['arquivo']}:{x['linha']}` — {x['problema']}"
                     + (f" · corrigir: {x['como_corrigir']}" if x.get("como_corrigir") else "")
                     + f" ({x['fonte']})")
        for x in r["fixa"]:
            L.append(f"- 🔎 [fixa · {x['gravidade']}] `{x['arquivo']}:{x['linha']}` — {x['problema']}: `{x['trecho']}`")
        L.append("")
    L += ["---", "A varredura só lê. A correção é sua: faça backup, corrija um item por vez e teste.",
          "\"As duas\" = Codex e Claude acharam o mesmo problema perto da mesma linha, cada um sem ver o outro."]
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="Duas IAs revisam o código novo da semana.")
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--raiz", help="pasta com vários repositórios (ex.: ~/projetos)")
    g.add_argument("--repo", action="append", help="um repositório (pode repetir)")
    ap.add_argument("--dias", type=int, default=7)
    ap.add_argument("--max-repos", type=int, default=15)
    ap.add_argument("--teto", type=int, default=60_000, help="caracteres de diff por repositório")
    ap.add_argument("--ias", default="codex,claude")
    ap.add_argument("--timeout", type=int, default=600)
    ap.add_argument("--avisar", help="comando que recebe o resumo como argumento quando houver achado grave")
    ap.add_argument("--saida", required=True)
    a = ap.parse_args(argv)
    a.ias = [x for x in a.ias.split(",") if x in ("codex", "claude")]
    saida = Path(a.saida).expanduser()
    saida.mkdir(parents=True, exist_ok=True)
    repos = repos_que_mudaram(a.raiz, a.dias, a.max_repos) if a.raiz else [Path(r).expanduser() for r in a.repo]
    print(f"[varredura] {len(repos)} repositório(s) na janela de {a.dias} dias", flush=True)
    resultados = []
    for repo in repos:
        print(f"[repo] {repo.name}…", flush=True)
        r = varrer_repo(repo, a)
        print(f"   {r['arquivos']} arquivos · {len(r['ias'])} achados IA · {len(r['fixa'])} fixa"
              + (f" · {'; '.join(r['erros'])}" if r["erros"] else ""), flush=True)
        resultados.append(r)
    c = contar(resultados)
    (saida / "relatorio.md").write_text(relatorio(resultados, a, c))
    (saida / "resultado.json").write_text(json.dumps({"versao": VERSAO, "contagem": c, "repos": resultados},
                                                     ensure_ascii=False, indent=1))
    print(f"[ok] {saida / 'relatorio.md'} · graves (as duas/uma/fixa): {c['alta_as_duas']}/{c['alta_uma']}/{c['fixa_alta']}")
    graves = c["alta_as_duas"] + c["fixa_alta"]
    if a.avisar and graves:
        msg = (f"Varredura de segurança: {c['alta_as_duas']} grave(s) que as duas IAs acharam, "
               f"{c['fixa_alta']} da checagem fixa. Relatório: {saida / 'relatorio.md'}")
        subprocess.run([*a.avisar.split(), msg], timeout=60)
    return 0


if __name__ == "__main__":
    sys.exit(main())
