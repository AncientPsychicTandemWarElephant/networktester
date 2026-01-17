# GLM-4.5 Integration with Claude Code

## Overview
This guide helps you configure Claude Code to use GLM-4.5 (智谱清言) as the underlying language model via the Zhipu AI API.

## What is GLM-4.5?
GLM-4.5 is a powerful Chinese-English bilingual language model from Zhipu AI that can be used as an alternative backend for Claude Code, providing:
- Strong coding capabilities
- Bilingual support (Chinese/English)
- Cost-effective API access
- Two model variants:
  - **GLM-4.5 (glm-4-plus)**: For complex coding tasks
  - **GLM-4.5-Air (glm-4-air)**: For fast auxiliary tasks

## Prerequisites
1. Node.js 18 or newer
2. Claude Code installed: `npm install -g @anthropic-ai/claude-code`
3. Zhipu API key from: https://z.ai/manage-apikey/apikey-list

## Setup Methods

### Method 1: Bash Script (Recommended)
```bash
# Run the setup script with your API key
./setup_glm45_claude.sh YOUR_ZHIPU_API_KEY

# Restart terminal or reload environment
source ~/.bashrc

# Test the setup
claude "Hello, are you using GLM-4.5?"
```

### Method 2: Python Script
```bash
# Run Python setup with API key as argument
python3 setup_glm45_claude.py YOUR_ZHIPU_API_KEY

# Or run interactively (will prompt for key)
python3 setup_glm45_claude.py

# Restart terminal
source ~/.bashrc
```

### Method 3: Manual Setup
Add these to your `~/.bashrc` or `~/.zshrc`:

```bash
# GLM-4.5 Configuration for Claude Code
export ANTHROPIC_BASE_URL="https://open.bigmodel.cn/api/anthropic"
export ANTHROPIC_AUTH_TOKEN="YOUR_ZHIPU_API_KEY"
export ANTHROPIC_MODEL="glm-4-plus"
export ANTHROPIC_SMALL_FAST_MODEL="glm-4-air"
export ANTHROPIC_TEMPERATURE="0.7"
export ANTHROPIC_MAX_TOKENS="4096"
```

Then reload:
```bash
source ~/.bashrc
```

## Configuration Details

### Environment Variables
| Variable | Value | Description |
|----------|-------|-------------|
| `ANTHROPIC_BASE_URL` | `https://open.bigmodel.cn/api/anthropic` | Zhipu AI API endpoint |
| `ANTHROPIC_AUTH_TOKEN` | Your API key | Authentication token from Zhipu |
| `ANTHROPIC_MODEL` | `glm-4-plus` | Main model (GLM-4.5) |
| `ANTHROPIC_SMALL_FAST_MODEL` | `glm-4-air` | Fast model (GLM-4.5-Air) |
| `ANTHROPIC_TEMPERATURE` | `0.7` | Response creativity (0-1) |
| `ANTHROPIC_MAX_TOKENS` | `4096` | Maximum response length |

### Model Selection
- **glm-4-plus (GLM-4.5)**: Used for complex tasks like:
  - Writing complete applications
  - Refactoring large codebases
  - Complex debugging
  - Architecture design

- **glm-4-air (GLM-4.5-Air)**: Used for auxiliary tasks like:
  - Quick code explanations
  - Simple edits
  - File operations
  - Git commands

## Verification

### Check Configuration
```bash
# Verify environment variables are set
env | grep ANTHROPIC

# Should show:
# ANTHROPIC_BASE_URL=https://open.bigmodel.cn/api/anthropic
# ANTHROPIC_AUTH_TOKEN=your_key_here
# ANTHROPIC_MODEL=glm-4-plus
# ANTHROPIC_SMALL_FAST_MODEL=glm-4-air
```

### Test Claude Code
```bash
# Simple test
claude "What model are you using?"

# Code generation test
claude "Write a Python function to calculate fibonacci"

# File operation test
claude "List all Python files in current directory"
```

## Usage Examples

### Basic Commands
```bash
# Ask questions
claude "Explain this Python code: [paste code]"

# Generate code
claude "Create a REST API with Flask"

# Debug issues
claude "Why is this function returning None?"

# Git operations
claude "Create a commit message for these changes"
```

### Advanced Usage
```bash
# Multi-file refactoring
claude "Refactor all Python files to use type hints"

# Architecture design
claude "Design a microservices architecture for an e-commerce platform"

# Test generation
claude "Generate unit tests for all functions in app.py"
```

## Troubleshooting

### Issue: Environment variables not loading
**Solution**: Ensure you've restarted your terminal or run `source ~/.bashrc`

### Issue: Authentication errors
**Solution**: Verify your API key is correct and has sufficient credits

### Issue: Model not found errors
**Solution**: Ensure you're using correct model names: `glm-4-plus` and `glm-4-air`

### Issue: Rate limiting
**Solution**: GLM-4.5 has rate limits. Space out requests or upgrade your API plan

### Issue: Connection errors
**Solution**: Check if you can reach the API:
```bash
curl -X POST https://open.bigmodel.cn/api/anthropic/v1/messages \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{"model":"glm-4-plus","messages":[{"role":"user","content":"Hi"}]}'
```

## Comparison: Claude vs GLM-4.5

| Feature | Claude (Original) | GLM-4.5 |
|---------|------------------|---------|
| Language Support | Primarily English | Chinese + English |
| Code Quality | Excellent | Very Good |
| Response Speed | Fast | Fast |
| Context Window | 200K tokens | 128K tokens |
| Cost | Higher | Lower |
| API Availability | Limited regions | Wider availability |

## Best Practices

1. **Use appropriate model for task complexity**
   - Complex tasks → glm-4-plus
   - Simple tasks → glm-4-air

2. **Optimize prompts for GLM-4.5**
   - Be specific and clear
   - Use examples when needed
   - Specify output format

3. **Monitor API usage**
   - Track token consumption
   - Set up usage alerts
   - Use caching when possible

4. **Backup configuration**
   - Keep API key secure
   - Document custom settings
   - Version control configs

## Security Notes

- **Never commit API keys** to version control
- Store keys in environment variables only
- Use `.env` files with `.gitignore` for projects
- Rotate keys regularly
- Monitor API usage for anomalies

## Additional Resources

- [Zhipu AI Documentation](https://open.bigmodel.cn/dev/api)
- [Claude Code Documentation](https://docs.anthropic.com/claude/docs/claude-code)
- [GLM-4.5 Model Card](https://github.com/THUDM/GLM-4)
- [API Key Management](https://z.ai/manage-apikey/apikey-list)

## Support

For issues with:
- **GLM-4.5 API**: Contact Zhipu AI support
- **Claude Code**: Check Anthropic documentation
- **Integration**: Review this guide or setup scripts

---

*Note: This integration uses GLM-4.5 as a backend for Claude Code. The interface and commands remain the same, only the underlying model changes.*