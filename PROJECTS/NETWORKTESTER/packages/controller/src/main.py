#!/usr/bin/env python3
"""
NETWORKTESTER Controller
Main entry point for the controller node.
"""

import click
import sys
from pathlib import Path

# Add shared package to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "shared" / "src"))

from protocol import TestType, TestConfig


@click.group()
@click.version_option(version="0.0.1")
def cli():
    """NETWORKTESTER Controller - Network load testing tool."""
    pass


@cli.command()
@click.option("--agent", "-a", required=True, help="Agent node IP address")
@click.option("--port", "-p", default=5201, help="Agent port (default: 5201)")
def connect(agent: str, port: int):
    """Test connection to agent node."""
    click.echo(f"Connecting to agent at {agent}:{port}...")
    # TODO: Implement connection test
    click.echo("Connection test not yet implemented")


@cli.command()
@click.option("--agent", "-a", required=True, help="Agent node IP address")
@click.option("--type", "-t", "test_type",
              type=click.Choice(["bandwidth", "latency", "packet_loss", "jitter", "stress", "all"]),
              default="bandwidth", help="Test type to run")
@click.option("--duration", "-d", default=10, help="Test duration in seconds")
def test(agent: str, test_type: str, duration: int):
    """Run network test against agent node."""
    click.echo(f"Running {test_type} test against {agent} for {duration}s...")

    if test_type == "all":
        for tt in TestType:
            click.echo(f"  - Running {tt.value} test...")
            # TODO: Implement each test
    else:
        # TODO: Implement specific test
        pass

    click.echo("Tests not yet implemented")


@cli.command()
def status():
    """Show controller status."""
    click.echo("NETWORKTESTER Controller Status")
    click.echo("=" * 40)
    click.echo("Version: 0.0.1")
    click.echo("Status: Ready")
    # TODO: Show connected agents, recent tests, etc.


if __name__ == "__main__":
    cli()
