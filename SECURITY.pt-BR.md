[English](SECURITY.md) · [Português](SECURITY.pt-BR.md)

# Segurança

## Versões suportadas

Correções de segurança vão só para a linha minor atual; cada correção sai como uma nova versão
patch com a nota no `CHANGELOG.md`. Confira a sua com `hpp --version`.

| versão | suportada |
|---|---|
| 2.15.x | sim — linha atual |
| 2.0 – 2.14 | não — atualize para 2.15.x |
| 1.x | não |

Os módulos têm versão própria (`plugin.json`, `marketplace.json`); a correção de um módulo sai
como nova versão do módulo, pela mesma release.

## Reportar uma vulnerabilidade

**Não abra issue pública** para falha de segurança. Dois canais, igualmente válidos — use o que
funcionar para você:

1. **GitHub → aba Security → "Report a vulnerability"** (relato privado). Se o botão não
   estiver lá — relato privado é uma configuração do repositório — use o canal de e-mail; ele
   não é um fallback de menor valor.
2. **Canal de contato no site:** `https://rusharlabs.com`. Nenhum endereço cru é publicado aqui de
   propósito: caixa de e-mail em repositório público é colhida, e caixa colhida é canal que deixa
   de ser lido.

Inclua: o módulo e a versão (`.claude-plugin/plugin.json`), como reproduzir, e o impacto que você
mediu. Resposta inicial em até 5 dias úteis por qualquer dos dois canais; correção publicada como
nova versão do módulo, com a nota no `CHANGELOG.md`. Quem responde a um relato, e o plano de
continuidade para quando o mantenedor não estiver disponível, estão no
[GOVERNANCE.pt-BR.md](GOVERNANCE.pt-BR.md).

## O que este projeto considera falha de segurança

- Um hook ou script de módulo que **execute** algo que não está no seu próprio código (download,
  `curl | bash`, `eval` sobre entrada externa).
- Um módulo que **leia ou envie** credencial, `.env`, token ou dado do projeto para fora da máquina.
- No `examples/typed-decisions/decide.py`, que por desenho lê uma chave do ambiente de quem o roda e
  envia o texto que essa pessoa entrega ao endpoint que ela declarou: enviar qualquer outra coisa,
  enviar a chave a outro host (redirecionamento incluído), ou rodar sem uma pessoa invocá-lo.
- No `hpp evidence run`, no `hpp retrieval eval` e no `hpp decide eval` (novos na
  2.6.0), que por desenho rodam o comando que
  a pessoa declara — o `evidence run` como argv sem shell, depois de recusar uma linha de comando
  que se pareça com segredo: rodar qualquer outro comando, rodá-lo por um shell, ou deixar uma
  linha de comando com cara de segredo chegar ao `evidence run`.
- Um gate que **passe** quando deveria bloquear (o `ip_pii_linter` deixando segredo entrar num
  módulo; o `done_gate` devolvendo verde sem exit 0) — isso é vulnerabilidade, não bug.

## O que já está no desenho

- Cada módulo traz `CHECKSUMS.txt` (sha256 por arquivo) e um `.zip` com os mesmos bytes;
  `kit_doctor.py verify <módulo>` prova a integridade antes de instalar.
- Todo `.py` de módulo tem `--self-test`; o `kit_doctor.py install` roda todos antes de tocar o
  seu projeto.
- Hooks são **WARN-only por padrão** — um hook nunca derruba a ferramenta.
- Nenhum módulo contém credencial. O ruleset real do linter de IP/PII nunca é publicado; só o
  `ip-ruleset.example.yaml` viaja.

O modelo de ameaças, as fronteiras de confiança e o código que contém cada fraqueza comum estão no
[docs/ASSURANCE-CASE.pt-BR.md](docs/ASSURANCE-CASE.pt-BR.md).

## Superfícies oficiais

O projeto é publicado nestes lugares e em nenhum outro. Uma cópia encontrada em outro lugar —
outra conta do GitHub, um índice de pacotes que a lista abaixo não nomeia, um site de download,
um fork que mantém o nome — não é este projeto e não recebe suporte de segurança.

- Fonte, issues, releases: `https://github.com/rusharlabs/house-party-protocol`
- Canal de plugin do Claude Code: `/plugin marketplace add rusharlabs/house-party-protocol`
- Canal de plugin do Codex CLI, a partir da 2.10.0:
  `codex plugin marketplace add rusharlabs/house-party-protocol`, que lê o
  `.agents/plugins/marketplace.json` desse repositório e, para cada módulo que ele lista, o
  `.codex-plugin/plugin.json` do módulo
- pip: `pip install git+https://github.com/rusharlabs/house-party-protocol@<tag>`, ou a partir da 2.6.5
  `pip install house-party-protocol` pelo PyPI (projeto `house-party-protocol`, publicado só pelo
  workflow de release deste repositório)
- Web: `https://rusharlabs.com` (o canal de contato para o que não cabe numa issue pública)

Todo diretório de módulo traz `CHECKSUMS.txt`, e toda GitHub Release desde a v2.5.0 traz `SHA256SUMS`; um
arquivo cujo hash não está neles não veio daqui.

A partir da 2.6.4, o wheel e o sdist de toda release trazem também proveniência de build: uma
declaração assinada de que o workflow de release, no commit da tag, produziu esses bytes.

```bash
gh attestation verify <file> --repo rusharlabs/house-party-protocol
```

A mesma declaração vem anexada à release como `house_party_protocol-<version>.intoto.jsonl`,
para conferência offline:

```bash
gh attestation verify <file> --bundle house_party_protocol-<version>.intoto.jsonl --repo rusharlabs/house-party-protocol
```
