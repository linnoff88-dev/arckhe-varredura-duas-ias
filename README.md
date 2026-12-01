# Varredura com duas IAs

<div align="center">
  <img src="capa/logo.svg" alt="ARCKHÉ AI" height="48" />
  <p><strong>ARCKHÉ AI</strong> — O Futuro da Inteligência Artificial é Agora</p>
</div>


[![Varredura com duas IAs](guia/assets/banner.jpg)](https://linnoff88-dev.github.io/arckhe-varredura-duas-ias/guia/index.html)

**🇧🇷 [Português](README.md) · 🇺🇸 [English](README.en.md) · 🇪🇸 [Español](README.es.md)**

> **Uso defensivo:** rode só nos SEUS repositórios. O kit só lê: não corrige, não faz commit e não envia código para lugar nenhum além das duas IAs da sua assinatura.

## O que é

Você constrói com IA e não sabe se o código que entrou esta semana abriu uma porta para invasão. Este kit pega **só o código novo** de cada repositório que mudou nos últimos dias e o entrega para **duas IAs de empresas diferentes**, o Codex e o Claude, cada uma sem ver a resposta da outra. O que **as duas** acharem no mesmo arquivo, perto da mesma linha, sobe para o topo do relatório como confiança alta. Antes das IAs roda uma checagem fixa, sem IA, que procura chave no código, `shell=True`, serviço aberto para a rede e outros padrões perigosos. Funciona pela assinatura, sem chave de API, e pode rodar sozinho toda semana.

## 📖 Guia de uso

Guia completo (landing + passo a passo): **https://linnoff88-dev.github.io/arckhe-varredura-duas-ias/guia/**

## Como começar, sem programar

Abra o Claude Code (ou o Codex) na sua pasta de trabalho e cole este pedido. A IA lê o kit, mostra o plano e só roda depois do seu sim.

```text
Leia o kit "Dupla Revisão" em https://github.com/linnoff88-dev/varredura-duas-ias (o README explica tudo, inclusive a instalação).
Depois me responda em português simples:
1. Quais dos meus projetos mudaram nos últimos 7 dias e entrariam na revisão?
2. Eu tenho o Codex e o Claude Code prontos para a revisão rodar?
3. Como ficaria para rodar sozinha toda segunda de manhã?
Não mude nada no meu código. Mostre o plano e espere eu dizer sim. Depois de rodar, me explique os itens do relatório do mais grave para o menos grave.
```

---

## Instalação técnica

### Comece em três comandos

```bash
git clone https://github.com/linnoff88-dev/varredura-duas-ias ~/varredura-duas-ias
cd ~/varredura-duas-ias
python3 varredura.py --raiz ~/projetos --dias 7 --saida ~/varredura/$(date +%F)
```

Abra `~/varredura/<data>/relatorio.md`. Para um repositório só: `--repo ~/meu-app`.

## O que medimos de verdade

**App de demonstração com 6 falhas plantadas** (`bash exemplos/gerar-demo.sh`, [relatório](exemplos/demo/relatorio.md)): segredo no código, SQL montado com o texto do usuário, comando do sistema com o texto do usuário, leitura de qualquer arquivo do servidor, servidor aberto para a rede com depurador ligado e comentário de cliente virando HTML. **O Codex e o Claude acharam as 6**, cada um sozinho, nas mesmas linhas. A checagem fixa, sem IA, pegou 4 sinais.

**Cinco repositórios reais de uma semana de trabalho** (o relatório não é publicado, porque achado real de segurança é mapa para quem quer atacar):
- 5 achados que as duas IAs concordaram, todos de gravidade média. Os principais: um workflow de publicação usando versões que podem mudar sem aviso, um nome de arquivo vindo de fora que podia escapar da pasta e um CSV que vira fórmula ao abrir na planilha.
- O Codex achou bem mais coisas sozinho (até 8 num repositório) e levou de 14 a 78 s por repositório. O Claude levou de 7 a 14 s e achou menos. Por isso o cruzamento importa: o que só uma IA viu merece olhar, e o que as duas viram merece correção.

## O processo, do início ao fim

| # | Passo | Comando | Quem |
|---|---|---|---|
| 1 | Escolher onde olhar (uma pasta com vários repositórios ou um repositório) | `--raiz ~/projetos` ou `--repo ~/app` | 🧠 você |
| 2 | Pegar o código novo da janela (só código, sem `node_modules`, sem `.min.js`, com teto de tamanho) | automático | ⚙️ script |
| 3 | Checagem fixa, sem IA | automático | ⚙️ script |
| 4 | As duas IAs revisam o mesmo trecho, em paralelo | automático | 🤖 `codex exec` + 🤖 `claude -p` |
| 5 | Cruzar: mesmo arquivo, até 6 linhas de distância = "as duas" | automático | ⚙️ script |
| 6 | Ler o relatório, de cima para baixo | `relatorio.md` | 🧠 você |
| 7 | Corrigir: backup, um item por vez, testar | no seu projeto | 🧠 você |
| 8 | Deixar rodando toda semana (opcional) | `systemd/` ou cron, abaixo | ⚙️ timer |

## Toda semana, sozinho

Com cron (segunda às 7h30):

```bash
crontab -e
30 7 * * 1 cd ~/varredura-duas-ias && python3 varredura.py --raiz ~/projetos --dias 7 --saida ~/varredura/$(date +\%F) >/dev/null 2>&1
```

Ou com o systemd do usuário: copie `systemd/varredura-semanal.*` para `~/.config/systemd/user/`, ajuste os caminhos e rode `systemctl --user enable --now varredura-semanal.timer`.

Para receber aviso **só quando houver achado grave**, use `--avisar "<comando>"`: o comando recebe uma frase de resumo como argumento (um script que manda mensagem no seu Telegram, por exemplo).

## Opções

| opção | padrão | para quê |
|---|---|---|
| `--dias` | 7 | janela de tempo |
| `--max-repos` | 15 | teto de repositórios por rodada (os que mudaram por último primeiro) |
| `--teto` | 60000 | caracteres de diff por repositório (o relatório avisa quando cortou) |
| `--ias` | `codex,claude` | uma só, se quiser |
| `--avisar` | — | comando chamado quando há achado grave |

Modelos: `VARREDURA_CLAUDE_MODELO` (padrão `sonnet`) e `VARREDURA_CODEX_MODELO` (padrão do seu Codex).

## O que ele não faz

Não substitui um especialista quando o sistema guarda dado sensível ou dinheiro. Nesses casos, uma consulta de uma ou duas horas com alguém de segurança vale o preço. Também não olha dependências, a máquina nem o servidor. Para a máquina, veja o [corrija-antes](https://linnoff88-dev.github.io/arckhe-varredura-duas-ias/corrija-antes/guia/).

## Requisitos

Python 3.9+, git, Codex CLI e Claude Code logados na assinatura. Testes sem IA: `python3 -m unittest discover testes`.

## Licença

MIT.

---

<div align="center">
  <img src="capa/logo.svg" alt="ARCKHÉ AI" height="32" />
  <p><strong>ARCKHÉ AI</strong> — O Futuro da Inteligência Artificial é Agora</p>
</div>
