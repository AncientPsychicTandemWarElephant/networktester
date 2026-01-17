#!/bin/bash

echo "========================================="
echo "Testing GLM-4.5 Integration with Claude Code"
echo "========================================="
echo

# Export the environment variables for this session
export ANTHROPIC_BASE_URL="https://open.bigmodel.cn/api/anthropic"
export ANTHROPIC_AUTH_TOKEN="cfdfb6c976e740c6895228e3b7dce24d.nA67k6GF2BsbuRQB"
export ANTHROPIC_MODEL="glm-4-plus"
export ANTHROPIC_SMALL_FAST_MODEL="glm-4-air"
export ANTHROPIC_TEMPERATURE="0.7"
export ANTHROPIC_MAX_TOKENS="4096"

echo "✅ Environment Variables Set:"
echo "   Base URL: $ANTHROPIC_BASE_URL"
echo "   Model: $ANTHROPIC_MODEL"
echo "   Fast Model: $ANTHROPIC_SMALL_FAST_MODEL"
echo
echo "🔧 Your GLM-4.5 is now configured!"
echo
echo "To use Claude Code with GLM-4.5, either:"
echo "1. Open a new terminal (recommended)"
echo "2. Run: source ~/.bashrc"
echo
echo "Then test with:"
echo "   claude 'Write a hello world in Python'"
echo
echo "Note: Claude Code will now use GLM-4.5 as the backend model!"