<p align="center">
  <img alt="House Party Protocol — by Rushar Labs" src="assets/hpp-logo.png" width="620">
</p>

<p align="center"><sub><code>AGENTS &nbsp;·&nbsp; EVIDENCE &nbsp;·&nbsp; MEMORY &nbsp;·&nbsp; PROTOCOL &nbsp;·&nbsp; CONTINUITY</code></sub></p>
<p align="center"><sub>spec-driven &nbsp;·&nbsp; wave-driven &nbsp;·&nbsp; lane-isolated</sub></p>

<p align="center">
  <a href="https://github.com/rusharlabs/house-party-protocol/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/rusharlabs/house-party-protocol/actions/workflows/ci.yml/badge.svg?branch=main"></a>
  <a href="https://github.com/rusharlabs/house-party-protocol/actions/workflows/github-code-scanning/codeql"><img alt="CodeQL" src="https://github.com/rusharlabs/house-party-protocol/actions/workflows/github-code-scanning/codeql/badge.svg"></a>
  <a href="https://github.com/rusharlabs/house-party-protocol/releases/latest"><img alt="Release" src="https://img.shields.io/github/v/release/rusharlabs/house-party-protocol?color=FF6A00"></a>
  <a href="https://pypi.org/project/house-party-protocol/"><img alt="PyPI" src="https://img.shields.io/pypi/v/house-party-protocol"></a>
  <a href="LICENSE"><img alt="MIT" src="https://img.shields.io/badge/license-MIT-0F1113"></a>
  <a href="#quickstart"><img alt="Python versions" src="https://img.shields.io/pypi/pyversions/house-party-protocol"></a>
  <img alt="Claude Code and Codex CLI" src="https://img.shields.io/badge/hosts-Claude%20Code%20%7C%20Codex%20CLI-F4F1EB">
  <a href="https://github.com/rusharlabs/house-party-protocol/attestations"><img alt="Build provenance" src="https://img.shields.io/badge/build%20provenance-gh%20attestation%20verify-0F1113"></a>
  <a href="https://scorecard.dev/viewer/?uri=github.com/rusharlabs/house-party-protocol"><img alt="OpenSSF Scorecard" src="https://api.scorecard.dev/projects/github.com/rusharlabs/house-party-protocol/badge"></a>
  <a href="https://www.bestpractices.dev/projects/14830"><img alt="OpenSSF Best Practices" src="https://www.bestpractices.dev/projects/14830/badge"></a>
  <a href="https://github.com/RyanAlberts/best-of-Agent-Harnesses"><img alt="Best of Agent Harnesses" src="https://img.shields.io/badge/%F0%9F%8F%86_Best_of-Agent_Harnesses-5ac4bf"></a>
</p>

<p align="center"><sub><a href="README.md">English</a> &nbsp;·&nbsp; Português (Brasil)</sub></p>
<p align="center"><sub><a href="https://rusharlabs.github.io/house-party-protocol/">Site do projeto</a> &nbsp;·&nbsp; o catálogo, o manual e o design system, renderizados &nbsp;·&nbsp; <a href="SUPPORT.pt-BR.md">Suporte</a> &nbsp;·&nbsp; <a href="https://github.com/rusharlabs/house-party-protocol/discussions">Discussões</a></sub></p>

# House Party Protocol

**Harness local-first em Python para programação multiagente com Claude Code e Codex CLI: lanes paralelas, revisão de código maker-checker entre famílias de modelo, aprovações humanas vinculadas aos artefatos, e uma tarefa só conta como pronta quando evidência registrada prova isso.**

House Party Protocol (HPP) é um harness local-first para agentes de código. Ele fica em volta do
trabalho que um agente faz no Claude Code ou no Codex CLI e transforma quatro perguntas em
contratos executáveis: o que pode rodar, quem pode aprovar, o que conta como prova, e de onde vem
o próximo passo depois de uma interrupção. A ordem do trabalho não se negocia na conversa: uma spec
compila num WorkGraph, o grafo roda em waves topológicas, sessões paralelas trabalham em lanes
isoladas, e toda wave fecha em evidência, nunca numa frase.

O harness é um pacote Python sem dependência de runtime (`python -m hpp`), um manifesto que
declara o protocol, um conjunto de módulos instaláveis e um canal de distribuição por host. Nada
roda em segundo plano. Todo veredito que ele produz pode ser re-derivado de arquivos em disco.

<p align="center">
  <img alt="A jornada de instalação renderizada da saída real: pip install house-party-protocol termina em Successfully installed house-party-protocol; hpp init --target your-repo, rodado num repositório vazio, imprime as seis linhas de boot, protocol online e a barra READINESS e, depois das linhas deixadas de fora, o wordmark HOUSE PARTY PROTOCOL, BY RUSHAR LABS e Welcome to the party" src="assets/terminal/hpp-install.svg" width="860">
</p>

**Instale a CLI em uma linha** — a mesma wheel que o workflow de release constrói e atesta:

```bash
pip install house-party-protocol
hpp doctor && hpp init --target ../your-repo
```

No Claude Code: `/plugin marketplace add rusharlabs/house-party-protocol`. No Codex CLI:
`codex plugin marketplace add rusharlabs/house-party-protocol`. Cada passo, e os checksums para
conferir antes, estão no [Quickstart](#quickstart).
Adicionar um marketplace registra a origem; não instala nem ativa um módulo.

Isso instala a CLI e permite que `hpp init` planeje um perfil; não instala o bundle de módulos nem
ativa integrações do host. Para a instalação guiada em lote, veja [Instalação guiada](docs/SETUP.pt-BR.md).

- **Nenhuma chamada de modelo, nenhuma dependência em runtime.** O pacote usa só a biblioteca
  padrão, e um teste reprova o build se isso mudar (`tests/test_stdlib_only.py`).
- **Toda captura de terminal desta página é renderizada da saída real.** O comando que a produziu
  fica gravado dentro do arquivo da imagem; nada é desenhado à mão.
- **Releases que você confere.** `SHA256SUMS` em toda release desde a v2.5.0, proveniência de build conferida com
  `gh attestation verify` e o selo OpenSSF Best Practices acima.
- **Limites por escrito.** O que o harness não faz é uma seção desta página:
  [Limites honestos](#limites-honestos).

## Times de agentes, sob evidência

Um time de agentes, aqui, são duas ou mais sessões ou subagents de código trabalhando no mesmo
repositório: em paralelo, revisando um ao outro, às vezes disputando a mesma tarefa. Cada um relata
"pronto". O HPP orquestra esse time e decide o que conta como pronto. O lane-kit divide o trabalho em
lanes e waves, distribui os itens num quadro onde as sessões reivindicam, disputam e passam para
revisão, escreve o kickoff de cada lane e inicia sessões do Claude Code ou do Codex pelo Lane
Dashboard (num terminal, no tmux, ou headless sob um supervisor); o `/deliberate` monta um conselho
de várias famílias de modelo. Cada uma dessas coisas começa por uma ação sua, uma ação do Lane
Dashboard que você confirma ou um `/deliberate` que você chama: o HPP não agenda nada, não paga nada,
e o pacote `hpp` não chama modelo. Se você já tem um orquestrador (um agente líder distribuindo
subagents, um script que reparte o trabalho, um job de CI), o HPP fica abaixo dele: ele decide quem
trabalha em quê, e o HPP continua decidindo o que conta como pronto. Cada contrato abaixo tem um
comando que
mostra que ele vale, e as recusas saem com código diferente de zero, então um script pode usá-las
como portões.

O Lane Dashboard é o lane board, a máquina de estados por onde passa todo item (mostrada em
[Cross-model by construction](#cross-model-by-construction)), como página:
`multi-session/lane-kit-1.11.3/scripts/lane_dashboard.py`
o serve em `127.0.0.1` e o redesenha sozinho quando o board muda. Toda ação na página é um comando de
terminal que faz a mesma coisa, e o diálogo dela nomeia esse comando antes de qualquer coisa rodar.

<p align="center">
  <img alt="python lane_dashboard.py serve, gravado de uma execução real: a página Lane Board com as métricas e um backlog de três specs de exemplo em duas waves de dependência; as colunas do board; o comando de terminal python lane_board.py set EXAMPLE-1 CHECKPOINT-READY leva EXAMPLE-1 da coluna Building para Ready for review enquanto a página se atualiza sozinha; o diálogo Approve merge do item red EXAMPLE-2 nomeia o comando de terminal dele, lane_board.py approve EXAMPLE-2, e é cancelado; a troca de idioma passa a página para o português" src="assets/ui/lane-dashboard.gif" width="940">
</p>
<p align="center"><sub>Gravado de uma execução real pelo <code>scripts/record_lane_dashboard.py</code>: um projeto descartável montado pelo <code>scripts/seed_lane_dashboard_demo.py</code> através dos próprios escritores do lane-kit (três lanes, seis itens <code>EXAMPLE-*</code>, três specs), servido pelo <code>lane_dashboard.py serve</code> e aberto num navegador headless. A faixa de terminal embaixo é do gravador: ela traz o único comando que ele rodou e o stdout desse comando. O card anda sozinho, porque o servidor relê o board a cada 0,75 s e avisa a página. O diálogo é cancelado, e o gravador conta todo POST que a página envia — zero —, então nada foi enviado. O comando, o seed e a história medida estão em <code>assets/ui/lane-dashboard.gif.txt</code>.</sub></p>

| o que o time faz | a que o HPP o submete | o comando que mostra |
|---|---|---|
| **dividir o trabalho** | | |
| inspeciona um projeto existente | universo versionado, exclusão de segredos, cobertura estática e dados stale explícitos; propostas de lanes exigem aprovação | `hpp inventory` · `hpp codegraph build` · `hpp lanes propose` |
| planeja trabalho para vários agentes | uma spec compila num WorkGraph; unidades sem aresta entre si dividem a mesma wave, e um ciclo é erro com o caminho nomeado | `hpp work plan` · `hpp work waves` |
| roda sessões lado a lado | cada sessão reivindica uma lane: caminhos, exclusividade, heartbeat; só duas lanes exclusivas vivas nos mesmos caminhos colidem, e uma lane morta nunca colide | `hpp map lane --now` |
| troca mensagens entre agentes | uma mensagem é um arquivo roteado por uma linha `## To: <lane>`; o heartbeat a anuncia no meio da sessão, e um veredito se entrega sozinho à lane a que se refere | lane-kit `evals/mailbox-e2e.sh` |
| escala papéis de desenvolvimento | doze papéis como comandos e subagents, cada um com o conjunto de ferramentas declarado | `hpp graph --view capability --format json` (`agent-roles`) · `ls frameworks/dev-squad-kit-1.3.2/agents` (12) |
| **revisar com independência** | | |
| revisa o trabalho de outro agente | um veredito da lane ou da família de modelo de quem construiu é recusado; as lentes de revisão saem sem `Write` e sem `Edit`; um painel de roteamento julgado pela família de modelo do autor é recusado | `lane_board.py --self-test` · `hpp attest create --maker a --checker a` → exit 2 · `hpp route --deliberation <sessão> --maker-family <família>` |
| roda revisores especialistas | quatro lentes read-only respondem num formato só (`hpp.findings/v1`); o núcleo deriva o veredito e recusa chave que o contrato não define | `hpp findings check` |
| põe vários modelos para deliberar | assentos de pelo menos duas famílias de modelo, um juiz numa lane que nenhum participante usa, primeira rodada cega, parada por regra, e a divergência que perdeu guardada num registro selado | `hpp deliberate plan` · `hpp deliberate record` · `hpp deliberate verify` |
| põe agentes para disputar uma tarefa | um revisor de outra lane e de outra família escolhe o vencedor; os demais viram `NOT-SELECTED`, e o vencedor ainda precisa do próprio `VERIFIED` | `lane_board.py compete` · `lane_board.py select` |
| **aceitar só o que foi provado** | | |
| diz "pronto" | o comando-critério roda com o exit code medido fora do modelo e os artefatos declarados ganham hash; `verified` exige evidência registrada | `hpp evidence run` · `hpp evidence verify` · `hpp status` |
| repete até terminar | o loop só avança por evento registrado; uma tag de conclusão na transcrição não o encerra, e o teto de iterações é o orçamento | `hpp event append` · `hpp status` · gate de loop do operator-kit (testes T1–T4) |
| entrega uma aprovação | presa ao hash da spec, ao commit base e a um snapshot de todos os arquivos; um byte alterado a bloqueia | `hpp attest verify` |
| passa uma vez | `pass@k` e `pass^k` medidos à parte em k execuções | `hpp eval run -k 3 --gate both` |
| compartilha contexto | blocos inteiros sob um orçamento de caracteres, um hash por bloco, os omitidos listados, texto com cara de segredo recusado | `hpp context compile --budget` |
| retoma depois de uma queda | o próximo passo sai do event log encadeado por hash, não de um resumo | `hpp resume` · `hpp event verify` |
| recebe conselho de um modelo | registrado como consultivo e só-para-cima; um decisor é medido em casos rotulados antes de alguém confiar nele | `hpp decide validate` · `hpp decide eval` |

No Claude Code esses módulos rodam nativamente depois que você cola o wiring; no Codex CLI as mesmas
capacidades são comandos explícitos. `hpp graph --view capability --format json` diz qual, por
módulo. A wheel do pip carrega o harness (`hpp`); o lane board, a mailbox, os papéis e as lentes
chegam com os módulos (ver [Quickstart](#quickstart)).

## O problema

Um agente diz "pronto". A frase é fluente, o diff parece plausível e nada conferiu. Os testes que
ele relata podem ter rodado contra um checkout velho, ou não ter rodado; texto num transcript não
é exit code. A aprovação que um revisor deu ontem continua lendo "aprovado" hoje de manhã, depois
de a spec mudar e três arquivos se moverem. Ninguém reabriu, porque nada amarrava a aprovação aos
bytes que ela aprovou.

Duas sessões dividem um repositório. Uma reescreve um módulo enquanto a outra o revisa; a revisão
cai numa versão que não existe mais. Ou o agente que escreveu o código é o que revisa, com os
mesmos pontos cegos e uma caneta na mão: ele "conserta e segue", e o defeito de processo nunca
aparece. Um lock deixado por uma sessão que morreu às 3 da manhã bloqueia todas as outras às 9,
porque um lock morto e um vivo são idênticos.

Depois vêm as falhas que mentem por estarem tecnicamente corretas. Um serviço responde 200 enquanto
o dado é de terça. Um sinal com timestamp no futuro é reportado como fresco. Um contador devolve
zero porque o padrão nunca casou, e zero é lido como "sem problemas". Um loop toma "só mais uma
iteração" além do orçamento. Um resumo restaurado depois de uma queda é tratado como lista de
tarefas, e um passo já concluído roda de novo e sobrescreve o próprio resultado. Nenhuma dessas
levanta erro. É isso que as torna caras.

## Como o harness responde

Cada falha acima tem um mecanismo no código, e cada mecanismo tem um comando que o mostra.

| falha | mecanismo | comando |
|---|---|---|
| "pronto" sem prova | event log append-only; `verified` exige evidência registrada; evento fora de ordem é recusado antes de qualquer escrita | `hpp event append` · `hpp status` |
| aprovação velha | attestation vinculada ao hash da spec, ao commit-base e a um snapshot completo de arquivos rastreados e não rastreados; qualquer divergência bloqueia o reuso | `hpp attest create` · `hpp attest verify` |
| autor revisando o próprio trabalho | maker e checker precisam diferir (ignorando caixa) ou a attestation é recusada; os checkers dos módulos vêm sem `Write` e sem `Edit` | `hpp attest create --maker a --checker a` → exit 2 |
| lock morto, colisão de território | o Lane Map deriva `alive` / `suspect` / `dead` dos heartbeats; lane morta nunca produz colisão | `hpp map lane --now` |
| serviço no ar, dado velho | o Monitor Map separa `healthy`, `stale`, `skew` e `unknown`, com frescor declarado e tolerância de relógio | `hpp map monitor --now` |
| comando perigoso | o classificador de política devolve `ALLOW`, `MANUAL` ou `BLOCK`; `enforce` mapeia para exit 0, 1, 2 | `hpp policy check --mode enforce` |
| paralelismo no chute | o WorkGraph transforma dependências declaradas em waves topológicas; ciclo é erro, não wave vazia | `hpp work waves` |
| um critério citado por um teste que nunca rodou | cada critério de aceite é ligado aos testes cuja docstring o cita; com um relatório JUnit XML da execução, um critério cujos testes foram pulados, nunca coletados ou nem são testes fica `cited_not_run`, e um com teste falhando fica `failed` — citação sozinha nunca conta como execução | `hpp work coverage --junit` (novo na 2.8.0) |
| uma revisão que acha o que por acaso procurou | quatro lentes de revisão sem ferramenta de edição (somente-leitura provado quando sentadas pelo `house_session.py`), cada uma atrás de um tipo de defeito (lacuna de verificação, conjunto parcial, deleção, evidência velha); toda lente responde em `hpp.findings/v1` — código estável, severidade, arquivo e linha, evidência e o universo que inspecionou — e o núcleo deriva o veredito e recusa um documento com chave que o contrato não define | `hpp findings check` (novo na 2.8.0) |
| contexto truncado em silêncio | o compilador encaixa blocos inteiros sob um orçamento em caracteres, registra um hash por bloco e recusa material com cara de segredo | `hpp context compile` |
| uma rodada com sorte | `pass@k` e `pass^k` medidos separadamente em `k` execuções | `hpp eval run` · `hpp benchmark` |
| um conselheiro que ninguém mediu | uma decisão tomada fora do harness é registrada como consultiva e raise-only, com abstenção e falha de instrumento como desfechos; um decisor declarado é medido em casos rotulados antes de ser confiável — o hpp não chama modelo | `hpp decide validate` · `hpp decide eval` (novo na 2.6.0) |
| uma screenshot verde que ninguém consegue re-derivar | o comando-critério que você declara (uma spec end-to-end, uma suíte de testes) roda com o exit code medido fora do modelo e cada artefato declarado vira hash; só passa com exit 0 e cada padrão declarado casando com um arquivo que esta execução escreveu, e `verify` bloqueia registro editado ou artefato alterado — o auto-hash não é assinatura, então um checker roda o comando de novo ou pede uma (`run --sign-key` assina o registro com uma chave SSH, `verify --allowed-signers` a exige); o hpp não dirige navegador | `hpp evidence run` · `hpp evidence verify` (novo na 2.6.0) |
| um retriever que ninguém mediu | um retriever que você declara como comando é pontuado em consultas rotuladas — hit@k, recall@k, precision@k, MRR, nDCG@k — e timeout, crash ou resposta malformada é falha de instrumento contada à parte, nunca zero; a resposta gerada a partir do que ele achou não é julgada | `hpp retrieval eval` (novo na 2.6.0) |
| citações que ninguém resolveu | cada marcador `[ID:x]` precisa nomear um id do contexto a partir do qual a resposta foi escrita: id desconhecido, intervalo ou marcador vazio bloqueia, número sem marcador avisa — um marcador que resolve prova que a fonte existe, não que ela sustenta a frase | `hpp cite check` (novo na 2.6.0) |
| um vencedor escolhido por quem construiu | N lanes constroem, cada uma, a sua tentativa da mesma tarefa; um revisor de outra lane e de outra família de modelo escolhe o vencedor, os perdedores viram um `NOT-SELECTED` terminal, e nenhum candidato chega a `MERGED` antes da escolha — escolher 1 de N é `pass@N`, então o vencedor ainda precisa do próprio `VERIFIED` e de `pass^k` | `lane_board.py compete` · `lane_board.py select` (lane-kit 1.4.0, novo na 2.6.0) |
| uma checagem verde que ninguém tentou quebrar | o critério roda numa cópia do workspace, limpa (tem de passar) e uma vez por mutante (tem de falhar); um mutante que ele deixa passar é um ponto cego nomeado, e um critério que falha na cópia limpa não tem controle e não ganha score | `hpp evidence mutate` (novo na 2.7.0) |
| um painel de agentes concordando consigo mesmo | uma House Session nomeia o modelo pinado e a família de cada assento; exige duas famílias, um juiz fora das lanes dos participantes e um assento dissidente onde a pergunta pede; a primeira rodada é cega e isso é verificável, um assento que não respondeu não é julgado e bloqueia o veredito, a sessão para por regra, e o registro se sela e guarda a dissidência que perdeu; com evidência declarada um `fact` só fundamenta por uma referência que resolve, e um veredito sobre dissidência fundamentada exige o steelman dela pelo juiz (2.8.0) — o painel é medido como um decisor só pela mesma régua; o hpp não chama modelo | `hpp deliberate record` · `hpp deliberate verify` (novo na 2.7.0) |
| instalador que escreve antes de você ler | `hpp init` imprime um plano; `--apply` escreve um arquivo; o wiring do host continua sendo um colar | `hpp init` |

As linhas de medição acima, rodadas de verdade a partir de um repositório vazio: `hpp doctor` confere
o manifesto, `hpp init` imprime o plano e não escreve nada, `hpp eval run -k 3 --gate both` reporta
`pass@k` e `pass^k` separados, e `hpp benchmark -k 3` termina no gate.

<p align="center">
  <img alt="Uma sessão do House Party Protocol renderizada da saída real: hpp doctor, hpp init num repositório vazio, hpp eval run -k 3 --gate both e hpp benchmark -k 3 terminando em gate=PASS" src="assets/terminal/hpp-demo.svg" width="860">
</p>

As linhas de atestação acima, rodadas de verdade num repositório descartável: um autor recusado
como o próprio checker, uma aprovação que verifica, um byte acrescentado a um arquivo commitado, e a
mesma aprovação bloqueada com exit 2.

<p align="center">
  <img alt="Uma aprovação velha recusada, renderizada da saída real: hpp attest create --maker a --checker a sai com 2 (maker and checker must be different non-empty actors); com --checker b a aprovação é registrada; hpp attest verify devolve valid; python -c acrescenta um byte ao app.py; hpp attest verify devolve blocked, mismatches snapshot_digest, exit 2" src="assets/terminal/hpp-attest-demo.svg" width="860">
</p>

## Cross-model by construction

O harness nunca assume um cérebro só. Dois mecanismos independentes, e nenhum deles nomeia modelo:

| afirmação | mecanismo | comando |
|---|---|---|
| o revisor não é o autor | maker e checker têm de diferir, ou a atestação é recusada; o checker de módulo viaja sem `Write` e sem `Edit` | `hpp attest create --maker a --checker a` → exit 2 |
| o veredito registra QUAL revisor | o registro de wave-review carrega a lane e o modelo revisores, então um veredito se rastreia até o cérebro que o deu | `--verdict-by-lane` · `--verdict-by-model` |
| revisor ausente é um estado, não silêncio | quando nenhum checker independente está alcançável, o loop registra o deferimento em vez de passar | `--checker-unavailable` |
| o trabalho é roteado por TIER, não por fornecedor | um pedido declarado resolve para um dos ids de provider que VOCÊ declarou, com piso de risco e fallback só para cima | `hpp route --policy economy\|balanced\|frontier` |

Duas honestidades sobre essa última linha. A rota devolvida NOMEIA um provider — `{'provider': ..., 'tier': ...}` — mas só um que você listou no pedido: o harness nunca escolhe fornecedor que você não declarou, nunca os ranqueia e nunca lê preço. E o shell de que um checker precisa para inspecionar é promessa, não capacidade: `Write` e `Edit` estão ausentes por configuração, enquanto `Bash` é limitado por instrução — então onde isso importa a árvore de trabalho é capturada antes e depois da revisão e comparada; um checker que a tocou invalida os próprios achados (`rules/loop-maker-checker.md`).

Os hosts de hoje são **Claude Code** e **Codex CLI**: mesmo protocolo, mesmos exit codes, mesmos
mapas. Uma lane conduzida por um e revisada pelo outro é o caso comum, não um projeto de
integração.

Aquelas três linhas são uma máquina de estados, não uma convenção. O `lane-kit` mantém um board
append-only por repositório e é o único escritor dele: `CHECKPOINT-READY` só da lane do último evento
de construção do item (`CLAIMED`, `BUILDING` ou `CHECKPOINT-READY`) e só com evidência colada,
veredito só de outra lane **e** de outra família de modelo,
`DEFERRED` como único veredito que um checker inalcançável consegue produzir, e `MERGED` só sobre um
`VERIFIED` que já está no board.

<p align="center">
  <img alt="python lane_board.py render: quatro itens de exemplo num board — EXAMPLE-1 MERGED, EXAMPLE-2 VERIFIED esperando o gate humano, EXAMPLE-3 DEFERRED por falta de checker, EXAMPLE-4 de volta a BUILDING depois de NEEDS-FIX — e então os vereditos cuja lane ainda não foi avisada" src="assets/terminal/lane-board.svg" width="940">
</p>
<p align="center"><sub>O board que aquelas linhas produzem, como o <code>multi-session/lane-kit-1.11.3/scripts/lane_board.py</code> o imprime: quatro itens de exemplo conduzidos pela máquina, cada evento nomeando a lane que o escreveu, a evidência colada no checkpoint e — no caso de veredito — a lane e o modelo que o deram. Duas tentativas foram recusadas no caminho, as duas com <code>exit 1</code>: um veredito vindo da própria lane que construiu (<em>maker≠checker violated: reviewer (exec-b) is the SAME lane as the builder</em>) e o merge de um item 🔴 sem <code>--human-approved</code>. O último bloco mostra vereditos já decididos cuja lane ainda não foi avisada: esta fixture tem a entrega ao mailbox desativada (<code>mailbox.notify_on_verdict: false</code>) para expor efeitos pendentes. Texto renderizado da saída real do comando pelo <code>scripts/render_terminal_svg.py</code>, como as capturas de terminal acima.</sub></p>

## Quickstart

> [!WARNING]
> **Só fontes oficiais.** Este projeto é publicado em
> `github.com/rusharlabs/house-party-protocol` e pelo canal de plugin do Claude Code
> `rusharlabs/house-party-protocol` — em nenhum outro lugar. Uma cópia em outra conta, ou num
> índice de pacotes que este README não nomeia, não é este projeto. Toda release desde a v2.5.0 traz `SHA256SUMS`
> e todo módulo traz `CHECKSUMS.txt`; veja [SECURITY.pt-BR.md](SECURITY.pt-BR.md).

Requisitos: Python 3.10 ou mais novo (`pyproject.toml`), `git` no `PATH` para attestation,
nenhum pacote de terceiro. A CI exercita Python 3.10 a 3.13 em Linux, macOS e Windows
(`.github/workflows/ci.yml`); interpretadores mais antigos não são prometidos porque nada os mede.

### Instalação guiada do bundle — HPP 2.14.0 e posteriores

O HPP 2.14.0 e as versões posteriores incluem a instalação guiada; versões anteriores não incluem
`hpp setup` nem `scripts/setup_hpp.py`. O fluxo planeja e aplica um lote compatível, cria `.hpp/venv`
no projeto e reporta as ações do host separadamente. Veja [docs/SETUP.pt-BR.md](docs/SETUP.pt-BR.md). O padrão é o bundle
`reliable-coding`, com seis módulos; `--all-compatible` seleciona 10 módulos para Claude Code e 9
para Codex CLI. O Codex exclui `claude-dev-kit`.

Clone o produto público uma única vez e rode o bootstrap na raiz desse checkout; use o mesmo checkout
no `--source` de `hpp setup` offline. No Windows PowerShell:

```powershell
python -I -B scripts/setup_hpp.py --target <project> --host claude-code
python -I -B scripts/setup_hpp.py --target <project> --host claude-code --apply
python -I -B scripts/setup_hpp.py --target <project> --host claude-code --all-compatible
```

No Terminal do macOS, use `python3` e o host instalado:

```bash
python3 -I -B scripts/setup_hpp.py --target <project> --host codex
python3 -I -B scripts/setup_hpp.py --target <project> --host codex --apply
python3 -I -B scripts/setup_hpp.py --target <project> --host codex --all-compatible
```

Revise o plano antes de repeti-lo com `--apply`. Aplicar o bootstrap usa `pip` para dependências
fixadas; o core do HPP não chama modelos nem manipula credenciais. Os metadados de propriedade
ficam por padrão em `~/.hpp-setup-state`, fora do projeto; `--state-dir` é uma opção avançada.
O launcher preserva o ambiente Python da aplicação chamadora e encaminha comandos HPP ao runtime
gerenciado no projeto. Mantenha `.hpp/venv`, `.hpp/bin`, `.hpp/runtime-router.json`, recibos,
`.hpp/run.py` e cópias de build retidas fora do Git. A forma offline da CLI e as regras de
recuperação estão em [docs/SETUP.pt-BR.md](docs/SETUP.pt-BR.md).

### Quickstart atual somente da CLI

```bash
pip install git+https://github.com/rusharlabs/house-party-protocol@v2.15.3
hpp doctor
hpp init --target ../your-repo
```

A partir da 2.6.5, toda release é publicada também no PyPI pelo workflow de release, sem token
armazenado: `pip install house-party-protocol==<version>` instala o mesmo wheel.

> **Instalando com um agente?** Cole esta URL nele e mande seguir:
> `https://raw.githubusercontent.com/rusharlabs/house-party-protocol/main/INSTALL_FOR_AGENTS.pt-BR.md`
>
> O [INSTALL_FOR_AGENTS.pt-BR.md](INSTALL_FOR_AGENTS.pt-BR.md) é escrito para o agente, não para
> o senhor: ele identifica o host, confere os pré-requisitos em vez de presumi-los, e obriga o
> agente a ler o plano do `hpp init` para o senhor antes de um único arquivo ser escrito.

<p align="center">
  <img alt="python -m hpp doctor: HPP doctor: ok · modules=10 · hosts=claude-code, codex · hooks=18 (permission gates=9 · llm egress=0)" src="assets/terminal/hpp-doctor.svg" width="474">
</p>
<p align="center">
  <img alt="python -m hpp init --target your-repo --non-interactive --no-animation: six boot lines, then READINESS 9/11 verified · 2 not verified · 0 failed" src="assets/terminal/hpp-init.svg" width="860">
</p>
<p align="center"><sub>Os dois comandos como imprimem a partir de um clone deste repositório. As duas imagens são texto renderizado da saída real por <code>scripts/render_terminal_svg.py</code>; regenere-as depois de qualquer mudança no wizard.</sub></p>

O pacote não tem dependência de runtime e carrega o próprio manifesto e a suíte de benchmark,
então `hpp` — inclusive `hpp benchmark` e `hpp --self-test` — responde de qualquer diretório
depois de instalado (`pipx install git+…` funciona igual). A partir de um checkout, a CLI é o módulo:

```bash
git clone https://github.com/rusharlabs/house-party-protocol.git
cd house-party-protocol
python -m hpp doctor
```

`hpp init` é o planejador de perfil atual, não o instalador guiado de módulos em lote. Ele roda
seis estágios fixos e imprime um plano. Cada linha de abertura completa só quando
o estágio terminou; a prontidão conta checagens que rodaram, e cada item carrega o comando que o
reproduz. O que ele consegue verificar depende de onde o `hpp` roda. Este repositório é a
distribuição emitida — harness, manifesto, os dez diretórios de módulo com seus `CHECKSUMS.txt`,
`marketplace.json` e o instalador de módulos — e, a partir de um clone dele, contra um alvo vazio
(`python -m hpp init --target <dir-vazio> --non-interactive --no-animation`), a saída é:

```text
> detecting host...           ✓ greenfield · 0 existing item(s) preserved
> checking prerequisites...   ✓ python 3.14.3 · protocol 2.1
> mounting profile...         ✓ would-write · host=claude-code · bundle=reliable-coding · policy=audit · 3 default(s)
> loading modules...          ✓ 6 modules · reliable-coding · claude-code · 6/6 checksums verified
> wiring suggestions...       ✓ 7 commands to paste · 0 files written · 17 hooks declaring capabilities
> verifying evidence...       ✓ policy · graph · events · benchmark
> protocol online.

  READINESS  every line is a check that ran; the command below it reproduces it
  ████████████████░░░░  9/11 verified · 2 not verified · 0 failed
```

Esta transcrição medida é um exemplo histórico de `hpp init`, não a saída da instalação guiada. Os
dois itens não verificados são os dois que só uma ação posterior prova: o profile (só plano;
`--apply` o escreve) e o wiring do host (um colar que você faz). A instalação por pip é outro
canal: o wheel carrega o harness, o manifesto e a suíte de benchmark, mas nenhum diretório de
módulo e nenhum `marketplace.json`. O mesmo comando a partir dessa instalação, no mesmo alvo
vazio, mostra:

```text
> detecting host...           ✓ greenfield · 0 existing item(s) preserved
> checking prerequisites...   ✓ python 3.14.3 · protocol 2.1
> mounting profile...         ✓ would-write · host=claude-code · bundle=reliable-coding · policy=audit · 3 default(s)
> loading modules...          ✓ 6 modules · reliable-coding · claude-code
> wiring suggestions...       ✓ 7 commands to paste · 0 files written · 17 hooks declaring capabilities
> verifying evidence...       ✓ policy · graph · events · benchmark
> protocol online.

  READINESS  every line is a check that ran; the command below it reproduces it
  █████████████░░░░░░░  7/11 verified · 4 not verified · 0 failed
```

Os dois itens a mais ali — integridade da distribuição e checksums dos módulos — são reportados
como não verificados porque não há contra o que medi-los, nunca como aprovados. Em qualquer dos
canais nada é escrito até você rodar de novo com `--apply`, e aí exatamente um arquivo é escrito:
`.hpp/profile.json`. `hpp init --json` devolve o mesmo relatório em JSON para CI e agentes;
`--non-interactive`, `--yes` e `--profile` respondem às perguntas sem prompt. A quarta pergunta é
opcional e nova na 2.6.0: `--decision-advisor off|typesafe|openrouter|compatible` registra um conselheiro de decisão
tipada que você mesmo vai integrar (padrão `off`) e imprime como. O conselheiro que o wizard conhece
pelo nome é o Jev, um modelo hospedado de decisão tipada servido pela TypeSafe AI (`typesafe`) e
pelo OpenRouter (`openrouter`); `compatible` aceita qualquer servidor que fale o mesmo formato. O hpp
nunca o chama: o adaptador fica em [examples/typed-decisions](examples/typed-decisions/README.pt-BR.md),
roda só quando você o roda, e `hpp decide eval` o mede contra um baseline antes que alguém confie
nele — o [manual](https://rusharlabs.github.io/house-party-protocol/MANUAL.pt-BR.html#decide) mostra o passo a passo.

Depois do `--apply`, cole o bloco de wiring que o comando imprimiu. Para Claude Code é o canal
nativo de plugin:

```text
/plugin marketplace add rusharlabs/house-party-protocol
/plugin install operator-kit@house-party-protocol
```

Para Codex CLI o mesmo repositório é um marketplace de plugins próprio, para os módulos que
carregam skills (só skills; os hooks ficam desligados):

```text
codex plugin marketplace add rusharlabs/house-party-protocol
codex plugin add operator-kit@house-party-protocol
```

O instalador de módulos copia qualquer módulo suportado para `.agents/hpp/<módulo>` e roda os
smokes declarados; essa cópia é o que instala runtime, scripts e templates. No Claude Code, um
módulo sem hook de plugin é copiado à mão (o README de cada módulo mostra a linha `cp -r`) e o
instalador detecta, liga e verifica. Nos dois casos ele planeja primeiro e aplica só numa segunda
invocação explícita:

```bash
python installers/kit-forge-1.5.8/kit_doctor.py install \
  --kit frameworks/operator-kit-1.8.10 --host codex --target ../your-repo
python installers/kit-forge-1.5.8/kit_doctor.py install \
  --kit frameworks/operator-kit-1.8.10 --host codex --target ../your-repo --apply
```

O instalador faz parte deste repositório, em `installers/kit-forge-1.5.8/kit_doctor.py`, ao
lado dos diretórios de módulo a partir dos quais ele instala. Uma instalação por pip não carrega
nem um nem outro, e o `hpp init` avisa isso no bloco de wiring quando não encontra o instalador
ao lado do manifesto.
`hpp install --bundle reliable-coding --host codex --target ../seu-repo` é outro comando:
imprime um recibo com `"mode": "plan-only"` e não copia nada.

## Harness, protocol, módulos, distribuição

O produto é em camadas, e as camadas não se trocam entre si.

```text
harness        python -m hpp          the operating surface: doctor, init, event log,
                                      attestation, maps, WorkGraph, policy, routing, eval,
                                      decision records, evidence bundles, retrieval eval,
                                      citation check, House Session
   │
protocol       hpp.manifest.json      the invariants: roles, loop transitions and gates,
                                      exit codes, host coverage, monitors, bundles
   │
modules        ten versioned dirs     installable capabilities; each stands alone
   │
distribution   marketplace · copy     Claude Code plugin channel · Codex CLI plugin channel
                                      (skills) and verified copy
```

`hpp doctor` valida o manifesto e, quando `marketplace.json` está ao lado dele, cruza cada caminho
de módulo, versão e manifesto de plugin. Neste repositório ele imprime
`HPP doctor: ok · modules=10 · hosts=claude-code, codex · hooks=18 (permission gates=9 · llm egress=0)`; o cruzamento só aparece em
`hpp doctor --json`, onde `distribution` lê `{"checked": true, "codex_marketplace": {"checked": true, "plugins": 7}, "modules": 10, "status": "ok"}` — os sete são os módulos do canal de plugin do Codex.
A partir de uma instalação por pip a linha única é a mesma e o campo lê
`{"checked": false, "status": "source-contract"}`, porque nenhum `marketplace.json` está ao lado
do manifesto empacotado.

O loop do protocol são cinco transições, cada uma atrás de um gate nomeado:

```text
planned --work_started--> active --evidence_recorded--> evidenced --check_passed--> checked
        [scope]                   [fresh-evidence]                 [read-only-checker]

checked --human_approved--> approved --verified--> verified
        [human]                      [closure]
```

`hpp status` projeta o event log nessa máquina e nomeia o próximo passo; `hpp resume` devolve a
mesma resposta em JSON. Nenhum dos dois pede a um modelo que lembre de alguma coisa.

## Seleção consultiva de skills

Use `hpp skills catalog`, `hpp skills recommend` e `hpp skills graph` para inspecionar skills locais e relações com módulos. Decisões tipadas opcionais são importadas explicitamente; o HPP não chama modelos nem instala skills. Veja [roteamento de skills](docs/SKILL-ROUTING.pt-BR.md).

## O que cada módulo resolve

| módulo | versão | uma linha |
|---|---|---|
| `operator-kit` | 1.8.10 | done gate com exit code real, política de comando em `audit` ou `enforce`, loops governados com charter e condições de parada, runner standalone de `pass@k` / `pass^k`, preflight, dois agentes checkers entregues sem `Write` nem `Edit` |
| `lane-kit` | 1.11.3 | um quadro de lanes para sessões concorrentes: claim, território, liveness, maker ≠ checker, e um roteador que escolhe checker de outro provedor |
| `continuity-kit` | 1.6.2 | handoff escrito antes de parada ou compactação, comandos de re-derivação em vez de estado lembrado, guardas contra replay de passo concluído |
| `health-kit` | 1.4.9 | sondas de serviço config-driven que gravam um cache que a statusline lê sem tocar a rede; saúde de serviço separada de saúde de dado |
| `gotcha-memory` | 1.1.10 | registra comandos que falharam por família de erro, detecta recorrência, injeta a lição antes da próxima execução; warn-only, segredo redigido por forma |
| `kit-forge` | 1.5.8 | monta módulos a partir das fontes, faz lint de IP e PII, instala em seis estágios, escreve e verifica `CHECKSUMS.txt`, confere o marketplace |
| `claude-dev-kit` | 1.3.13 | autoria de skills, hooks e plugins para Claude Code, wiring reversível de settings, secret scan na escrita |
| `dev-squad-kit` | 1.3.2 | doze papéis de desenvolvimento como comandos e subagents com tools explícitos, mais skills de leitura e consolidação paralelas |
| `agent-framework-wizard` | 1.2.9 | scaffold em seis passos para um projeto novo de agente ou skill, respondível por arquivo em execução não interativa |
| `supabase-pack` | 1.2.7 | auditoria de RLS por `pg_policies` e advisors em vez de flag de tabela; scaffold de Edge Function |

O bundle `reliable-coding` são os seis primeiros. Cada módulo instala sozinho; `integrates_with`
no manifesto é composição opcional, `requires` é dependência dura, e hoje nenhum módulo requer
outro. A cobertura por host é declarada módulo a módulo como `native`, `explicit-command` ou
`unsupported`; `claude-dev-kit` é `unsupported` no Codex CLI, e o `hpp init` para em vez de
planejá-lo ali.

## Provando uma instalação

Uma afirmação sobre o harness só é aceita com o comando ao lado. Estes são os que o projeto roda
sobre si mesmo.

```bash
python -m hpp doctor                      # manifest contract; distribution when present
python -m hpp benchmark -k 3              # ten executable controls, three runs each
python -m hpp --self-test                 # capability graph non-empty + benchmark gate
python -m pytest tests -q                 # stdlib-only suite, no network
python -m hpp policy check --mode enforce --command "rm -rf src"   # exit 2, BLOCK
python -m hpp graph --view operational --format json | sha256sum   # same hash on every run
```

Os dez controles do benchmark executam, cada um, um mecanismo real com caso positivo e negativo:
contrato do manifesto, enforcement de política, waves do WorkGraph, colisão de lane, frescor de
monitor, proveniência de contexto, piso de roteamento, gate de evento/evidência, determinismo de
grafo e attestation de evidência. `pass^k = 1.00` é exigido para o gate passar. O arquivo da suíte
e o hash dele estão no relatório JSON (`hpp benchmark -k 3 --json`). Veja [PROOF.pt-BR.md](docs/PROOF.pt-BR.md)
para a matriz de claims e [BENCHMARK.pt-BR.md](docs/BENCHMARK.pt-BR.md) para os cenários.

Neste repositório, `python installers/kit-forge-1.5.8/kit_doctor.py verify <dir-do-módulo>`
compara cada arquivo de um módulo com o seu `CHECKSUMS.txt`, e
`python installers/kit-forge-1.5.8/kit_doctor.py marketplace .` confere a árvore inteira.

Algo confuso, mais lento do que devia, ou uma peça que você deixou de usar?
`python -m hpp doctor --report` imprime o link do formulário de feedback com o título preenchido e,
abaixo, o relatório para colar (versões, plataforma, contagens; nenhum caminho da máquina). Ele não
faz chamada de rede; nada é enviado até você abrir o link.

## Limites honestos

- HPP é uma CLI. Não há daemon, scheduler, fila, servidor, banco ou telemetria remota. Se uma
  checagem não rodou, nada a rodou.
- HPP nunca chama modelo. O roteamento devolve um tier e um id de provedor a partir de declarações
  que você passa; não escolhe fornecedor, nome de modelo nem preço.
- O HPP só orquestra times de agentes por ação sua. O pacote `hpp` não inicia agente nem agenda nada;
  o lane-kit só inicia uma sessão por ação sua (uma ação do Lane Dashboard que você confirma, ou os
  assentos de um `/deliberate` que você chama), e nada inicia ou reinicia um agente por relógio.
  Lanes, waves e House Sessions são contratos e projeções sobre o que os seus hosts rodam, e um
  veredito só impede algo quando um hook, um job de CI ou uma pessoa o chama.
- Os mapas são projeções de manifestos, event logs e JSON que você fornece. O Monitor Map não sonda
  nada; você fornece `last_signal`. O Lane Map não conhece suas sessões; você fornece heartbeats.
  `--now` é explícito para que nenhuma projeção dependa do relógio ambiente.
- O orçamento de contexto é medido em caracteres, não em tokens.
- O classificador de política é um conjunto de regras pequeno e explícito (remoção recursiva em
  qualquer ordem de flags, force push, push em `main`/`master`, `curl | sh`, `DROP`/`TRUNCATE`, e
  `MANUAL` para qualquer push ou transferência de saída). Ele nunca executa o comando e não afirma
  pegar toda forma destrutiva.
- A attestation exige `git`. Ela faz hash da identidade do remoto e guarda o hash, não a URL. Ela
  amarra um veredito a bytes; não julga se o veredito estava certo.
- No Claude Code, hooks de lifecycle são nativos depois que você cola o wiring. O Codex CLI tem
  hooks de lifecycle próprios, mas os hooks do HPP são escritos para o Claude Code: cada
  manifesto de plugin do Codex carrega um objeto de hooks vazio para que o Codex não os carregue,
  e no Codex as mesmas capacidades são comandos explícitos. `hpp doctor` e o manifesto reportam
  isso como `native`, `explicit-command` ou `unsupported`, e nenhum adaptador finge o contrário.
- `hpp init` escreve um arquivo com `--apply` e nunca edita `settings.json`, hooks ou
  `AGENTS.md`. Ligar hooks continua sendo ação humana.
- O benchmark prova o harness no checkout e na plataforma em que rodou. Não diz nada sobre a
  qualidade de modelo algum.

## Ordem de leitura

Cada documento existe em inglês (a fonte) e em português (`.pt-BR.md`); os links abaixo apontam para
a versão em português. [MANIFESTO.pt-BR.md](MANIFESTO.pt-BR.md) — o que o projeto defende e recusa ·
[CONCEPTS.pt-BR.md](docs/CONCEPTS.pt-BR.md) — o vocabulário, com o que cada termo não é ·
[METHOD.pt-BR.md](docs/METHOD.pt-BR.md) — o método de trabalho, um comando por prática ·
[ARCHITECTURE.pt-BR.md](docs/ARCHITECTURE.pt-BR.md) — como as peças se encaixam e o que deliberadamente não
existe · [GRAPH-MODEL.pt-BR.md](docs/GRAPH-MODEL.pt-BR.md) · [LOOPS.pt-BR.md](docs/LOOPS.pt-BR.md) ·
[BENCHMARK.pt-BR.md](docs/BENCHMARK.pt-BR.md) · [PROOF.pt-BR.md](docs/PROOF.pt-BR.md) · [BRAND.pt-BR.md](docs/BRAND.pt-BR.md) — a identidade ·
[DESIGN.pt-BR.md](docs/DESIGN.pt-BR.md) — os tokens, os componentes e o que um pull request com
interface tem de satisfazer ·
[PROJECT-INVENTORY.pt-BR.md](docs/PROJECT-INVENTORY.pt-BR.md) · [TIPS.pt-BR.md](docs/TIPS.pt-BR.md) · [manual](https://rusharlabs.github.io/house-party-protocol/MANUAL.pt-BR.html) · [catálogo](https://rusharlabs.github.io/house-party-protocol/CATALOG.pt-BR.html) ·
[CHANGELOG.pt-BR.md](CHANGELOG.pt-BR.md) · [ROADMAP.pt-BR.md](ROADMAP.pt-BR.md) — a direção dos
próximos doze meses, e o que o projeto não vai fazer · [GOVERNANCE.pt-BR.md](GOVERNANCE.pt-BR.md) —
quem decide, como uma release é feita e o plano de continuidade ·
[ASSURANCE-CASE.pt-BR.md](docs/ASSURANCE-CASE.pt-BR.md) — o modelo de ameaças e o código que contém
cada ameaça · [AGENTS.pt-BR.md](AGENTS.pt-BR.md) para agentes trabalhando neste
repositório.

## Desenvolvimento

Os diretórios de módulo na distribuição são artefatos emitidos. Mudanças nascem nas fontes,
ganham um teste que falha antes do conserto e passa depois, e passam pela forja. Antes de declarar
qualquer coisa pronta:

```bash
python -m pytest tests -q
python -m hpp doctor
python -m hpp benchmark -k 3
```

## Licença

MIT. Copyright (c) 2026 Max Parisi, Rushar Labs. Código incorporado sob outra licença mantém
junto de si o aviso que essa licença exige (arquivos `NOTICE`).
