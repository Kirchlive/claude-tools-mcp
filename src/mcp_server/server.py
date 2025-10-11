"""
FastMCP Server for Claude Code Agent Orchestration.

This module provides the main MCP server instance that enables spawning
and managing Claude Code sub-agents through MCP tools.
"""

import argparse
import logging
import subprocess
import sys
import time
import webbrowser
from contextlib import asynccontextmanager
from pathlib import Path

from fastmcp import FastMCP

# Configure logging to stderr (NEVER stdout for STDIO transport!)
logger = logging.getLogger(__name__)
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    handlers=[logging.StreamHandler(sys.stderr)],
)


@asynccontextmanager
async def lifespan(server: FastMCP):
    """Lifespan context manager for server initialization and cleanup."""
    # Startup
    logger.info("Claude Tools MCP Server starting...")

    # Ensure .claude/agents directory exists
    agents_dir = Path(".claude/agents")
    agents_dir.mkdir(parents=True, exist_ok=True)
    logger.info(f"Agent directory ready: {agents_dir.absolute()}")

    yield

    # Shutdown
    logger.info("Claude Tools MCP Server shutting down...")


# Create FastMCP server instance
mcp = FastMCP(
    name="subagent-mcp-tools",
    instructions=(
        "MCP server for spawning and managing Claude Code sub-agents. "
        "Use the define_agent tool to create new specialized agents that can "
        "delegate tasks and collaborate on complex workflows."
    ),
    lifespan=lifespan,
)

# Import and register tools
# Note: Import after mcp instance creation to avoid circular imports
from mcp_server.tools.define_agent import define_agent
from mcp_server.tools.init_coordination import init_coordination
from mcp_server.tools.list_agents import list_agents
from mcp_server.tools.plan_tasks import plan_tasks
from mcp_server.tools.prepare_execution import prepare_execution
from mcp_server.tools.register_agents import register_agents

# Register tools manually (avoiding circular import with @mcp.tool decorator)
# Core agent lifecycle
mcp.tool(define_agent)
mcp.tool(prepare_execution)
mcp.tool(list_agents)

# Coordination layer
mcp.tool(init_coordination)
mcp.tool(register_agents)
mcp.tool(plan_tasks)


def launch_demo_mode() -> None:
    """Launch MCP Inspector with temporary agent playground."""
    print("🎮 Starting demo mode...")
    print()

    # Create temporary demo directory
    demo_dir = Path("/tmp/subagent-mcp-tools-demo")
    demo_dir.mkdir(exist_ok=True)
    (demo_dir / ".claude/agents").mkdir(parents=True, exist_ok=True)

    print(f"📁 Demo workspace: {demo_dir}")
    print("📖 Launching MCP Inspector in browser...")
    print()

    # Start MCP Inspector
    inspector_url = "http://localhost:5173"

    try:
        # Launch inspector (non-blocking)
        subprocess.Popen(
            ["npx", "@modelcontextprotocol/inspector"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        # Wait for inspector to start
        time.sleep(3)

        # Open browser
        webbrowser.open(inspector_url)

        print(f"✅ MCP Inspector running at {inspector_url}")
        print(f"📁 Demo agents stored in: {demo_dir}")
        print()
        print("💡 Try these commands in the inspector:")
        print("   - define_agent: Create a new specialized agent")
        print("   - list_agents: See all available agents")
        print("   - init_coordination: Initialize agent coordination")
        print()
        print("Press Ctrl+C to stop")
        print()

        # Change to demo directory and run server
        import os

        os.chdir(demo_dir)
        run_server()

    except KeyboardInterrupt:
        print()
        print("👋 Demo mode stopped")
        sys.exit(0)
    except FileNotFoundError:
        print("❌ Error: npx not found. Please install Node.js v18+")
        print("   Download from: https://nodejs.org/")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Error launching demo mode: {e}")
        sys.exit(1)


def run_installer() -> None:
    """Run interactive installer."""
    print("🚀 Running interactive installer...")
    print()

    # Locate install script
    script_path = Path(__file__).parent.parent.parent / "scripts" / "install.sh"

    if not script_path.exists():
        print("❌ Error: install.sh not found")
        print(f"   Expected location: {script_path}")
        print()
        print("Alternative installation methods:")
        print("   1. One-line installer:")
        print(
            "      curl -sSL https://raw.githubusercontent.com/Kirchlive/subagent-mcp-tools/main/scripts/install.sh | sh"
        )
        print()
        print("   OR clone manually:")
        print("      git clone https://github.com/Kirchlive/subagent-mcp-tools.git")
        print("      cd subagent-mcp-tools")
        print("      uv sync")
        sys.exit(1)

    try:
        # Run install script
        subprocess.run(["bash", str(script_path)], check=True)
    except subprocess.CalledProcessError as e:
        print(f"❌ Installation failed with exit code {e.returncode}")
        sys.exit(1)
    except FileNotFoundError:
        print("❌ Error: bash not found. Please install bash or use manual installation.")
        sys.exit(1)


def run_server():
    """Normal server operation."""
    logger.info("Starting Claude Tools MCP Server...")
    mcp.run()


def main() -> None:
    """CLI entry point for running the MCP server."""
    parser = argparse.ArgumentParser(
        description="subagent-mcp-tools: MCP server for Claude Code agent orchestration",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  subagent-mcp-tools              Run MCP server (normal mode)
  subagent-mcp-tools --demo       Launch demo mode with MCP Inspector
  subagent-mcp-tools --install    Run interactive installer

Documentation:
  GitHub: https://github.com/Kirchlive/subagent-mcp-tools
  Install Guide: INSTALL.md
        """,
    )

    parser.add_argument(
        "--demo",
        action="store_true",
        help="Launch demo mode with MCP Inspector (requires Node.js v18+)",
    )

    parser.add_argument("--install", action="store_true", help="Run interactive installer")

    parser.add_argument("--version", action="store_true", help="Show version information")

    args = parser.parse_args()

    if args.version:
        print("subagent-mcp-tools")
        print(f"Version: {__version__}")
        print("GitHub: https://github.com/Kirchlive/subagent-mcp-tools")
        sys.exit(0)

    if args.demo:
        launch_demo_mode()
    elif args.install:
        run_installer()
    else:
        # Normal server mode
        run_server()


if __name__ == "__main__":
    main()
