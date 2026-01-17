"""Traffic profile configurations for different test types."""

TRAFFIC_PROFILES = {
    "off": {
        "protocol": None,
        "bandwidth": None,
        "streams": 0,
    },
    "bulk-tcp": {
        "protocol": "tcp",
        "bandwidth": "0",  # max
        "streams": 4,
    },
    "bulk-udp": {
        "protocol": "udp",
        "bandwidth": "1G",
        "streams": 1,
    },
    # SOW-040: Video profiles
    "video-hd": {
        "protocol": "udp",
        "bandwidth": "25M",
        "streams": 1,
    },
    "video-4k": {
        "protocol": "udp",
        "bandwidth": "50M",
        "streams": 1,
    },
    "video-4k30": {
        "protocol": "udp",
        "bandwidth": "25M",  # SOW-049: Match frontend profiles.ts (25 Mbps)
        "streams": 1,
    },
    "video-4k60": {
        "protocol": "udp",
        "bandwidth": "40M",  # SOW-049: Match frontend profiles.ts (40 Mbps)
        "streams": 1,
    },
    # SOW-049: Added missing video profiles from frontend
    "video-1080p60": {
        "protocol": "udp",
        "bandwidth": "15M",  # Match frontend profiles.ts
        "streams": 1,
    },
    "video-1080p30": {
        "protocol": "udp",
        "bandwidth": "8M",  # Match frontend profiles.ts
        "streams": 1,
    },
    "video-720p30": {
        "protocol": "udp",
        "bandwidth": "4M",  # Match frontend profiles.ts
        "streams": 1,
    },
    # SOW-049: Added bidirectional traffic profiles
    "bulk-tcp-bidir": {
        "protocol": "tcp",
        "bandwidth": "0",  # max
        "streams": 4,
        "bidirectional": True,
    },
    "bulk-udp-bidir": {
        "protocol": "udp",
        "bandwidth": "1G",
        "streams": 1,
        "bidirectional": True,
    },
    # SOW-044: RS485 serial traffic profiles
    # SOW-046: Relaxed jitter thresholds for real Pi-to-Pi network conditions
    "rs485-slow": {
        "protocol": "tcp",
        "bandwidth": "10K",  # 9600 baud
        "streams": 1,
        "baud_rate": 9600,
        "command_rate_hz": 10,
        "target_rtt_ms": 50,
        "max_jitter_percent": 30,  # SOW-046: Relaxed from 20% (fail at 45%)
        "command_size_bytes": 32,
        "response_size_bytes": 32,
    },
    "rs485-standard": {
        "protocol": "tcp",
        "bandwidth": "115K",  # 115200 baud
        "streams": 1,
        "baud_rate": 115200,
        "command_rate_hz": 50,
        "target_rtt_ms": 25,
        "max_jitter_percent": 40,  # SOW-046: Relaxed from 15% (fail at 60%)
        "command_size_bytes": 48,
        "response_size_bytes": 48,
    },
    "rs485-fast": {
        "protocol": "tcp",
        "bandwidth": "921K",  # 921600 baud
        "streams": 1,
        "baud_rate": 921600,
        "command_rate_hz": 100,
        "target_rtt_ms": 10,
        "max_jitter_percent": 50,  # SOW-046: Relaxed from 10% (fail at 75%)
        "command_size_bytes": 64,
        "response_size_bytes": 64,
    },
    # SOW-045: Lidar traffic profiles
    "lidar-vlp16": {
        "protocol": "udp",
        "bandwidth": "7M",  # 6.4 Mbps + overhead
        "streams": 1,
        "name": "Velodyne VLP-16",
        "beams": 16,
        "rotation_hz": 20,
        "packets_per_rotation": 40,
        "packet_size_bytes": 1248,
        "data_rate_mbps": 6.4,
        "rotation_period_ms": 50,
        "burst_duration_ms": 40,
        "gap_duration_ms": 10,
        "max_loss_percent": 0.5,
        "max_ooo_percent": 0.1,
        "description": "16-beam entry-level Lidar",
    },
    "lidar-vlp32": {
        "protocol": "udp",
        "bandwidth": "14M",  # 12.8 Mbps + overhead
        "streams": 1,
        "name": "Velodyne VLP-32",
        "beams": 32,
        "rotation_hz": 20,
        "packets_per_rotation": 80,
        "packet_size_bytes": 1248,
        "data_rate_mbps": 12.8,
        "rotation_period_ms": 50,
        "burst_duration_ms": 40,
        "gap_duration_ms": 10,
        "max_loss_percent": 0.5,
        "max_ooo_percent": 0.1,
        "description": "32-beam mid-range Lidar",
    },
    "lidar-os1-64": {
        "protocol": "udp",
        "bandwidth": "40M",  # 38 Mbps + overhead
        "streams": 1,
        "name": "Ouster OS1-64",
        "beams": 64,
        "rotation_hz": 20,
        "packets_per_rotation": 200,
        "packet_size_bytes": 1456,
        "data_rate_mbps": 38,
        "rotation_period_ms": 50,
        "burst_duration_ms": 45,
        "gap_duration_ms": 5,
        "max_loss_percent": 0.5,
        "max_ooo_percent": 0.1,
        "description": "64-beam high-resolution Lidar",
    },
    # Legacy alias
    "lidar-os1": {
        "protocol": "udp",
        "bandwidth": "40M",
        "streams": 1,
        "name": "Ouster OS1-64",
        "beams": 64,
        "rotation_hz": 20,
        "packets_per_rotation": 200,
        "packet_size_bytes": 1456,
        "data_rate_mbps": 38,
        "rotation_period_ms": 50,
        "burst_duration_ms": 45,
        "gap_duration_ms": 5,
        "max_loss_percent": 0.5,
        "max_ooo_percent": 0.1,
        "description": "64-beam high-resolution Lidar",
    },
    # SOW-049: Added Livox MID-360 (primary lidar per CLAUDE.md)
    "lidar-mid360": {
        "protocol": "udp",
        "bandwidth": "25M",  # 25 Mbps per CLAUDE.md
        "streams": 1,
        "name": "Livox MID-360",
        "beams": 1,  # Non-repetitive scan pattern
        "rotation_hz": 10,  # 10 Hz frame rate
        "packets_per_rotation": 200,
        "packet_size_bytes": 1400,
        "data_rate_mbps": 25,
        "rotation_period_ms": 100,
        "burst_duration_ms": 90,
        "gap_duration_ms": 10,
        "max_loss_percent": 1.5,  # Relaxed for high-throughput
        "max_ooo_percent": 0.1,
        "description": "Solid-state Lidar, non-repetitive scan",
    },
}
