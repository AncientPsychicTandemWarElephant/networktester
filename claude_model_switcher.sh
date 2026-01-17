#!/bin/bash

# Claude Model Switcher
# Switch between original Claude and GLM-4.5

show_menu() {
    echo "========================================="
    echo "     Claude Model Switcher"
    echo "========================================="
    echo "1) Use Original Claude (Anthropic)"
    echo "2) Use GLM-4.5 (Zhipu AI)"
    echo "3) Show current configuration"
    echo "4) Exit"
    echo "========================================="
}

use_original_claude() {
    echo "🔄 Switching to Original Claude..."
    
    # Unset GLM-4.5 variables
    unset ANTHROPIC_BASE_URL
    unset ANTHROPIC_AUTH_TOKEN
    unset ANTHROPIC_MODEL
    unset ANTHROPIC_SMALL_FAST_MODEL
    
    # Set original Claude (if you have an Anthropic API key)
    # export ANTHROPIC_API_KEY="your-anthropic-key-here"
    
    echo "✅ Switched to Original Claude"
    echo "   Using default Anthropic models"
    echo ""
    echo "Note: Claude Code will now use the original Claude models"
    echo "      (Requires valid Anthropic API access)"
}

use_glm45() {
    echo "🔄 Switching to GLM-4.5..."
    
    # Set GLM-4.5 configuration
    export ANTHROPIC_BASE_URL="https://open.bigmodel.cn/api/anthropic"
    export ANTHROPIC_AUTH_TOKEN="cfdfb6c976e740c6895228e3b7dce24d.nA67k6GF2BsbuRQB"
    export ANTHROPIC_MODEL="glm-4-plus"
    export ANTHROPIC_SMALL_FAST_MODEL="glm-4-air"
    export ANTHROPIC_TEMPERATURE="0.7"
    export ANTHROPIC_MAX_TOKENS="4096"
    
    echo "✅ Switched to GLM-4.5"
    echo "   Model: glm-4-plus (main)"
    echo "   Fast: glm-4-air (auxiliary)"
}

show_current() {
    echo "📊 Current Configuration:"
    echo "========================="
    
    if [ -n "$ANTHROPIC_BASE_URL" ] && [[ "$ANTHROPIC_BASE_URL" == *"bigmodel"* ]]; then
        echo "Active Model: GLM-4.5 (Zhipu AI)"
        echo "Base URL: $ANTHROPIC_BASE_URL"
        echo "Main Model: $ANTHROPIC_MODEL"
        echo "Fast Model: $ANTHROPIC_SMALL_FAST_MODEL"
    else
        echo "Active Model: Original Claude (Anthropic)"
        if [ -n "$ANTHROPIC_API_KEY" ]; then
            echo "API Key: ${ANTHROPIC_API_KEY:0:10}..."
        else
            echo "No API key configured"
        fi
    fi
}

# Main menu loop
while true; do
    show_menu
    read -p "Select option: " choice
    
    case $choice in
        1)
            use_original_claude
            break
            ;;
        2)
            use_glm45
            break
            ;;
        3)
            show_current
            echo ""
            read -p "Press Enter to continue..."
            ;;
        4)
            echo "Exiting..."
            exit 0
            ;;
        *)
            echo "Invalid option. Please try again."
            ;;
    esac
done

echo ""
echo "To make this change permanent, add the configuration to ~/.bashrc"
echo "To apply in current session, run this script with: source claude_model_switcher.sh"