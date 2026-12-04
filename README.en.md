# Scan with Two AIs

[![Scan with Two AIs](https://linnoff88-dev.github.io/arckhe-varredura-duas-ias/guia/)](https://linnoff88-dev.github.io/arckhe-varredura-duas-ias/guia/)

**🇧🇷 [Português](README.md) · 🇺🇸 [English](README.en.md) · 🇪🇸 [Español](README.es.md)**

> **Defensive use:** run this only on YOUR repositories. The kit only reads: it does not fix anything, make commits, or send code anywhere except to the two AIs included with your subscriptions.

## What it is

You build with AI and don’t know whether code added this week opened a door to an attack. This kit takes **only the new code** from each repository changed in the last few days and sends it to **two AIs from different companies**, Codex and Claude, each without seeing the other’s response. Findings **both** identify in the same file, near the same line, rise to the top of the report with high confidence. Before the AIs run, a fixed, non-AI check looks for secrets in code, `shell=True`, services exposed to the network, and other dangerous patterns. It works through your subscriptions, requires no API key, and can run automatically every week.

## 📖 User guide

Complete guide (landing page + step-by-step instructions): **https://linnoff88-dev.github.io/arckhe-varredura-duas-ias/guia/en/**

## How to get started, without programming

Open Claude Code (or Codex) in your working folder and paste this request. The AI reads the kit, shows you the plan, and runs it only after you say yes.

```text
Read the "Double Review" kit at https://github.com/linnoff88-dev/arckhe-varredura-duas-ias (the README explains everything, including installation).
Then answer me in simple English:
1. Which of my projects changed in the last 7 days and would be included in the review?
2. Do I have Codex and Claude Code ready to run the review?
3. What would it look like to run automatically every Monday morning?
Don’t change any of my code. Show me the plan and wait for me to say yes. After running it, explain the report items from most severe to least severe.
```

---

## Technical installation

### Get started in three commands

```bash
git clone https://github.com/linnoff88-dev/arckhe-varredura-duas-ias ~/varredura-duas-ias
cd ~/varredura-duas-ias
python3 varredura.py --raiz ~/projetos --dias 7 --saida ~/varredura/$(date +%F)
```

Open `~/varredura/<data>/relatorio.md`. To scan just one repository: `--repo ~/meu-app`.

## What we actually measured

**Demo app with 6 planted flaws** (`bash exemplos/gerar-demo.sh`, [report](exemplos/demo/relatorio.md)): a secret in the code, SQL built with user input, a system command built with user input, reading any file on the server, a network-exposed server with its debugger enabled, and a client comment rendered as HTML. **Codex and Claude found all 6**, each on its own, on the same lines. The fixed, non-AI check caught 4 signals.

**Five real repositories from one week of work** (the report isn’t published because real security findings can give attackers a roadmap):

- 5 findings that both AIs agreed on, all medium severity. The main ones: a publishing workflow using versions that can change without notice, an externally supplied filename that could escape its folder, and a CSV that turns into a formula when opened in a spreadsheet.
- Codex found many more things on its own (up to 8 in one repository) and took 14 to 78 s per repository. Claude took 7 to 14 s and found fewer. That’s why comparing results matters: anything only one AI spotted deserves a closer look, and anything both spotted deserves to be fixed.

## The process, from start to finish

| # | Step | Command | Who |
|---|---|---|---|
| 1 | Choose where to look (a folder with several repositories or one repository) | `--raiz ~/projetos` or `--repo ~/app` | 🧠 you |
| 2 | Get the new code in the time window (code only, no `node_modules`, no `.min.js`, with a size limit) | automatic | ⚙️ script |
| 3 | Fixed, non-AI check | automatic | ⚙️ script |
| 4 | Both AIs review the same section, in parallel | automatic | 🤖 `codex exec` + 🤖 `claude -p` |
| 5 | Compare: same file, up to 6 lines apart = “both” | automatic | ⚙️ script |
| 6 | Read the report from top to bottom | `relatorio.md` | 🧠 you |
| 7 | Fix issues: back up, handle one at a time, test | in your project | 🧠 you |
| 8 | Set it to run every week (optional) | `systemd/` or cron, below | ⚙️ timer |

## Run automatically every week

With cron (Mondays at 7:30 a.m.):

```bash
crontab -e
30 7 * * 1 cd ~/varredura-duas-ias && python3 varredura.py --raiz ~/projetos --dias 7 --saida ~/varredura/$(date +\%F) >/dev/null 2>&1
```

Or with the user’s systemd: copy `systemd/varredura-semanal.*` to `~/.config/systemd/user/`, adjust the paths, and run `systemctl --user enable --now varredura-semanal.timer`.

To receive a notification **only when there’s a high-severity finding**, use `--avisar "<command>"`: the command receives a brief summary as an argument (for example, a script that sends a message to your Telegram).

## Options

| option | default | what it’s for |
|---|---|---|
| `--dias` | 7 | time window |
| `--max-repos` | 15 | maximum repositories per run (most recently changed first) |
| `--teto` | 60000 | diff characters per repository (the report notes when it’s truncated) |
| `--ias` | `codex,claude` | use just one, if you want |
| `--avisar` | — | command called when there’s a high-severity finding |

Models: `VARREDURA_CLAUDE_MODELO` (default `sonnet`) and `VARREDURA_CODEX_MODELO` (your Codex default).

## What it doesn’t do

It doesn’t replace a specialist when the system stores sensitive data or money. In those cases, a one- or two-hour consultation with a security expert is worth the cost. It also doesn’t inspect dependencies, your computer, or the server. For your computer, see [fix-first](https://linnoff88-dev.github.io/arckhe-varredura-duas-ias/guia/).

## Requirements

Python 3.9+, git, and Codex CLI and Claude Code signed in with your subscriptions. Tests without AI: `python3 -m unittest discover testes`.

## License

MIT.