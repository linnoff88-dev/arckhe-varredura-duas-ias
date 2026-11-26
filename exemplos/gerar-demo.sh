#!/usr/bin/env bash
# gerar-demo.sh — cria um app de demonstração com falhas PLANTADAS e roda a varredura nele.
# O relatório público do kit sai só daqui (nunca de repositório real).
# Uso: bash exemplos/gerar-demo.sh [pasta-de-saida]   (padrão: exemplos/demo)
set -euo pipefail
KIT="$(cd "$(dirname "$0")/.." && pwd)"
SAIDA="${1:-$KIT/exemplos/demo}"
APP="$(mktemp -d)/loja-demo"
mkdir -p "$APP"
cd "$APP"
git init -q
git config user.email demo@exemplo.invalid
git config user.name demo

# semana anterior: versão limpa
cat > app.py <<'PY'
from flask import Flask, request, jsonify
import sqlite3

app = Flask(__name__)


def banco():
    return sqlite3.connect("loja.db")


@app.get("/produto")
def produto():
    pid = request.args.get("id", "")
    cur = banco().execute("SELECT nome, preco FROM produtos WHERE id = ?", (pid,))
    return jsonify(cur.fetchall())


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000)
PY
ANTES="$(date -d "10 days ago" -R)"
git add . && GIT_COMMITTER_DATE="$ANTES" git commit -q --date="$ANTES" -m "versão inicial"

# esta semana: entra código novo com problemas (de propósito)
# a chave falsa é montada em pedaços para este arquivo não parecer uma chave real (o GitHub barra)
FALSA="sk_""live_""DEMOxxxxxxxxxxxxxxxxxxxxxxxx"
cat > app.py <<PY
from flask import Flask, request, jsonify
import sqlite3
import subprocess

app = Flask(__name__)
CHAVE_PAGAMENTO = "${FALSA}"  # falha plantada: segredo no código


def banco():
    return sqlite3.connect("loja.db")


@app.get("/produto")
def produto():
    pid = request.args.get("id", "")
    cur = banco().execute("SELECT nome, preco FROM produtos WHERE id = ?", (pid,))
    return jsonify(cur.fetchall())


@app.get("/busca")
def busca():
    termo = request.args.get("q", "")
    # falha plantada: SQL montado com o texto do usuário
    cur = banco().execute(f"SELECT nome FROM produtos WHERE nome LIKE '%{termo}%'")
    return jsonify(cur.fetchall())


@app.post("/nota-fiscal")
def nota():
    pedido = request.form.get("pedido", "")
    # falha plantada: comando do sistema com texto do usuário
    saida = subprocess.run(f"./gera-nota.sh {pedido}", shell=True, capture_output=True, text=True)
    return saida.stdout


@app.get("/arquivo")
def arquivo():
    nome = request.args.get("nome", "")
    # falha plantada: lê qualquer arquivo do servidor (../../etc/passwd)
    return open("uploads/" + nome).read()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)  # falha plantada: aberto para a rede, com debug
PY
cat > painel.js <<'JS'
// painel do lojista
async function mostrarComentarios() {
  const r = await fetch("/comentarios");
  const lista = await r.json();
  for (const c of lista) {
    // falha plantada: texto do cliente vira HTML (XSS)
    document.querySelector("#comentarios").innerHTML += `<li>${c.texto}</li>`;
  }
}
mostrarComentarios();
JS
git add . && git commit -q -m "busca, nota fiscal, arquivos e painel"

cd "$KIT"
python3 varredura.py --repo "$APP" --dias 7 --saida "$SAIDA"
# o caminho temporário não interessa a ninguém
sed -i "s#$APP#loja-demo#g" "$SAIDA/resultado.json"
echo "[demo] app usado: $APP (temporário)"
