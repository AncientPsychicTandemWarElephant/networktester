#!/bin/bash

FILE="$1"
PROMPT="$2"
TS=$(date +%Y%m%d_%H%M%S)
OUT_DIR=~/multi-agent-coding/outputs/gemini
OUT_FILE="$OUT_DIR/$(basename "$FILE")-gemini-$TS.out.txt"

if [[ ! -f "$FILE" ]]; then
  echo "❌ File not found: $FILE"
  exit 1
fi

if [[ -z "$PROMPT" ]]; then
  echo "❌ Please provide a prompt as the second argument."
  exit 1
fi

# Combine the prompt and file contents
FULL_PROMPT="$PROMPT\n\n\`\`\`\n$(cat "$FILE")\n\`\`\`"

# Run query
echo "🤖 Sending to Gemini..."
gemini ask "$FULL_PROMPT" | tee "$OUT_FILE"
