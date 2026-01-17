#!/bin/bash

# Claude Model Aliases
# Add this to your ~/.bashrc to use both models easily

# Alias for original Claude (unsets GLM-4.5 variables)
alias claude-original='unset ANTHROPIC_BASE_URL ANTHROPIC_AUTH_TOKEN ANTHROPIC_MODEL ANTHROPIC_SMALL_FAST_MODEL && claude'

# Alias for GLM-4.5 Claude
alias claude-glm='export ANTHROPIC_BASE_URL="https://open.bigmodel.cn/api/anthropic" && export ANTHROPIC_AUTH_TOKEN="cfdfb6c976e740c6895228e3b7dce24d.nA67k6GF2BsbuRQB" && export ANTHROPIC_MODEL="glm-4-plus" && export ANTHROPIC_SMALL_FAST_MODEL="glm-4-air" && claude'

# Function to use original Claude for a single command
claude_orig() {
    (
        unset ANTHROPIC_BASE_URL
        unset ANTHROPIC_AUTH_TOKEN
        unset ANTHROPIC_MODEL
        unset ANTHROPIC_SMALL_FAST_MODEL
        claude "$@"
    )
}

# Function to use GLM-4.5 for a single command
claude_glm45() {
    (
        export ANTHROPIC_BASE_URL="https://open.bigmodel.cn/api/anthropic"
        export ANTHROPIC_AUTH_TOKEN="cfdfb6c976e740c6895228e3b7dce24d.nA67k6GF2BsbuRQB"
        export ANTHROPIC_MODEL="glm-4-plus"
        export ANTHROPIC_SMALL_FAST_MODEL="glm-4-air"
        claude "$@"
    )
}

echo "✅ Claude Model Aliases Loaded!"
echo ""
echo "Available commands:"
echo "  claude-original  - Use original Claude (Anthropic)"
echo "  claude-glm      - Use GLM-4.5 (Zhipu AI)"
echo "  claude_orig     - Run single command with original Claude"
echo "  claude_glm45    - Run single command with GLM-4.5"
echo ""
echo "Examples:"
echo "  claude-original 'Explain this code'     # Uses original Claude"
echo "  claude-glm 'Write a Python function'    # Uses GLM-4.5"
echo "  claude_orig 'Debug this error'          # One-time original Claude"
echo "  claude_glm45 'Create a REST API'        # One-time GLM-4.5"