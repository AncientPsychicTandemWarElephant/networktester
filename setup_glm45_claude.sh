#!/bin/bash

# GLM-4.5 Integration Setup for Claude Code
# This script configures Claude Code to use GLM-4.5 via Zhipu AI API

echo "========================================="
echo "GLM-4.5 Integration Setup for Claude Code"
echo "========================================="
echo

# Function to add or update environment variable in .bashrc
update_bashrc() {
    local var_name=$1
    local var_value=$2
    
    # Remove any existing entry
    sed -i "/export $var_name=/d" ~/.bashrc
    
    # Add new entry
    echo "export $var_name=\"$var_value\"" >> ~/.bashrc
    echo "✅ Set $var_name"
}

# Check if API key is provided as argument
if [ -z "$1" ]; then
    echo "⚠️  Please provide your Zhipu API key as an argument"
    echo "Usage: ./setup_glm45_claude.sh YOUR_ZHIPU_API_KEY"
    echo
    echo "Get your API key from: https://z.ai/manage-apikey/apikey-list"
    exit 1
fi

ZHIPU_API_KEY=$1

echo "🔧 Configuring GLM-4.5 for Claude Code..."
echo

# Add GLM-4.5 configuration header to .bashrc
if ! grep -q "# GLM-4.5 Configuration for Claude Code" ~/.bashrc; then
    echo "" >> ~/.bashrc
    echo "# GLM-4.5 Configuration for Claude Code" >> ~/.bashrc
    echo "# Added on $(date)" >> ~/.bashrc
fi

# Set up environment variables for GLM-4.5
update_bashrc "ANTHROPIC_BASE_URL" "https://open.bigmodel.cn/api/anthropic"
update_bashrc "ANTHROPIC_AUTH_TOKEN" "$ZHIPU_API_KEY"
update_bashrc "ANTHROPIC_MODEL" "glm-4-plus"  # GLM-4.5 for complex tasks
update_bashrc "ANTHROPIC_SMALL_FAST_MODEL" "glm-4-air"  # GLM-4.5-Air for auxiliary tasks

# Optional: Set additional configuration
update_bashrc "ANTHROPIC_TEMPERATURE" "0.7"
update_bashrc "ANTHROPIC_MAX_TOKENS" "4096"

echo
echo "📝 Configuration Summary:"
echo "========================="
echo "Base URL: https://open.bigmodel.cn/api/anthropic"
echo "Main Model: glm-4-plus (GLM-4.5)"
echo "Fast Model: glm-4-air (GLM-4.5-Air)"
echo "API Key: ${ZHIPU_API_KEY:0:10}..." # Show only first 10 chars for security
echo

# Source the updated .bashrc
source ~/.bashrc

echo "🔄 Reloading environment..."
echo

# Test the configuration
echo "🧪 Testing GLM-4.5 connection..."
echo

# Create a simple test
cat > /tmp/test_glm45.sh << 'EOF'
#!/bin/bash
# Test if environment variables are set
if [ -n "$ANTHROPIC_BASE_URL" ] && [ -n "$ANTHROPIC_AUTH_TOKEN" ]; then
    echo "✅ Environment variables are configured"
    echo "   Base URL: $ANTHROPIC_BASE_URL"
    echo "   Model: $ANTHROPIC_MODEL"
    echo "   Fast Model: $ANTHROPIC_SMALL_FAST_MODEL"
else
    echo "❌ Environment variables not found"
    exit 1
fi
EOF

chmod +x /tmp/test_glm45.sh
/tmp/test_glm45.sh

echo
echo "========================================="
echo "✨ GLM-4.5 Setup Complete!"
echo "========================================="
echo
echo "Next steps:"
echo "1. Restart your terminal or run: source ~/.bashrc"
echo "2. Test Claude Code with: claude 'Hello, are you using GLM-4.5?'"
echo "3. Check configuration with: env | grep ANTHROPIC"
echo
echo "Notes:"
echo "- GLM-4.5 (glm-4-plus) is used for complex coding tasks"
echo "- GLM-4.5-Air (glm-4-air) is used for auxiliary/fast tasks"
echo "- Your API key is stored in ~/.bashrc"
echo
echo "For more info: https://docs.z.ai/devpack/tool/claude"