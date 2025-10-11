#!/usr/bin/env bash
# Smart installer for subagent-mcp-tools
# Usage: curl -sSL https://raw.githubusercontent.com/Kirchlive/subagent-mcp-tools/main/scripts/install.sh | sh
# Or: bash scripts/install.sh

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Print colored messages
info() {
    echo -e "${BLUE}ℹ${NC} $1"
}

success() {
    echo -e "${GREEN}✓${NC} $1"
}

warning() {
    echo -e "${YELLOW}⚠${NC} $1"
}

error() {
    echo -e "${RED}✗${NC} $1"
    exit 1
}

# Platform detection
detect_platform() {
    case "$(uname -s)" in
        Linux*)     echo "linux";;
        Darwin*)    echo "mac";;
        MINGW*|MSYS*|CYGWIN*) echo "windows";;
        *)          echo "unknown";;
    esac
}

# Check if command exists
command_exists() {
    command -v "$1" &> /dev/null
}

# Install UV if missing
install_uv() {
    if command_exists uv; then
        success "UV package manager already installed"
        return 0
    fi
    
    info "Installing UV package manager..."
    if curl -LsSf https://astral.sh/uv/install.sh | sh; then
        success "UV installed successfully"
        # Add UV to PATH for current session
        export PATH="$HOME/.local/bin:$PATH"
    else
        error "Failed to install UV"
    fi
}

# Smart path detection
detect_project_path() {
    # Try common locations
    local candidates=(
        "$HOME/projects/subagent-mcp-tools"
        "$HOME/Development/subagent-mcp-tools"
        "$HOME/code/subagent-mcp-tools"
        "$HOME/.local/share/subagent-mcp-tools"
    )
    
    # Check if we're already in the project directory
    if [ -f "$PWD/pyproject.toml" ] && grep -q "subagent-mcp-tools" "$PWD/pyproject.toml" 2>/dev/null; then
        echo "$PWD"
        return 0
    fi
    
    # Check common locations
    for candidate in "${candidates[@]}"; do
        if [ -d "$candidate" ] && [ -f "$candidate/pyproject.toml" ]; then
            echo "$candidate"
            return 0
        fi
    done
    
    # Ask user for custom path
    echo ""
    info "Where would you like to install subagent-mcp-tools?"
    info "Suggested: $HOME/projects/subagent-mcp-tools"
    read -p "Install path: " install_path
    
    # Expand tilde
    install_path="${install_path/#\~/$HOME}"
    
    echo "$install_path"
}

# Detect Claude Desktop config location
detect_claude_config() {
    local platform="$1"
    
    case "$platform" in
        mac)
            echo "$HOME/Library/Application Support/Claude/claude_desktop_config.json"
            ;;
        linux)
            echo "$HOME/.config/Claude/claude_desktop_config.json"
            ;;
        windows)
            echo "$APPDATA/Claude/claude_desktop_config.json"
            ;;
        *)
            error "Unsupported platform: $platform"
            ;;
    esac
}

# Backup existing config
backup_config() {
    local config_file="$1"
    
    if [ ! -f "$config_file" ]; then
        return 0
    fi
    
    local backup_file="${config_file}.backup.$(date +%Y%m%d_%H%M%S)"
    info "Backing up existing config to: $backup_file"
    cp "$config_file" "$backup_file"
    success "Backup created"
}

# Generate MCP config using Python
generate_config() {
    local install_path="$1"
    local config_file="$2"
    
    info "Generating MCP configuration..."
    
    # Ensure config directory exists
    mkdir -p "$(dirname "$config_file")"
    
    # Create or update config using Python
    python3 - <<EOF
import json
import sys
from pathlib import Path

config_file = Path("$config_file")
install_path = Path("$install_path")

# Read existing config or create new
if config_file.exists():
    try:
        with open(config_file, 'r') as f:
            config = json.load(f)
    except json.JSONDecodeError:
        config = {}
else:
    config = {}

# Ensure mcpServers key exists
if "mcpServers" not in config:
    config["mcpServers"] = {}

# Add or update subagent-mcp-tools server
config["mcpServers"]["subagent-mcp-tools"] = {
    "command": "uv",
    "args": ["run", "python", "-m", "mcp_server.server"],
    "cwd": str(install_path.absolute()),
    "env": {
        "PYTHONPATH": str(install_path.absolute())
    }
}

# Write config
with open(config_file, 'w') as f:
    json.dump(config, f, indent=2)

print(f"Config written to: {config_file}")
EOF
}

# Validate installation
validate_installation() {
    local install_path="$1"
    
    info "Validating installation..."
    
    cd "$install_path"
    
    # Check if project structure is valid
    if [ ! -f "pyproject.toml" ]; then
        error "Invalid installation: pyproject.toml not found"
    fi
    
    if [ ! -d "src/mcp_server" ]; then
        error "Invalid installation: src/mcp_server directory not found"
    fi
    
    # Try to import the server module
    if uv run python -c "from mcp_server import server; print('✓ Import successful')" 2>&1 | grep -q "Import successful"; then
        success "Installation validated"
    else
        error "Installation validation failed"
    fi
}

# Print completion message
print_completion() {
    local install_path="$1"
    local config_file="$2"
    
    echo ""
    echo "═══════════════════════════════════════════════════════════════"
    success "Installation complete!"
    echo "═══════════════════════════════════════════════════════════════"
    echo ""
    info "Installation location: $install_path"
    info "Configuration file: $config_file"
    echo ""
    warning "IMPORTANT: Restart Claude Desktop to load the MCP server"
    echo ""
    info "Quick test:"
    echo "  cd $install_path"
    echo "  uv run python -m mcp_server.server --help"
    echo ""
    info "Documentation:"
    echo "  README: $install_path/README.md"
    echo "  GitHub: https://github.com/Kirchlive/subagent-mcp-tools"
    echo ""
}

# Main installation flow
main() {
    echo ""
    echo "═══════════════════════════════════════════════════════════════"
    echo "  subagent-mcp-tools Installer"
    echo "  MCP Server for Claude Code Agent Orchestration"
    echo "═══════════════════════════════════════════════════════════════"
    echo ""
    
    # Detect platform
    local platform
    platform=$(detect_platform)
    info "Platform: $platform"
    
    # Install UV
    install_uv
    
    # Detect installation path
    local install_path
    install_path=$(detect_project_path)
    info "Installation path: $install_path"
    
    # Clone or update repository
    if [ -d "$install_path" ]; then
        info "Existing installation found. Updating..."
        cd "$install_path"
        
        # Check if it's a git repository
        if [ -d ".git" ]; then
            git pull || warning "Failed to update repository (continuing with existing version)"
        else
            warning "Not a git repository. Skipping update."
        fi
    else
        info "Cloning repository..."
        git clone https://github.com/Kirchlive/subagent-mcp-tools.git "$install_path" || error "Failed to clone repository"
        cd "$install_path"
    fi
    
    # Install dependencies
    info "Installing dependencies with UV..."
    uv sync || error "Failed to install dependencies"
    success "Dependencies installed"
    
    # Detect Claude config location
    local config_file
    config_file=$(detect_claude_config "$platform")
    
    # Backup existing config
    backup_config "$config_file"
    
    # Generate MCP configuration
    generate_config "$install_path" "$config_file"
    success "MCP configuration generated"
    
    # Validate installation
    validate_installation "$install_path"
    
    # Print completion message
    print_completion "$install_path" "$config_file"
}

# Run installer
main