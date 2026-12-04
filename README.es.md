# Análisis con dos IAs

[![Análisis con dos IAs](https://linnoff88-dev.github.io/arckhe-varredura-duas-ias/guia/)](https://linnoff88-dev.github.io/arckhe-varredura-duas-ias/guia/es/)

**🇧🇷 [Português](README.md) · 🇺🇸 [English](README.en.md) · 🇪🇸 [Español](README.es.md)**

> **Uso defensivo:** ejecútalo solo en TUS repositorios. El kit solo lee: no corrige, no hace commits ni envía código a ningún lugar más allá de las dos IAs de tu suscripción.

## Qué es

Construyes con IA y no sabes si el código que se incorporó esta semana abrió una puerta para un ataque. Este kit toma **solo el código nuevo** de cada repositorio que cambió en los últimos días y se lo entrega a **dos IAs de empresas distintas**, Codex y Claude, cada una sin ver la respuesta de la otra. Lo que **ambas** encuentren en el mismo archivo, cerca de la misma línea, sube al principio del informe como de alta confianza. Antes de las IAs se ejecuta una comprobación fija, sin IA, que busca claves en el código, `shell=True`, servicios expuestos a la red y otros patrones peligrosos. Funciona con la suscripción, sin clave de API, y puede ejecutarse sola cada semana.

## 📖 Guía de uso

Guía completa (landing + paso a paso): **https://linnoff88-dev.github.io/arckhe-varredura-duas-ias/guia/es/**

## Cómo empezar, sin programar

Abre Claude Code (o Codex) en tu carpeta de trabajo y pega esta solicitud. La IA lee el kit, muestra el plan y solo lo ejecuta cuando le des el visto bueno.

```text
Lee el kit "Doble Revisión" en https://github.com/linnoff88-dev/arckhe-varredura-duas-ias (el README explica todo, incluida la instalación).
Después respóndeme en español sencillo:
1. ¿Cuáles de mis proyectos cambiaron en los últimos 7 días y entrarían en la revisión?
2. ¿Tengo Codex y Claude Code listos para ejecutar la revisión?
3. ¿Cómo quedaría para ejecutarse solo cada lunes por la mañana?
No cambies nada de mi código. Muéstrame el plan y espera a que te diga que sí. Después de ejecutarlo, explícame los elementos del informe, del más grave al menos grave.
```

---

## Instalación técnica

### Empieza con tres comandos

```bash
git clone https://github.com/linnoff88-dev/arckhe-varredura-duas-ias ~/varredura-duas-ias
cd ~/varredura-duas-ias
python3 varredura.py --raiz ~/projetos --dias 7 --saida ~/varredura/$(date +%F)
```

Abre `~/varredura/<data>/relatorio.md`. Para un solo repositorio: `--repo ~/meu-app`.

## Lo que medimos de verdad

**Aplicación de demostración con 6 fallas plantadas** (`bash exemplos/gerar-demo.sh`, [informe](exemplos/demo/relatorio.md)): secreto en el código, SQL armado con el texto del usuario, comando del sistema con el texto del usuario, lectura de cualquier archivo del servidor, servidor expuesto a la red con el depurador activado y comentario de un cliente que se convierte en HTML. **Codex y Claude encontraron las 6**, cada uno por su cuenta, en las mismas líneas. La comprobación fija, sin IA, detectó 4 señales.

**Cinco repositorios reales de una semana de trabajo** (el informe no se publica porque los hallazgos reales de seguridad son un mapa para quien quiera atacar):
- 5 hallazgos en los que ambas IAs coincidieron, todos de gravedad media. Los principales: un workflow de publicación que usa versiones que pueden cambiar sin aviso, un nombre de archivo externo que podía salirse de la carpeta y un CSV que se convierte en fórmula al abrirlo en una hoja de cálculo.
- Codex encontró bastantes más cosas por su cuenta (hasta 8 en un repositorio) y tardó de 14 a 78 s por repositorio. Claude tardó de 7 a 14 s y encontró menos. Por eso importa el cruce: vale la pena revisar lo que vio una sola IA, y lo que vieron ambas merece corregirse.

## El proceso, de principio a fin

| # | Paso | Comando | Quién |
|---|---|---|---|
| 1 | Elegir dónde revisar (una carpeta con varios repositorios o un repositorio) | `--raiz ~/projetos` ou `--repo ~/app` | 🧠 tú |
| 2 | Obtener el código nuevo del período (solo código, sin `node_modules`, sin `.min.js`, con límite de tamaño) | automático | ⚙️ script |
| 3 | Comprobación fija, sin IA | automático | ⚙️ script |
| 4 | Las dos IAs revisan el mismo fragmento, en paralelo | automático | 🤖 `codex exec` + 🤖 `claude -p` |
| 5 | Cruzar: mismo archivo, hasta 6 líneas de distancia = «ambas» | automático | ⚙️ script |
| 6 | Leer el informe, de arriba hacia abajo | `relatorio.md` | 🧠 tú |
| 7 | Corregir: copia de seguridad, un elemento a la vez, probar | en tu proyecto | 🧠 tú |
| 8 | Dejarlo funcionando cada semana (opcional) | `systemd/` o cron, más abajo | ⚙️ temporizador |

## Cada semana, automáticamente

Con cron (lunes a las 7h30):

```bash
crontab -e
30 7 * * 1 cd ~/varredura-duas-ias && python3 varredura.py --raiz ~/projetos --dias 7 --saida ~/varredura/$(date +\%F) >/dev/null 2>&1
```

O con el systemd del usuario: copia `systemd/varredura-semanal.*` a `~/.config/systemd/user/`, ajusta las rutas y ejecuta `systemctl --user enable --now varredura-semanal.timer`.

Para recibir un aviso **solo cuando haya un hallazgo grave**, usa `--avisar "<comando>"`: el comando recibe una frase de resumen como argumento (por ejemplo, un script que envía un mensaje a tu Telegram).

## Opciones

| opción | predeterminado | para qué |
|---|---|---|
| `--dias` | 7 | período |
| `--max-repos` | 15 | límite de repositorios por ejecución (primero, los que cambiaron más recientemente) |
| `--teto` | 60000 | caracteres del diff por repositorio (el informe avisa cuando se trunca) |
| `--ias` | `codex,claude` | una sola, si quieres |
| `--avisar` | — | comando que se ejecuta cuando hay un hallazgo grave |

Modelos: `VARREDURA_CLAUDE_MODELO` (predeterminado `sonnet`) y `VARREDURA_CODEX_MODELO` (el predeterminado de tu Codex).

## Lo que no hace

No sustituye a un especialista cuando el sistema guarda datos sensibles o dinero. En esos casos, una consulta de una o dos horas con alguien de seguridad vale la pena. Tampoco revisa dependencias, la máquina ni el servidor. Para la máquina, consulta [corrija-antes](https://linnoff88-dev.github.io/arckhe-varredura-duas-ias/guia/).

## Requisitos

Python 3.9+, git, Codex CLI y Claude Code con sesión iniciada en la suscripción. Pruebas sin IA: `python3 -m unittest discover testes`.

## Licencia

MIT.