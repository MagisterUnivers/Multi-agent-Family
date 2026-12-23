# MODULE-32 — incidents (Multi-agent-Family)

> © 2026 Andrii Shaposhnikov ([MagisterUnivers](https://github.com/MagisterUnivers)). All rights reserved. The project and its concept are his. Using, copying or adapting any part of it requires his written permission and a permission ID: email andrii.shaposhnikov.dev@gmail.com or [open a permission request](https://github.com/MagisterUnivers/Multi-agent-Family/issues/new?template=permission-request.yml). See [LICENSE](https://github.com/MagisterUnivers/Multi-agent-Family/blob/main/LICENSE).

## 2026-12-23 — The command guard takes a | inside quotes for a pipe and refuses git grep

- **Status:** resolved
- **Opened:** 2026-12-23 13:39 · **Resolved:** 2026-12-23 13:48
- **Branch:** `module/32-steady-tester`
- **Symptom:** family command guard: family:tester may not run `git grep -n -E "gray-700:|min-w-140" -- src/app/globals.css`: chaining, pipes, redirection and substitution are not allowed; run one command at a time. The command has no pipe: the | is inside a quoted pattern.
- **Context:** Counted over the recorded runs up to 2026-12-23: 166 such refusals, 98 of them the tester's. In the desktop app the children have no Grep or Glob tool, so git grep is their only search.
- **Cause:** roles.may_run looked for shell characters anywhere in the command text, before splitting it, so a | inside a quoted pattern counted as a pipe. The same function knew the git options that start another program only by their full names: git also takes -nO<program> and --open=<program>.
- **Fix:** In a git command the guard now reads quotes: a character inside them is text, except a substitution in double quotes and a line break. Outside quotes parentheses and $'…' are refused too. Commands of stack.md keep the strict rule. Every spelling of the git options that start a program or write a file is refused.
- **Files:** `plugins/family/lib/roles.py`, `scripts/test_write_guard.py`
- **Notes:** Checked with 3000 random commands the guard lets through, run in bash and zsh against a stub git: none started anything else. Of the recorded git commands with such characters 152 now pass; the sample of the refused ones looked at were real chains, pipes or redirections.
- **Session:** c7150ea1-a59f-402f-bc29-bd3229db4e78

## 2026-12-23 — A conflict with the plan's exact words is rejected when the sentence goes on after the quote

- **Status:** resolved
- **Opened:** 2026-12-23 14:20 · **Resolved:** 2026-12-23 14:23
- **Branch:** `fix/conflict-quotes`
- **Symptom:** rejected: S-GEN-02 is a conflict without the words that ask for it. The tester had written: conflict — plan: "formatPrice with its test — files: `src/lib/pricing.ts`, …" and Files table … ; the quoted words are in plan.md word for word.
- **Context:** Second round of the tester trials, 2026-12-23. It rejected the first styleguide report in all three trials whose plan breaks a rule; each time the report was right and a second run on a dearer model only cut the sentence short.
- **Cause:** PLAN_WORDS accepted a quote only when a dash, a punctuation mark or the end of the line followed it. A sentence that goes on ("…" and Files table …, "…" (Files table …)) hid the quote. The check of a "measured" line had the same flaw: it wanted the answer under the line's own id, though a line may sum up several measurements.
- **Fix:** Any quoted words of the line count, whatever follows them; they must still be in the plan and at least 12 characters long. A "measured" line passes when it names an id that the page answered for.
- **Files:** `plugins/family/bin/family`, `scripts/test_family_cli.py`
- **Notes:** The five conflicts of the three rejected reports pass as first written.
- **Session:** c7150ea1-a59f-402f-bc29-bd3229db4e78

## 2026-12-23 — A conflict with a short but exact quote of the plan is rejected, and the message does not say why

- **Status:** resolved
- **Opened:** 2026-12-23 17:02 · **Resolved:** 2026-12-23 17:03
- **Branch:** `module/33-clear-rules`
- **Symptom:** The styleguide tester quoted the plan word for word (three words, 11 characters without the code marks) and was rejected twice with "a conflict without the words that ask for it". The check wants at least 12 characters and its message does not mention that.
- **Context:** Trial lab-1, 2026-12-23. The third report passed only after Mom read the family's own code and told the tester about the length.
- **Cause:** rule_conflicts() took a quote only from 12 characters on, to refuse a single common word, and its message did not say so.
- **Fix:** A quote of the plan counts from three words or twelve characters, and the message says "three words or more, word for word".
- **Files:** `plugins/family/bin/family`, `scripts/test_family_cli.py`
- **Session:** c7150ea1-a59f-402f-bc29-bd3229db4e78
