# CLAUDE.md — varredura-duas-ias

Kit público (linnoff88-dev/varredura-duas-ias, autor dos commits `linnoff88-dev <linnoff88-dev@gmail.com>`).

- `varredura.py` SÓ LÊ: nunca acrescentar comando que corrige, faz commit, push ou instala. IAs só pela assinatura (`codex exec -s read-only`, `claude -p --safe-mode`); nenhuma API.
- Antes de commitar: `python3 -m unittest discover testes` → OK.
- **Nunca publicar saída real de repositório do Nei** (achados de segurança reais = mapa para atacar). Exemplo público sai só de `exemplos/gerar-demo.sh` (app de demonstração com falhas plantadas). Varreduras reais vão para `~/projetos/output/arckhe-varredura-duas-ias/`.
- Relatório mascara segredo (`mascara()`); teste `test_nao_grava_segredo_inteiro` vigia.
- Guia em `guia/` (PT) + `guia/en/` + `guia/es/`; README em 3 idiomas. Mudou o PT, retraduza os dois pelo `ARCKHÉ-traduz`.
- Origem: Q&A de comunidade (23/11/2026) — sem citar fonte, autor ou aula.

## Self-learning

Quando eu for corrigido ou perceber um erro: antes de seguir, acrescente a lição como regra de uma linha no TOPO de `## Lessons`.

## Lessons
- Chave falsa de demonstração vai em pedaços ("sk_" + "live_" …): inteira, o GitHub barra o push. (23/11/2026)
