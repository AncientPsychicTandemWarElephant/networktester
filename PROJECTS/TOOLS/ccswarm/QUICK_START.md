# ccswarm Quick Start Guide

**Goal:** Get ccswarm running in 30 minutes

---

## Prerequisites Check

```bash
# Check if Rust is installed
rustc --version
# If not found, continue to Step 1
# If found, skip to Step 2
```

---

## Step 1: Install Rust (5 minutes)

```bash
# Install rustup
curl --proto '=https' --tlsv1.2 -sSf https://sh.rustup.rs | sh

# Press Enter to accept defaults

# Activate Rust
source $HOME/.cargo/env

# Verify
rustc --version  # Should show 1.91.0+
cargo --version  # Should show 1.91.0+
```

✅ **Checkpoint:** Rust installed and verified

---

## Step 2: Install ccswarm (25 minutes)

```bash
# Clone repository
cd ~
git clone https://github.com/nwiizo/ccswarm.git
cd ccswarm

# Build (takes 20-25 minutes on first run)
cargo build --release

# While building, you can:
# - Review README.md in this folder
# - Check FMEASTUDIO project structure
# - Plan which agents to launch next

# Install binary
cargo install --path crates/ccswarm

# Verify
ccswarm --version  # Should show 0.3.7+
```

✅ **Checkpoint:** ccswarm installed

---

## Step 3: Test with Your Project (2 minutes)

```bash
# Navigate to project
cd /path/to/your/project

# Example: FMEASTUDIO
cd /home/nicktrevean/dev/active/fmeastudio

# Initialize ccswarm
ccswarm init

# Launch Terminal UI
ccswarm start

# You should see:
# ┌─────────────────────────────────────────┐
# │ ccswarm - Multi-Agent Orchestration    │
# ├─────────────────────────────────────────┤
# │ ✅ agent-1-database  [COMPLETED]       │
# │ ✅ agent-2-api       [COMPLETED]       │
# │ ⏳ agent-3-ui        [PENDING]         │
# └─────────────────────────────────────────┘
```

✅ **Checkpoint:** ccswarm running with your project

---

## Quick Commands

```bash
# Start ccswarm
ccswarm start

# Show help
ccswarm --help

# Show version
ccswarm --version

# Initialize project
ccswarm init

# Update ccswarm
cd ~/ccswarm && git pull && cargo build --release && cargo install --path crates/ccswarm --force
```

---

## Keyboard Shortcuts (In TUI)

| Key | Action |
|-----|--------|
| `?` | Show help |
| `q` | Quit |
| `n` | New agent |
| `s` | Start agent |
| `m` | Merge branch |
| `↑/↓` | Navigate |
| `Enter` | Select |

---

## Troubleshooting

### Command Not Found

```bash
# Add to PATH
echo 'export PATH="$HOME/.cargo/bin:$PATH"' >> ~/.bashrc
source ~/.bashrc
```

### Build Fails

```bash
# Update Rust
rustup update

# Install dependencies (Linux)
sudo apt-get install build-essential libssl-dev pkg-config

# Clean and retry
cd ~/ccswarm
cargo clean
cargo build --release
```

---

## Next Steps

1. ✅ Install complete
2. 📖 Read full README.md for advanced features
3. 🚀 Launch your first multi-agent workflow
4. 📊 Review FMEASTUDIO_INTEGRATION.md for project-specific guide

---

**Total Time:** ~30 minutes
**One-time Setup:** Yes (subsequent uses are instant)
