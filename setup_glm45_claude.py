#!/usr/bin/env python3
"""
GLM-4.5 Integration Setup for Claude Code
Configure Claude Code to use GLM-4.5 via Zhipu AI API
"""

import os
import sys
import json
import subprocess
from pathlib import Path
from datetime import datetime

class GLM45Setup:
    def __init__(self):
        self.home = Path.home()
        self.bashrc = self.home / '.bashrc'
        self.config = {
            'ANTHROPIC_BASE_URL': 'https://open.bigmodel.cn/api/anthropic',
            'ANTHROPIC_MODEL': 'glm-4-plus',  # GLM-4.5 for complex tasks
            'ANTHROPIC_SMALL_FAST_MODEL': 'glm-4-air',  # GLM-4.5-Air for fast tasks
            'ANTHROPIC_TEMPERATURE': '0.7',
            'ANTHROPIC_MAX_TOKENS': '4096'
        }
        
    def print_header(self):
        """Print setup header"""
        print("=" * 50)
        print("GLM-4.5 Integration Setup for Claude Code")
        print("=" * 50)
        print()
        
    def get_api_key(self):
        """Get API key from user or command line"""
        if len(sys.argv) > 1:
            return sys.argv[1]
            
        print("📌 Get your Zhipu API key from:")
        print("   https://z.ai/manage-apikey/apikey-list")
        print()
        api_key = input("Enter your Zhipu API key: ").strip()
        
        if not api_key:
            print("❌ API key is required!")
            sys.exit(1)
            
        return api_key
        
    def backup_bashrc(self):
        """Create backup of .bashrc"""
        if self.bashrc.exists():
            backup_path = self.bashrc.with_suffix(f'.backup.{datetime.now().strftime("%Y%m%d_%H%M%S")}')
            self.bashrc.rename(backup_path)
            backup_path.rename(self.bashrc)  # Rename back after creating copy
            print(f"📦 Created backup: {backup_path}")
            
    def update_bashrc(self, api_key):
        """Update .bashrc with GLM-4.5 configuration"""
        print("\n🔧 Configuring environment variables...")
        
        # Read existing bashrc
        content = ""
        if self.bashrc.exists():
            content = self.bashrc.read_text()
            
        # Remove existing GLM-4.5 configuration
        lines = content.split('\n')
        new_lines = []
        skip = False
        for line in lines:
            if '# GLM-4.5 Configuration for Claude Code' in line:
                skip = True
            elif skip and line.startswith('export ANTHROPIC_'):
                continue
            elif skip and not line.strip():
                skip = False
                continue
            else:
                new_lines.append(line)
                
        # Add new configuration
        config_section = [
            "",
            "# GLM-4.5 Configuration for Claude Code",
            f"# Added on {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            f"export ANTHROPIC_AUTH_TOKEN=\"{api_key}\""
        ]
        
        for key, value in self.config.items():
            config_section.append(f'export {key}="{value}"')
            print(f"   ✅ Set {key}")
            
        # Write updated bashrc
        new_content = '\n'.join(new_lines) + '\n'.join(config_section) + '\n'
        self.bashrc.write_text(new_content)
        
    def create_claude_config(self, api_key):
        """Create Claude Code specific configuration file"""
        claude_config_dir = self.home / '.config' / 'claude'
        claude_config_dir.mkdir(parents=True, exist_ok=True)
        
        config_file = claude_config_dir / 'glm45_config.json'
        
        config_data = {
            'provider': 'zhipu',
            'base_url': self.config['ANTHROPIC_BASE_URL'],
            'api_key': api_key,
            'models': {
                'main': self.config['ANTHROPIC_MODEL'],
                'fast': self.config['ANTHROPIC_SMALL_FAST_MODEL']
            },
            'parameters': {
                'temperature': float(self.config['ANTHROPIC_TEMPERATURE']),
                'max_tokens': int(self.config['ANTHROPIC_MAX_TOKENS'])
            },
            'created_at': datetime.now().isoformat()
        }
        
        config_file.write_text(json.dumps(config_data, indent=2))
        print(f"\n📄 Created config file: {config_file}")
        
    def test_configuration(self):
        """Test if configuration is working"""
        print("\n🧪 Testing configuration...")
        
        # Source bashrc and test
        test_script = """
        source ~/.bashrc
        if [ -n "$ANTHROPIC_BASE_URL" ] && [ -n "$ANTHROPIC_AUTH_TOKEN" ]; then
            echo "✅ Environment variables are configured"
            echo "   Base URL: $ANTHROPIC_BASE_URL"
            echo "   Model: $ANTHROPIC_MODEL"
            echo "   Fast Model: $ANTHROPIC_SMALL_FAST_MODEL"
        else
            echo "❌ Environment variables not found"
            exit 1
        fi
        """
        
        result = subprocess.run(['bash', '-c', test_script], capture_output=True, text=True)
        print(result.stdout)
        
        if result.returncode != 0:
            print("⚠️  Configuration test failed. Please restart your terminal.")
            
    def print_summary(self, api_key):
        """Print configuration summary"""
        print("\n" + "=" * 50)
        print("✨ GLM-4.5 Setup Complete!")
        print("=" * 50)
        
        print("\n📝 Configuration Summary:")
        print(f"   Base URL: {self.config['ANTHROPIC_BASE_URL']}")
        print(f"   Main Model: {self.config['ANTHROPIC_MODEL']} (GLM-4.5)")
        print(f"   Fast Model: {self.config['ANTHROPIC_SMALL_FAST_MODEL']} (GLM-4.5-Air)")
        print(f"   API Key: {api_key[:10]}..." if len(api_key) > 10 else "   API Key: [SET]")
        
        print("\n📚 Next Steps:")
        print("   1. Restart terminal or run: source ~/.bashrc")
        print("   2. Test with: claude 'Hello, are you using GLM-4.5?'")
        print("   3. Check config: env | grep ANTHROPIC")
        
        print("\n💡 Usage Notes:")
        print("   - GLM-4.5 (glm-4-plus) handles complex coding tasks")
        print("   - GLM-4.5-Air (glm-4-air) handles fast auxiliary tasks")
        print("   - Config stored in ~/.bashrc and ~/.config/claude/")
        
        print("\n📖 Documentation:")
        print("   https://docs.z.ai/devpack/tool/claude")
        
def main():
    """Main setup function"""
    setup = GLM45Setup()
    
    try:
        setup.print_header()
        api_key = setup.get_api_key()
        setup.backup_bashrc()
        setup.update_bashrc(api_key)
        setup.create_claude_config(api_key)
        setup.test_configuration()
        setup.print_summary(api_key)
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Setup cancelled by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Setup failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()