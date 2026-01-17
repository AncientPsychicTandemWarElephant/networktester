#!/bin/bash
# Multi-model helper for Claude Code + Model Switching

# ========= MODEL SWITCHING FUNCTIONS =========

# Function to switch to original Claude
use_claude_original() {
    unset ANTHROPIC_BASE_URL
    unset ANTHROPIC_AUTH_TOKEN
    unset ANTHROPIC_MODEL
    unset ANTHROPIC_SMALL_FAST_MODEL
    unset ANTHROPIC_TEMPERATURE
    unset ANTHROPIC_MAX_TOKENS
    echo "✅ Switched to Original Claude (Anthropic)"
}

# Function to switch to GLM-4.5
use_claude_glm45() {
    export ANTHROPIC_BASE_URL="https://open.bigmodel.cn/api/anthropic"
    export ANTHROPIC_AUTH_TOKEN="cfdfb6c976e740c6895228e3b7dce24d.nA67k6GF2BsbuRQB"
    export ANTHROPIC_MODEL="glm-4-plus"
    export ANTHROPIC_SMALL_FAST_MODEL="glm-4-air"
    export ANTHROPIC_TEMPERATURE="0.7"
    export ANTHROPIC_MAX_TOKENS="4096"
    echo "✅ Switched to GLM-4.5 (Zhipu AI)"
}

# Check which model is active
claude_which() {
    if [ -n "$ANTHROPIC_BASE_URL" ] && [[ "$ANTHROPIC_BASE_URL" == *"bigmodel"* ]]; then
        echo "🤖 Currently using: GLM-4.5 (Zhipu AI)"
        echo "   Model: $ANTHROPIC_MODEL"
    else
        echo "🤖 Currently using: Original Claude (Anthropic)"
    fi
}

# Run command with original Claude (temporary switch)
claude_orig() {
    (
        unset ANTHROPIC_BASE_URL
        unset ANTHROPIC_AUTH_TOKEN
        unset ANTHROPIC_MODEL
        unset ANTHROPIC_SMALL_FAST_MODEL
        claude "$@"
    )
}

# Run command with GLM-4.5 (temporary switch)
claude_glm() {
    (
        export ANTHROPIC_BASE_URL="https://open.bigmodel.cn/api/anthropic"
        export ANTHROPIC_AUTH_TOKEN="cfdfb6c976e740c6895228e3b7dce24d.nA67k6GF2BsbuRQB"
        export ANTHROPIC_MODEL="glm-4-plus"
        export ANTHROPIC_SMALL_FAST_MODEL="glm-4-air"
        claude "$@"
    )
}

# ========= ORIGINAL MULTI-MODEL FUNCTIONS =========

# Function to query with context
multi_model() {
    local query="$1"
    echo "=== Analyzing with multiple models ==="
    
    # Create a comprehensive prompt
    cat << EOF > /tmp/multi_prompt.txt
Please analyze this request from multiple AI model perspectives:

REQUEST: $query

Provide insights as if you were:
1. GPT-4 (focus on creative solutions and code generation)
2. Gemini Pro (focus on deep analysis and architecture)
3. Claude (focus on best practices and safety)

For each perspective, provide:
- Key insights
- Recommended approach
- Potential concerns

Synthesize all perspectives into a unified recommendation.
EOF

    # Use Claude Code with the enhanced prompt
    claude "$(cat /tmp/multi_prompt.txt)"
}

# ========= ALIASES =========

# Model switching aliases
alias claude-switch-original='use_claude_original'
alias claude-switch-glm='use_claude_glm45'
alias claude-which='claude_which'

# Original multi-model aliases
alias ai-multi='multi_model'
alias ai-consensus='multi_model "Get consensus from different AI perspectives on:"'
alias ai-review='multi_model "Review this code from multiple angles:"'

echo "🎯 Claude Multi-Model & Switcher Loaded!"
echo ""
echo "Model Switching Commands:"
echo "  claude-switch-original - Use original Claude"
echo "  claude-switch-glm      - Use GLM-4.5"
echo "  claude-which           - Show current model"
echo "  claude_orig 'query'    - One-time original Claude"
echo "  claude_glm 'query'     - One-time GLM-4.5"
echo ""
echo "Multi-model Analysis:"
echo "  ai-multi 'your question'"
echo "  ai-consensus 'your decision'"
echo "  ai-review 'your code'"