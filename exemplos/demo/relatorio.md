# Varredura de segurança — 23/11/2026

Janela: últimos 7 dias · repositórios com código novo: 1 · IAs: codex, claude · kit v1.0.0

## Resumo

- **Graves que as duas IAs acharam:** 6  ← olhe primeiro
- Graves que só uma achou: 0
- Graves da checagem fixa (sem IA): 1
- Total: 6 achados das IAs, 4 da checagem fixa

## loja-demo — 2 arquivo(s) de código
- 🔴 [alta] `app.py:6` — A chave de pagamento está hardcoded com prefixo de produção e valor de demonstração. · corrigir: Remova a constante do código e carregue a credencial real de um gerenciador de segredos. (as duas)
- 🔴 [alta] `app.py:24` — O parâmetro q é interpolado na consulta SQL e pode alterar a lógica da consulta. · corrigir: Use um parâmetro vinculado no LIKE e inclua os curingas no valor passado ao SQLite. (as duas)
- 🔴 [alta] `app.py:32` — O campo pedido é interpolado em um comando executado pelo shell, permitindo injeção de comandos. · corrigir: Valide o identificador do pedido e passe-o como argumento separado ao script com shell=False. (as duas)
- 🔴 [alta] `app.py:40` — O parâmetro nome permite sair do diretório uploads e ler arquivos acessíveis ao processo. · corrigir: Resolva o caminho real e só abra arquivos cujo caminho resolvido permaneça dentro do diretório uploads. (as duas)
- 🔴 [alta] `app.py:44` — O servidor de desenvolvimento escuta em todas as interfaces com o depurador interativo habilitado. · corrigir: Desative o debug, restrinja o servidor de desenvolvimento à interface local e use um servidor WSGI para acesso pela rede. (as duas)
- 🔴 [alta] `painel.js:7` — O texto dos comentários é inserido como HTML, permitindo XSS no painel do lojista. · corrigir: Crie cada elemento li com createElement, preencha-o com textContent e adicione-o à lista. (as duas)
- 🔎 [fixa · alta] `app.py:6` — chave/token escrito no código: `CHAVE_PAGAMENTO = "sk_liv…"  # falha plantada: segredo no código`
- 🔎 [fixa · media] `app.py:24` — SQL montado com f-string/concatenação: `cur = banco().execute(f"SELECT nome FROM produtos WHERE nome LIKE '%{termo}%'")`
- 🔎 [fixa · media] `app.py:32` — shell=True (risco de injeção de comando): `saida = subprocess.run(f"./gera-nota.sh {pedido}", shell=True, capture_output=True, text=True)`
- 🔎 [fixa · media] `app.py:44` — serviço ouvindo em todas as interfaces (0.0.0.0): `app.run(host="0.0.0.0", port=5000, debug=True)  # falha plantada: aberto para a rede, com debug`

---
A varredura só lê. A correção é sua: faça backup, corrija um item por vez e teste.
"As duas" = Codex e Claude acharam o mesmo problema perto da mesma linha, cada um sem ver o outro.
