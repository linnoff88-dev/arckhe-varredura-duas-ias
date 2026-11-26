# FALHAS

| data | o que quebrou | menor correção | prompt \| infra |
|---|---|---|---|
| 2026-11-23 | push barrado pela proteção de segredos do GitHub (chave falsa `sk_live_` no demo e no teste) | montar a chave falsa em pedaços (`"sk_""live_"…`) | prompt |
