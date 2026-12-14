---
tags: [conventions, vault]
---
# Vault conventions

## What a vault is

A vault is a folder opened as a vault in Obsidian. The marker is a `.obsidian/` directory
inside it. This project has four kinds:

| Vault | Scope |
|---|---|
| `doc/` | The project as a whole |
| `wordle/doc/` | The game engine |
| `ml/doc/` | The common experiment architecture |
| `ml/implementations/<name>/doc/` | One ML implementation |

The vaults are separate roots: none contains another. Obsidian does not support nested
vaults, and opening one vault does not index another. A wiki link works inside one vault;
across vaults, name the file by its repository path in backticks.

## Note style

- Every vault has `00 Index.md`. It states the vault's purpose and links every note.
- Notes are numbered (`01 ...`, `02 ...`) so the index and the file browser agree.
- One concept per note. A note explains the **why**, the invariant, and the consequence;
  it does not paste whole functions that the source file already shows.
- Frontmatter is optional. Use `tags:` when a note belongs to a cross-cutting theme.
- Math is LaTeX: `$...$` inline, `$$...$$` for a display equation.
- Cite the textbook as `[DMML 2e §13.1, Eq. 13.1, p. 334]`. Cite code by path and
  function name.

## The implementation vault

Every implementation has one, and it contains at least:

| Note | Content |
|---|---|
| `00 Index.md` | The question the method answers, status, links to the other notes |
| `01 Math.md` | The book's definitions, objective, and update equations, with citations and every symbol defined |
| `02 Code.md` | File map, data flow, the function that implements each formula, and the invariants the tests pin |
| `03 Findings.md` | Validation runs and tables, failures and their causes, the final held-out run |

Optional:

- `04 Experiment log.md` -- one dated entry per run: command, seed, secrets, result, and
  what changed next.
- `05 Open questions.md` -- decisions still to make. Delete a question when it is answered;
  record the answer where it belongs.

`03 Findings.md` is the only place a held-out result is recorded. It is recorded once. If
the method changes after that, the held-out number is invalidated and must be re-run, and
the old row is marked as superseded rather than edited away.

## Building a vault

1. Create the folder: `mkdir -p ml/implementations/<name>/doc`.
2. Copy `.obsidian/app.json` from `ml/doc/.obsidian/app.json`.
3. Write `00 Index.md` with the question and the planned note list.
4. Write `01 Math.md` from the textbook. Do this before code; if the math is not clear
   enough to write, it is not clear enough to implement.
5. Implement and test, then write `02 Code.md`.
6. Run on validation and write `03 Findings.md`.
7. Run held-out once, add that table to `03 Findings.md`, update `README.md`, and link the
   vault from `ml/doc/05 Textbook map.md` and `doc/07 Roadmap.md`.

A vault is complete when a session that reads only the vault can answer: what question does
this method answer, what book section is its math from, where is the code, and what is the
latest validation result?

## Obsidian settings

Commit `.obsidian/app.json`; it fixes link format and update behaviour so every vault
behaves the same. Do not commit:

- `.obsidian/workspace.json` and `workspace-mobile.json` -- per-user layout;
- `.obsidian/cache` -- generated;
- `.trash/` -- deleted notes.

Keep large files (the textbook PDF, generated datasets, model dumps) out of the
vaults. Link to their location instead. No secrets, keys, or tokens in any note.

## What not to do

- Do not duplicate `AGENTS.md` in a note. Link to it.
- Do not restate the evaluation protocol in every implementation vault. Link to
  `doc/02 Evaluation protocol.md` and record only the choices specific to the method.
- Do not write code explanations that the source docstrings already carry. Explain the
  design and the non-obvious consequence.
