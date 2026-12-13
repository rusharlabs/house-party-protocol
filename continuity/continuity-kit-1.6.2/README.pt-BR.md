[English](README.md) · [Português](README.pt-BR.md)

# Continuity Kit

Uma sessão de agente sobrevive a parada/`/clear`/crash sem perder o próximo passo. O
handoff (schema `handoff-v2.0`) grava um bloco git (branch/commit/staged) + um
`re_derive_cmd` (LC-1 — re-derivar o state ao vivo, nunca confiar no que ficou escrito)
+ um `verify_first_cmd` (LC-4 — antes de continuar uma ação que o handoff descreve,
verificar se ela já foi feita, nunca re-disparar cego). Inclui também **doc-rollup**
(histórico/evolução do projeto que se consolida sozinho, com degradação embutida acima
de limiares de tamanho). Não faz multi-sessão/lanes — para isso, ver `lane-kit`, que
complementa este kit: os dois são recomendados juntos, e nenhum exige o outro. Cada handoff
pertence a uma lane, resolvida na ordem do lane-kit: `CLAUDE_LANE_ID`, depois o payload do hook,
depois o terminal do Orca (`orca-<id>`), depois `solo`. Uma sessão iniciada com `CLAUDE_LANE_ID=exec-a` recebe o handoff de `exec-a`, e o
guard do Stop procura, e grava, o handoff dessa lane. Quando essa lane não tem handoff próprio, o
`handoff_inject.py` cai no handoff mais novo de qualquer lane (o `HANDOFF-CURRENT-*.json`
modificado por último que carrega como JSON), injeta esse e grava `consumed` na lane desse handoff —
então uma sessão de lane ainda sem handoff recebe o de outra lane.

## Pré-requisitos + APIs externas

| Requisito | Versão mínima | Obrigatório? |
|---|---|---|
| Python | 3.8 | sim |
| PyYAML | qualquer | sim — `doc_rollup.py` sai exit 2 sem ela; `state_mirror.py` vira no-op silencioso sem ela |

Serviços externos: **nenhum — stdlib + PyYAML, só toca filesystem local + git do projeto-alvo.**

## Instalar via plugin

```bash
/plugin marketplace add rusharlabs/house-party-protocol
/plugin install continuity-kit@house-party-protocol
```
O Claude Code carrega sozinho o `hooks/hooks.json` do plugin, então o plugin arma três
entradas via `${CLAUDE_PLUGIN_ROOT}` (cada uma lançada por `hooks/pyrun.sh`, que resolve o
Python do projeto; WARN-only, `timeout: 30`): `handoff_inject.py` no `SessionStart`
(injeta o handoff válido mais novo, ≤4 KB, e grava `consumed`), e `handoff_guard.py` no
`Stop` e no `PreCompact` (garante que um handoff fresco existe, sem nunca travar de
verdade). O `hooks/session_boot.py` — um `SessionStart` genérico que soma git
HEAD/branch/tags e as seções vivas do seu state doc, e depois delega ao
`handoff_inject.py` — não é armado pelo plugin; cole você mesmo se quiser. Skills são
auto-descobertas.

No Codex CLI o mesmo repositório é um marketplace de plugins próprio, e o continuity-kit é um dos
plugins dele:

```bash
codex plugin marketplace add rusharlabs/house-party-protocol
codex plugin add continuity-kit@house-party-protocol
```
Lá o plugin registra as duas skills, `doc-rollup` e `pre-clear`, e nada mais: o
`.codex-plugin/plugin.json` dele carrega um objeto `hooks` vazio, então os hooks acima continuam
sendo do Claude Code, e o runtime (scripts e hooks) continua vindo pela cópia verificada abaixo
(`--host codex`).

## Instalar por cópia

Na distribuição emitida este módulo vive em `continuity/continuity-kit-1.6.2/` (o
diretório carrega a versão — declare-a uma vez, em `KIT`). O instalador é
`installers/kit-forge-1.5.8/kit_doctor.py` — o motor único de instalação de todo o
marketplace, ver `INSTALL-CONTRACT.md` na raiz da distribuição. Rode-o da raiz da
distribuição; ele planeja primeiro e só escreve numa segunda invocação explícita com
`--apply`:

```bash
KIT=continuity/continuity-kit-1.6.2
cp -r "$KIT" ../your-repo/continuity-kit      # the copy itself (kit_doctor does not copy on claude-code)
python installers/kit-forge-1.5.8/kit_doctor.py install --kit "$KIT" --host claude-code --target ../your-repo
python installers/kit-forge-1.5.8/kit_doctor.py install --kit "$KIT" --host claude-code --target ../your-repo --apply
# Codex CLI: --host codex — the installer copies the module into .agents/hpp/continuity-kit
#            and each skill into .agents/skills/hpp-continuity-kit-<skill>; no cp -r needed
```

## O que o instalador detecta

O estágio `detect` classifica o alvo (só leitura) com exatamente estes três rótulos:

```
greenfield    -> no prior config in the target; profile stage would copy rollup.example.yaml -> rollup.yaml; no previous handoff
in-progress   -> .claude/ exists, or settings(.local).json already has hooks/statusLine, or rollup.yaml is
                 already present, or the repo has more than 3 commits: reported, never overwritten (skip-exists)
re-run        -> this kit+target pair is already in the registry (~/.claude-kits/registry.json)
```

## O que é seguro rodar de novo

O estágio `profile` do `kit_doctor.py` **nunca sobrescreve** `rollup.yaml` se ele já
existir (skip-exists, reportado explicitamente — não silencioso). O conteúdo do handoff
em si (`.claude/handoff/HANDOFF-LEDGER.jsonl`) é append-only por design (cada evento vira
uma linha nova; nada é reescrito). Rodar `kit_doctor.py install --apply` de novo é seguro:
customização em `rollup.yaml` sobrevive.

Os templates que este kit entrega foram renomeados para o inglês — `00-READ-FIRST`,
`00-ISOLATION-AND-RECOVERY`, `wave-prd`, `wave-review` — e o diretório em que são gerados também
(`docs/plans/execucao/` virou `docs/plans/execution/`). **Você não precisa renomear nada.** O
`session_boot.py` lê o caminho novo primeiro e cai no antigo, imprimindo uma única linha de
depreciação no stderr e mantendo o mesmo exit code. Renomeie o diretório quando lhe convier; a
grafia antiga é aceita até a 3.0.

## Checkpoint de turno — evidência que não passa pelo índice

| Script | O que escreve | Quando roda | Exit |
|---|---|---|---|
| `hooks/turn_checkpoint.py` | um objeto commit chamado `refs/hpp/checkpoints/<session>/turn/<n>` | todo `Stop` / `PreCompact`, a partir do `handoff_guard.py` | 0 ok (turno sem mudança incluído) · 1 nenhum checkpoint tirado · 2 uso |

`git diff --numstat` deixa de ser reportável no instante em que duas sessões compartilham um
índice: o git consulta o stat cache do índice para decidir se relê um arquivo, então o mesmo
comando pode não acusar nada sobre um edit real e acusar deleções de arquivos que ninguém tocou.
O checkpoint contorna isso por inteiro — ele indexa num `GIT_INDEX_FILE` **próprio**, escreve uma
tree e um commit, e o nomeia num namespace de ref só dele. `git diff <turno n-1> <turno n>` passa
a ser a mudança daquele turno como fato endereçado por conteúdo. Seu índice, sua árvore de
trabalho, a stash, o HEAD e os branches nunca são tocados, um turno que não mudou nada não cria
ref, só os últimos 50 turnos por sessão ficam, e qualquer falha é silenciosa: o turno termina de
qualquer jeito. O handoff registra a ref em `git.checkpoint_ref` / `git.checkpoint_commit`, então
a evidência tem nome em vez de só um hash de conteúdo de arquivo. Inspecione com
`python continuity-kit/hooks/turn_checkpoint.py list --session <id>`.

## Wiring manual (gate humano — nunca automático)

> Editar `.claude/settings.local.json` é gate humano nesta doutrina — sessões
> automatizadas têm trava explícita contra auto-editar arquivo de settings/hooks. No
> caminho por cópia não existe `${CLAUDE_PLUGIN_ROOT}`: cole você mesmo o bloco abaixo,
> com a pasta para onde copiou o kit — WARN-only + `timeout: 30`. Todo comando passa pelo
> `hooks/pyrun.sh`, o mesmo shim que o plugin usa: ele roda `python3` ou `python`, como o
> sistema os nomeia — um Mac de fábrica só tem `python3` —, e o Python do `.venv` do projeto só
> quando você define `HPP_PYRUN_USE_VENV=1`.

```jsonc
// Paste block (HUMAN GATE — the classifier blocks self-editing of settings/hooks).
// ADDITIVE: merge into the "hooks" arrays that already exist in
// settings.json/settings.local.json — NEVER replace the whole file.
//
// Launcher: NEVER a bare "python" or "py" — a stock Mac has only python3. hooks/pyrun.sh
// resolves the interpreter (python3/python; the project .venv only with HPP_PYRUN_USE_VENV=1). Paths assume the kit was
// copied to continuity-kit/ at the project root.
{
  "hooks": {
    "SessionStart": [
      {
        "hooks": [
          { "type": "command", "command": "bash \"continuity-kit/hooks/pyrun.sh\" \"continuity-kit/hooks/handoff_inject.py\"", "timeout": 30 }
        ]
      }
    ],
    "Stop": [
      {
        "hooks": [
          { "type": "command", "command": "bash \"continuity-kit/hooks/pyrun.sh\" \"continuity-kit/hooks/handoff_guard.py\"", "timeout": 30 }
        ]
      }
    ],
    "PreCompact": [
      {
        "hooks": [
          { "type": "command", "command": "bash \"continuity-kit/hooks/pyrun.sh\" \"continuity-kit/hooks/handoff_guard.py\"", "timeout": 30 }
        ]
      }
    ]
  }
}
```

Checklist pós-wiring (rodar o round-trip real, não presumir — LC-1):
```bash
python continuity-kit/hooks/_handoff_io.py --self-test
python continuity-kit/hooks/_handoff_io.py write --demo --lane solo
echo '{"hook_event_name":"SessionStart","session_id":"proof"}' | python continuity-kit/hooks/handoff_inject.py
tail -1 .claude/handoff/HANDOFF-LEDGER.jsonl   # confirm "event": "consumed"
```

## Prova / aceite (saída real, executada)

```bash
python hooks/_handoff_io.py --self-test
```
```
self-test OK — valid write+ledger, rejects without verify_first_cmd, rejects without re_derive_cmd, rejects secret, rejects degraded-auto without porcelain, render with LC-4, staleness, consume, degraded-auto
```
<!-- executado: 2026-09-21 · exit=0 -->

Prova estendida (round-trip real via a interface de hook — stdin JSON → stdout JSON, C1-C4:
round-trip, staleness, degraded-auto <8s, anti-replay LC-4):
```bash
bash evals/handoff-roundtrip-C1-C4.sh
```

## Desfazer

```
- Plugin:  /plugin uninstall continuity-kit@house-party-protocol
- Copy:    remove the continuity-kit/ folder from the project + revert the block pasted into
           settings.local.json by hand (removal is a human gate too)
- Handoff ledger: .claude/handoff/HANDOFF-LEDGER.jsonl is append-only — remove the whole
           file to reset the history (it does not affect the current handoff,
           .claude/handoff/HANDOFF-CURRENT-<lane_id>.json, which /pre-clear writes — or
           handoff_guard.py, as degraded-auto, on a second Stop without a fresh one)
- Legacy:  .claude/RESUME-NEXT.md is not written by this kit; handoff_inject.py only points
           at it when no JSON handoff exists yet
```

---

*Para multi-sessão/lanes ver `LANE-KIT.md` dentro do módulo `lane-kit` — este kit é o alicerce single-lane.*
