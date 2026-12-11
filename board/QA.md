---
max_rounds: 3
---
# QA notebook for this board

kb-qa reads this file at the start of every audit. Workers and kb-qa both edit it with
`kanban_doc(action="edit", name="qa", ticket=..., reason=..., edits=[...])`.

# House rules
Standards every ticket on this board must meet. Removing or weakening one in the ticket under
review is a P1 finding ("changed the bar to pass").

- Windows is a first-class platform. Anything that writes to stdout/stdin or a pipe sets UTF-8
  explicitly (or emits ASCII-only JSON); never rely on the console codepage.
- Board files that hold user or agent text are written with `kb_fs.atomic_write_text`, never
  `Path.write_text` on the target.
- Any path taken from a ticket, an agent or a user is resolved and checked to stay inside its
  root before it is read or written.
- Tests never pop real OS dialogs or touch the user's live board, passkey or settings; they use
  temp boards and the documented test switches (e.g. KANBAN_TEST_AUTO_CONFIRM).
- A gate that rejects input runs before any side effect: no nonce burned, file written or
  status changed when the call is refused.
- Code that parses an external CLI, HTTP or IPC output is tested against a captured real output
  (golden fixture), not a guessed shape.

# Builder notes
Intent, style and deliberate trade-offs, so reviewers stop flagging them. Say which project or area.

- kanban-system: `kb_fs` retries `os.replace` for about 1.5 s on Windows locks on purpose.
- kanban-system: a QA rejection at the round cap parks the ticket as blocked with
  `arbiter_required`; that is the design until the arbiter (v5.6 T009) picks it up.

# Reviewer notes
Problems kb-qa keeps seeing, so the next builder avoids them.

- Heuristics that "repair" or classify text need adversarial false-positive tests, including
  back-to-back cases (mojibake repair failed twice on this).
- Round counting and metrics must only count real QA verdicts, never a worker's move out of verify.
