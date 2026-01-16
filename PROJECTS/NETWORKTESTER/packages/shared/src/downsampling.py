"""SOW-084: Downsampling utilities for sparkline data."""

from typing import List, Union

MAX_SPARKLINE_POINTS = 500


def downsample(values: List[Union[int, float]], max_points: int = MAX_SPARKLINE_POINTS) -> List[float]:
    """Downsample array to max_points using simple averaging.

    Args:
        values: Input array of numeric values
        max_points: Maximum output size (default 500)

    Returns:
        Downsampled array, or original if already within limit
    """
    if not values or len(values) <= max_points:
        return [float(v) for v in values] if values else []

    step = len(values) / max_points
    result = []
    for i in range(max_points):
        start = int(i * step)
        end = int((i + 1) * step)
        chunk = values[start:end]
        if chunk:
            result.append(round(sum(chunk) / len(chunk), 2))
    return result
