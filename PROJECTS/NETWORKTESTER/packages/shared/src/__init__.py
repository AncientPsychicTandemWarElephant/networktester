"""
NETWORKTESTER Shared Package
Common utilities and protocols for controller and agent nodes.
"""

__version__ = "0.0.1"

from .downsampling import downsample, MAX_SPARKLINE_POINTS

__all__ = ["downsample", "MAX_SPARKLINE_POINTS"]
