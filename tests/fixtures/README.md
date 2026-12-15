# Test fixtures

- `claude_p_result_budget_error.json`: stdout of a real `claude -p --output-format json --max-budget-usd 0.05` run
  that hit the budget cap, stored as the single line claude prints. `session_id`/`uuid` replaced with zeros and
  `credential_expires_at` removed; nothing else changed. Used unmodified by `tests/test_v560_qa_eval.py`.
