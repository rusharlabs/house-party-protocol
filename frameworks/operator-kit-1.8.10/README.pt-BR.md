[English](README.md) · [Português](README.pt-BR.md)

# Operator Kit

Camada portátil de **operação disciplinada com IA/Claude** — verdade-antes-de-done,
execução autônoma com guardrails, planejamento spec-driven, paralelismo com teto,
memória que se cura, comunicação direta. **Não é sobre nenhum ecossistema específico**:
cai em **qualquer projeto** e é re-tunado por **um único arquivo de config**
(`operator-profile.yaml`). Os mecanismos (scripts/hooks/skills/output-styles) são
**inertes e genéricos** — toda a personalização vive no profile. Trocar o perfil → mesmo
kit, comportamento oposto (conservador p/ cliente, agressivo p/ hacking), zero edição de
código. Não faz multi-sessão (`lane-kit`) nem handoff de sessão (`continuity-kit`) — este
kit é a camada de disciplina de execução, não de continuidade.

## Pré-requisitos + APIs externas

| Requisito | Versão mínima | Obrigatório? |
|---|---|---|
| Python | 3.9 | sim |
| PyYAML | qualquer | sim — mecanismo central de config só funciona de verdade com ela |

Serviços externos: **nenhum fixo.** `urllib.request` em `health_probe.py`/`drift_check.py`
aponta para alvos que o SEU `operator-profile.yaml` declara (`health.probes`, default
`[]`) — genérico, não um serviço embutido no kit. **Nunca `ANTHROPIC_API_KEY`** — regime
é assinatura/quota, não pay-per-use.

## O que tem nesta pasta

As contagens abaixo foram medidas com `ls scripts | wc -l` (17) e `ls skills | wc -l` (13)
no módulo emitido.

```
operator-kit/
├── README.md · README.pt-BR.md   ← this file (and its Portuguese twin)
├── profile.example.yaml          ← commented template to copy into a new project
├── (create operator-profile.yaml from profile.example.yaml — not versioned)
├── install/
│   └── kit.install.yaml          ← manifest read by kit_doctor.py install (6 stages)
├── _lib/
│   ├── profile_loader.py         ← finds + reads the profile (stdlib + PyYAML). EVERY mechanism imports from here.
│   ├── concurrency.py            ← ceiling of simultaneous agents (concurrency.max_agents)
│   └── launcher.py               ← resolves the right Python launcher (never hardcodes "py")
├── scripts/                      ← 17 scripts: done_gate, verify_ladder, preflight, debt_ledger,
│                                    goal_ledger/goal_review, passk_eval, audit_plan,
│                                    determinism_harness, distill_corrections, drift_check,
│                                    health_probe, live_count, status_now, delta_inventory,
│                                    gate_sheet_panel, claude_md_from_profile
├── hooks/                        ← 9 hooks (hooks.json wires all of them, WARN-only): operation_guard_
│                                    portable, snapshot_rollback_gate, external_send_draft_gate,
│                                    fact_force_gate, secret_scan_on_write, project_root_confirm,
│                                    rule_capture, loop_gate, autoprompt_resume — plus pyrun.sh
│                                    (resolves the project's Python interpreter for every hook)
│                                    and loop_gate under its former name, a deprecated alias
│                                    kept until 3.0 (not wired by hooks.json)
├── skills/                       ← 13 skills: delegate-with-handback, parallel-dispatch,
│                                    adversarial-refuter, gated-improvement-proposal,
│                                    loop-driver, pre-clear-boot-block, live-source-prover,
│                                    gate-sheet-collector, doc-consolidator-dedup,
│                                    dual-report-builder, rls-audit, supabase-edge-scaffold,
│                                    claude-md-from-profile
├── agents/                       ← 6 read-only sub-agents: refutador, silent-failure-hunter and
│                                    4 review lenses (lens-verification-gap, lens-partial-set,
│                                    lens-deletion, lens-stale-evidence) answering in hpp.findings/v1
├── commands/                     ← /loop-gate, /cancel-loop-gate (the former names stay as
│                                    deprecated aliases until 3.0)
├── evals/                        ← loop-gate-T1-T4.sh (proof of the loop)
├── evolve/                       ← instinct_promote.py (recurring done_gate failure → candidate; only a human promotes)
├── statusline/
│   └── statusline.py             ← composable status bar (segments configured in the profile)
├── templates/
│   └── loop-charter-template.md  ← fill-in anatomy of an autonomous loop
├── rules/                        ← 13 universal rules (.claude/rules/*.md) — see the table below
├── docs/
│   ├── HOOK-SKILL-STANDARDS.md   ← hook/skill/sub-agent conventions
│   └── MCP-RUNBOOK.md            ← how to discover, test and diagnose MCP servers
├── output-styles/
│   ├── direct-register.md        ← tone: direct, plain error reporting, banned phrases
│   └── execute-100pct.md         ← LC-2: authorised → executes the whole scope in batch
├── LOOP-GATE.md                  ← doctrine of the /loop-gate loop
├── SETTINGS-WIRE.md              ← ready-to-paste blocks for settings.local.json — HUMAN gate
├── AGENTS.md                     ← Codex CLI entry point (what Codex reads on --host codex)
└── LICENSE · CHECKSUMS.txt · SANITIZATION.md   ← added by the forge at emission
```

## Instalar via plugin (1 clique)

```bash
/plugin marketplace add rusharlabs/house-party-protocol
/plugin install operator-kit@house-party-protocol
```
O `.claude-plugin/plugin.json` declara `commands/`, e o Claude Code carrega sozinho o `hooks/hooks.json`: os 9 hooks são
armados automaticamente (via `${CLAUDE_PLUGIN_ROOT}`), e skills, commands, agents e
output-styles são auto-descobertos. **statusLine** continua manual (limite do Claude
Code: plugin não embute `statusLine`) — ver `SETTINGS-WIRE.md` §3.

No Codex CLI o mesmo repositório é um marketplace de plugins próprio, e o operator-kit é um dos
plugins dele:

```bash
codex plugin marketplace add rusharlabs/house-party-protocol
codex plugin add operator-kit@house-party-protocol
```
Lá o plugin registra as 13 skills do módulo e nada mais: o `.codex-plugin/plugin.json` dele
carrega um objeto `hooks` vazio, então os hooks, commands, agents, output-styles e rules continuam sendo
do Claude Code, e o runtime (scripts e hooks) continua vindo pela cópia verificada abaixo
(`--host codex`).

## Instalar por cópia

Na distribuição emitida este módulo vive em `frameworks/operator-kit-1.8.10/`
(o diretório carrega a versão — declare-a uma vez, em `KIT`). O instalador é
`installers/kit-forge-1.5.8/kit_doctor.py`; rode-o da raiz da distribuição. Ele planeja
primeiro e só escreve numa segunda invocação explícita com `--apply`:

```bash
KIT=frameworks/operator-kit-1.8.10
cp -r "$KIT" ../your-repo/operator-kit        # the copy itself (kit_doctor does not copy on claude-code)
python installers/kit-forge-1.5.8/kit_doctor.py install --kit "$KIT" --host claude-code --target ../your-repo
python installers/kit-forge-1.5.8/kit_doctor.py install --kit "$KIT" --host claude-code --target ../your-repo --apply
# Codex CLI: --host codex — the installer copies the module into .agents/hpp/operator-kit
#            and each skill into .agents/skills/hpp-operator-kit-<skill>; no cp -r needed
```
O estágio `profile` copia todo `*.example.*` da raiz do módulo para o alvo, tirando o
`.example` — então `profile.example.yaml` chega como `profile.yaml` (nunca sobrescrito se
já existir). Os loaders leem **`operator-profile.yaml`**: renomeie a cópia (ou aponte
`OPERATOR_PROFILE` para ela) e depois ajuste manualmente: `language`, `paths.*`,
`autonomy.default`, `intensity.default`, `concurrency.max_agents`,
`guardrails.protected_paths`/`protected_branches`, `verification.done_criteria` com os
comandos reais do seu stack. Smoke test:
```bash
python operator-kit/_lib/profile_loader.py             # prints the resolved profile
python operator-kit/scripts/done_gate.py --self-test   # self-test OK
python operator-kit/scripts/done_gate.py --profile py  # runs the 'py' criteria of the profile
```
**Se o seu profile é anterior à 2.6.0, ele continua funcionando e você não precisa mexer nele.** As
chaves eram portuguesas até a 2.5.0 e agora são inglesas — ortografia antiga `projeto`→`project`, `idioma`→`language`, `verificacao`→`verification`, `memoria`→`memory`, e assim por diante; a tabela completa está no `_lib/profile_loader.py`.
O loader lê a chave inglesa primeiro e cai na grafia antiga em qualquer profundidade, imprime uma
linha por chave antiga no stderr e não muda exit code nenhum; uma chave nova explícita vence a
antiga obsoleta. **A partir da v3.0 a grafia antiga deixa de ser lida** — renomeie as chaves
antes disso.

gitignore do `paths.resume_pointer` (ex.: `.claude/RESUME-NEXT.md`). Output-styles:
copiar `output-styles/*.md` p/ `.claude/output-styles/` do projeto e ativar com
`/output-style`.

## O que o instalador detecta

O estágio `detect` classifica o alvo (só leitura) com exatamente estes três rótulos:

```
greenfield    -> no prior config in the target; profile stage would copy profile.example.yaml -> profile.yaml
in-progress   -> .claude/ exists, or settings(.local).json already has hooks/statusLine, or a real
                 profile is present, or the repo has more than 3 commits: reported, never overwritten (skip-exists)
re-run        -> this kit+target pair is already in the registry (~/.claude-kits/registry.json)
```

Este kit **não tem `questions:`** no `kit.install.yaml` (deliberado, YAGNI) —
`operator-profile.yaml` tem ~15 blocos de config real demais para caber em perguntas
discretas de installer; o caminho certo é copiar o example e ajustar manualmente (o
estágio `profile` já faz a cópia; nada além disso seria honesto).

## O que é seguro rodar de novo

O estágio `profile` **nunca sobrescreve** um profile que já existe. Todos os 9 hooks e os
17 scripts degradam para defaults seguros se o profile estiver ausente/malformado (nunca
quebram o chamador). Rodar `kit_doctor.py install --apply` de novo é seguro: customização
no profile sobrevive.

## Wiring manual (gate humano — nunca automático)

> Editar `.claude/settings.local.json` é gate humano nesta doutrina — sessões
> automatizadas têm trava explícita contra auto-editar arquivo de settings/hooks. Ver
> `SETTINGS-WIRE.md` para os blocos completos de colar (os 9 hooks + a statusLine).

Smoke test pós-wire:
```bash
python operator-kit/hooks/autoprompt_resume.py --self-test
python operator-kit/scripts/done_gate.py --self-test
```

### `fact_force_gate` — o primeiro toque, e só o primeiro

| Hook | Evento | Matcher | Exit | O que faz |
|---|---|---|---|---|
| `hooks/fact_force_gate.py` | `PreToolUse` | `Bash`, `Edit\|Write\|MultiEdit` | sempre 0 · o WARN viaja como `additionalContext` do PreToolUse (nunca bloqueia) | Avisa uma vez por sessão antes da primeira escrita num arquivo que já existe, e uma vez por forma de comando destrutivo sem rollback escrito |

O resto do kit diz *o que* conferir; este hook lembra *se você conferiu*. O primeiro
`Edit`/`Write` num arquivo existente avisa e nomeia os três fatos — importadores, schema,
rollback — e marca o caminho, então a próxima escrita nele é silenciosa. O aviso viaja como
`additionalContext` do PreToolUse, o único canal que o modelo lê sem a ferramenta ser bloqueada
(exit 1 só chegaria ao terminal). Arquivo que ainda não
existe nunca avisa: nada importa o que ninguém consegue importar. Comando Bash destrutivo (a
tabela de verbos é reusada de `snapshot_rollback_gate.py`, mais `git push --force`) avisa uma
vez por forma de comando e pede o rollback por escrito. O estado de sessão vive em
`$HPP_FACT_FORCE_STATE_DIR` (padrão: uma pasta no diretório temporário do sistema), expira em
30 minutos e é limitado a 500 entradas; se não puder ser escrito o hook libera, porque um gate
sem memória negaria o mesmo edit para sempre.

**Limite conhecido, impresso no próprio aviso:** num lote paralelo só o *primeiro* edit é
avisado — os irmãos encontram o caminho já marcado e passam, e nada é revertido. Ele atrasa a
primeira mão, não o lote. **Por que nunca bloqueia:** medido sobre 6708 chamadas Bash reais,
53 dispararam (0,79 %), das quais 7 eram o verbo citado em prosa dentro de heredoc ou numa
lista entre aspas — **7 em 6708, ou 0,10 % de todas as chamadas**. Não ser zero é não poder
bloquear.

Dois números, dois denominadores, e a diferença importa mais que qualquer um deles. As 6708
chamadas vieram de transcripts locais de sessão: eles não viajam, então **aquela medição não é
reproduzível a partir deste repositório** — ela é relatada, não provada. O que viaja é
`tests/.../fixtures_fact_force_corpus.json`: 146 comandos sintéticos cujas famílias e
proporções vêm daqueles transcripts, e onde as mesmas 7 formas são **7 de 128 casos benignos =
5,5 %**. A fixture é mais densa em casos de borda que a realidade, de propósito: ela é um
orçamento de regressão, não uma estimativa do que você vai ver. Re-derive você mesmo com
`pytest tests/.../test_fact_force_gate.py -k false_reject`. Use `HPP_FACT_FORCE=off` para ceder o gate inteiro (faça isso quando outro
gate de primeiro-toque já estiver instalado no mesmo host — dois gates negando o mesmo edit
ensinam o operador a ignorar os dois), ou `HPP_FACT_FORCE_EXEMPT="*.md,notes/*"` para isentar
caminhos.

## Princípio de construção

**Reusar / generalizar / ativar — nunca duplicar (LC-3).** O kit estende o que já existe
em vez de criar paralelos; os mecanismos de loop/verificação
(`loop_gate`, `determinism_harness`, `passk_eval`, `debt_ledger`) foram construídos a
partir da doutrina já codificada em `rules/` (cada mecanismo é a tradução de uma
regra do próprio kit em código — a sua implementação
literal).

## Lentes de revisão

Cada lente é um sub-agente sem ferramenta de edição que revisa uma mudança atrás de **um** tipo de defeito e
responde com um documento `hpp.findings/v1`: um `code` estável, uma `severity`, `file` e `line`, a
`claim` e a `evidence` em que se apoia, e `inspected`, o universo que ela olhou. O núcleo confere a
forma e deriva o veredito (`python -m hpp findings check FILE...`: exit 0 nada encontrado, 1 algo
encontrado, 2 um documento que quebra o contrato — uma chave que ele não define, um `inspected`
vazio, o mesmo achado duas vezes).

| lente | o que procura |
|---|---|
| `lens-verification-gap` | comportamento que a mudança acrescenta ou altera e que nenhum teste perceberia quebrar |
| `lens-partial-set` | uma mudança aplicada a alguns membros de um conjunto (chamadores, cópias, idiomas, casos) e não aos outros |
| `lens-deletion` | algo removido enquanto código, testes, docs ou configuração ainda dependem dele |
| `lens-stale-evidence` | prova citada para a mudança que é anterior a ela, nomeia outra revisão ou nunca foi rodada de novo |

Elas não têm ferramenta de edição de arquivo; o somente-leitura delas é **provado** quando são sentadas pelo `house_session.py` do módulo de lanes (o worktree ganha impressão digital em volta de cada resposta), e é instrução nos outros casos. Rode-as em paralelo sobre o mesmo diff, cada uma na sua lane; elas são os assentos de um painel de revisão.

## `rules/` — doutrina instalável (13 regras + 1 doc)

Além dos mecanismos (scripts/hooks/skills), o kit traz a **doutrina em texto** por trás
deles: 13 arquivos de `.claude/rules/*.md` + `docs/HOOK-SKILL-STANDARDS.md`,
generalizados e prontos pra instalar em qualquer projeto.

**Como instalar:** copiar `rules/*.md` para o `.claude/rules/` do projeto-alvo (cada um
já carrega seu próprio header `Auto-Trigger`/`Keywords`/`Prioridade` para auto-routing),
OU referenciar os arquivos direto do `CLAUDE.md` do projeto se preferir doutrina central
em vez de lazy-loading por keyword.

| Regra | Doutrina (1 linha) | Mecanizada por (deste kit) |
|-------|---------------------|------------------------------|
| `learned-corrections.md` (LC-1/2/3) | Auditar a fonte ao vivo antes de citar número; executar 100% quando autorizado; grep antes de criar/classificar | `scripts/live_count.py`, `scripts/audit_plan.py`, `scripts/drift_check.py`, `scripts/distill_corrections.py` |
| `stale-replay-guard.md` (LC-4) | Contexto restaurado é referência histórica, não fila de execução — nunca re-disparar o que já rodou | `hooks/autoprompt_resume.py`, `skills/pre-clear-boot-block` |
| `epistemic-standards.md` | Separar FATO (com fonte) de RECOMENDAÇÃO; declarar confiança; nunca inventar | `skills/live-source-prover`, `scripts/live_count.py`; com o núcleo HPP, `python -m hpp cite check` — parcial: ele resolve só marcadores no estilo `[ID:x]`, então os formatos de citação das próprias regras precisam de `--marker`, e um marcador de intervalo é recusado |
| `agent-integrity.md` | Todo conteúdo gerado sobre um agente/persona deve ser rastreável à fonte, nunca inventado | doutrina de referência (sem mecanismo dedicado neste kit); com o núcleo HPP, `python -m hpp cite check` prova que cada marcador resolve — parcial: só marcadores no estilo `[ID:x]`, e não se a fonte sustenta a frase |
| `no-secrets-in-memory.md` | Nunca credencial em plaintext em arquivo que persiste (memória/doc/rule) | `hooks/secret_scan_on_write.py` |
| `gateguard.md` | Fato (importadores/schema/rollback) antes do 1º Edit; rollback+autorização+verify antes de Bash destrutivo | `hooks/fact_force_gate.py`, `hooks/snapshot_rollback_gate.py`, `hooks/project_root_confirm.py` |
| `loop-operator.md` | Pré-flight (baseline+rollback+branch) + 4 stop-conditions + ação tripla (pausa+aviso+demote) | `hooks/loop_gate.py`, `templates/loop-charter-template.md` |
| `loop-cost-budget.md` (LC-5) | Orçamento de tokens/custo é condição de parada de 1ª classe, declarada ANTES do loop rodar | `hooks/loop_gate.py` (kill-switch), `operator-profile.yaml` (`concurrency.max_agents`) |
| `loop-maker-checker.md` | Quem constrói não é quem aprova; checker roda em modelo diferente, read-only | `skills/adversarial-refuter`, `skills/gated-improvement-proposal`; `lane_board.py compete`/`select` (`lane-kit`) quando N construtores competem |
| `loop-passk.md` | pass@k mede capacidade, pass^k mede regressão — 1 run verde não prova nada | `scripts/passk_eval.py`, `scripts/determinism_harness.py`; com o núcleo HPP, `python -m hpp decide eval` e `python -m hpp retrieval eval` |
| `loop-patterns-catalog.md` | Catálogo de 6 arquiteturas de loop autônomo (qual formato usar antes de armar um) | `templates/loop-charter-template.md` (referência ao escolher a forma); `lane_board.py compete`/`select` (`lane-kit`) para escolher 1 de N variações |
| `agent-cognition.md` | Protocolo de como um agente/persona deve carregar identidade e raciocinar em cascata | doutrina de referência (aplica-se a projetos com agentes/personas) |
| `partial-autonomy-slider.md` | Autonomia em slider (0-5) + intensidade (lite/full/ultra/off) — dimensões ortogonais; promoção exige eval real, demoção é automática em incidente | `operator-profile.yaml` (`autonomy.default`, `intensity.default`), `hooks/operation_guard_portable.py` |
| `docs/HOOK-SKILL-STANDARDS.md` | Convenções de hook/skill/sub-agent (timeout, exit codes, allowedTools explícito) | aplica-se a todos os hooks/skills deste próprio kit |

## Prova / aceite (saída real, executada)

```bash
python scripts/done_gate.py --self-test
```
```
self-test OK
```
<!-- executado: 2026-09-22 · exit=0 -->

## Desfazer

```
- Plugin:  /plugin uninstall operator-kit@house-party-protocol
- Copy:    remove the operator-kit/ folder from the project + revert the blocks pasted into
           settings.local.json by hand (removal is a human gate too)
- Resume pointer: rm .claude/RESUME-NEXT.md (ephemeral, regenerated at the next Stop)
```

## Portabilidade honesta

- Os scripts/output-styles/templates aqui são **100% portáteis** (só dependem de Python
  stdlib + PyYAML + git).
- Todos os 9 hooks degradam para defaults seguros sem profile — nenhum quebra o
  chamador.
- Um pequeno subconjunto de mecanismos de análise (`drift_check.py`, `live_count.py`)
  produz resultados mais ricos quando o projeto-alvo tem sua própria estrutura de
  `docs/plans/` — funcionam em qualquer projeto, mas o valor cresce com a convenção.
