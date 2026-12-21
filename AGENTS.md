# Development and review

Use OpenCode with the AIMLAPI model `aimlapi-cli/deepseek/deepseek-v4-pro-0813` for implementation, tests, documentation and high-token work. Use Codex as reviewer.

Write self-contained numbered prompts in `docs/coding_task/` and supply reviewed synthetic examples. The delegated model gets no access to market records or credentials, no direct execution of unreviewed text, no global config changes, no external publication and no paid calls beyond the user's scope.

The reviewer freezes the spec, checks logic and synthetic fixtures, runs local offline jobs and verifies replay and verdict. Keep `runs/` ignored and preserve original records. No tuning or further scores without a separate user-approved experiment. Do not invent any other data, changes or rules.
