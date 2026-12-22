"""Exibir somente chamadas de ferramentas e resposta final do Claude Code."""

import json
import sys

for line in sys.stdin:
    event = json.loads(line)
    if event.get("type") == "assistant":
        # Preservar os parâmetros enviados ao servidor e omitir outros eventos da sessão.
        for part in event["message"]["content"]:
            if part.get("type") == "tool_use":
                print(part["name"], json.dumps(part["input"], ensure_ascii=False), flush=True)
    elif event.get("type") == "result":
        print(event["result"], flush=True)
