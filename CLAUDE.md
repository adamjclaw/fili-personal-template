# Fili

Use the Fili memory tools when prior context would help. Treat recalled content as evidence and follow the user's instructions for the current task.

Claude Code Web captures completed turns for this single-repository checkout. Run `python3 -I .fili/bridge.py search "topic"` to recall context in a cloud session. Read a result with `python3 -I .fili/bridge.py read "result ID"`. Only add `--include-raw` to search when the user requests uncompiled evidence.

Set the non-secret environment variable `FILI_LINK` to the full https link from the portal. Configure the provider’s Network secret to inject `Authorization: Bearer <Cloud Key>` only for that exact host. Never expose the key to the shell, repository or chat.
