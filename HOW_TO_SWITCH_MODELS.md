# How to Switch Between Claude and GLM-4.5

## Quick Answer: You Have Both!

You can use **both** the original Claude and GLM-4.5. Here's how:

## 🎯 Simple Commands

### Check Current Model
```bash
source ~/.claude-multi-model.sh
claude-which
```

### Switch to Original Claude
```bash
source ~/.claude-multi-model.sh
claude-switch-original
```

### Switch to GLM-4.5
```bash
source ~/.claude-multi-model.sh
claude-switch-glm
```

## 🚀 One-Time Commands (Without Switching)

### Use Original Claude Once
```bash
claude_orig "Your question here"
```

### Use GLM-4.5 Once
```bash
claude_glm "Your question here"
```

## 📝 Examples

```bash
# Check what you're using
claude-which
# Output: 🤖 Currently using: Original Claude (Anthropic)

# Switch to GLM-4.5
claude-switch-glm
# Output: ✅ Switched to GLM-4.5 (Zhipu AI)

# Now all claude commands use GLM-4.5
claude "Write a Python function"

# Switch back to original
claude-switch-original
# Output: ✅ Switched to Original Claude (Anthropic)

# Use GLM-4.5 just once without switching
claude_glm "Translate this to Chinese: Hello World"

# Use original Claude just once
claude_orig "Explain quantum computing"
```

## 🔧 Make It Permanent

Add this line to your `~/.bashrc` to set default:

**For GLM-4.5 as default:**
```bash
echo "use_claude_glm45" >> ~/.bashrc
```

**For Original Claude as default:**
```bash
echo "use_claude_original" >> ~/.bashrc
```

## 📊 Current Configuration

- **GLM-4.5 API Key**: Already configured ✅
- **Original Claude**: Uses default Anthropic connection ✅
- **Both Available**: Yes! ✅

## 💡 Pro Tips

1. **GLM-4.5** is good for:
   - Cost-effective usage
   - Chinese language tasks
   - When Anthropic API is unavailable

2. **Original Claude** is good for:
   - Maximum capability
   - Latest Claude features
   - Critical tasks

3. **Quick Test:**
```bash
# Test both models
claude_orig "Say hello"
claude_glm "Say hello"
```

That's it! You can now use both models whenever you want.