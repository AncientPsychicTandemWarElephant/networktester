"""
SOW-107: Stress Test Report Generator

Generates comprehensive test reports with anomaly detection,
verdict calculation, and multiple export formats.
"""

import csv
import io
import json
import logging
import secrets
from dataclasses import dataclass, field, asdict
from datetime import datetime
from typing import Optional, Any, Literal

logger = logging.getLogger(__name__)


# =============================================================================
# Schema Version
# =============================================================================

SCHEMA_VERSION = "1.0"


# =============================================================================
# Types (aligned with TypeScript types)
# =============================================================================

TestVerdict = Literal['PASS', 'FAIL', 'WARN']
AnomalyType = Literal['throughput_low', 'latency_high', 'packet_loss', 'timeout', 'error']
ChannelStatus = Literal['pass', 'fail', 'warn']
SegmentStatus = Literal['pass', 'fail', 'skip']
TestMethod = Literal['continuous', 'event-chunked']


@dataclass
class ChannelResult:
    """Result for a single channel."""
    channel: str
    traffic_type: str
    avg_throughput: float
    status: ChannelStatus


@dataclass
class SegmentResult:
    """Result for a single segment/event."""
    event_index: int
    event_name: str
    start_time: float
    end_time: float
    status: SegmentStatus
    metrics: dict[str, float] = field(default_factory=dict)


@dataclass
class ReportConfig:
    """Test configuration snapshot."""
    ports: list[str]
    events: list[dict[str, Any]]
    thresholds: dict[str, float]


@dataclass
class ReportSummary:
    """Summary statistics."""
    total_events: int
    completed_events: int
    failed_events: int
    pass_rate: float


@dataclass
class Anomaly:
    """Detected anomaly."""
    event_index: int
    event_name: str
    anomaly_type: AnomalyType
    expected: float
    actual: float
    deviation: float
    timestamp: str
    channel: Optional[str] = None


@dataclass
class ReportMetrics:
    """Aggregate metrics."""
    avg_throughput: float
    min_throughput: float
    max_throughput: float
    avg_latency: float
    max_latency: float
    total_packet_loss: float


@dataclass
class StressTestReport:
    """Complete stress test report."""
    # Correlation
    id: str
    session_id: str
    schema_version: str

    # Identification
    timestamp: str
    profile_name: str
    test_method: TestMethod
    duration: int

    # Results
    channels: list[ChannelResult]
    summary: ReportSummary
    anomalies: list[Anomaly]
    metrics: ReportMetrics
    recommendations: list[str]
    verdict: TestVerdict

    # Optional
    profile_id: Optional[str] = None
    segments: Optional[list[SegmentResult]] = None
    config: Optional[ReportConfig] = None

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        result = {
            "id": self.id,
            "sessionId": self.session_id,
            "schemaVersion": self.schema_version,
            "timestamp": self.timestamp,
            "profileName": self.profile_name,
            "testMethod": self.test_method,
            "duration": self.duration,
            "channels": [
                {
                    "channel": ch.channel,
                    "trafficType": ch.traffic_type,
                    "avgThroughput": round(ch.avg_throughput, 2),
                    "status": ch.status,
                }
                for ch in self.channels
            ],
            "summary": {
                "totalEvents": self.summary.total_events,
                "completedEvents": self.summary.completed_events,
                "failedEvents": self.summary.failed_events,
                "passRate": round(self.summary.pass_rate, 1),
            },
            "anomalies": [
                {
                    "eventIndex": a.event_index,
                    "eventName": a.event_name,
                    "channel": a.channel,
                    "type": a.anomaly_type,
                    "expected": round(a.expected, 2),
                    "actual": round(a.actual, 2),
                    "deviation": round(a.deviation, 2),
                    "timestamp": a.timestamp,
                }
                for a in self.anomalies
            ],
            "metrics": {
                "avgThroughput": round(self.metrics.avg_throughput, 2),
                "minThroughput": round(self.metrics.min_throughput, 2),
                "maxThroughput": round(self.metrics.max_throughput, 2),
                "avgLatency": round(self.metrics.avg_latency, 2),
                "maxLatency": round(self.metrics.max_latency, 2),
                "totalPacketLoss": round(self.metrics.total_packet_loss, 4),
            },
            "recommendations": self.recommendations,
            "verdict": self.verdict,
        }

        if self.profile_id:
            result["profileId"] = self.profile_id

        if self.segments:
            result["segments"] = [
                {
                    "eventIndex": s.event_index,
                    "eventName": s.event_name,
                    "startTime": s.start_time,
                    "endTime": s.end_time,
                    "status": s.status,
                    "metrics": s.metrics,
                }
                for s in self.segments
            ]

        if self.config:
            result["config"] = {
                "ports": self.config.ports,
                "events": self.config.events,
                "thresholds": self.config.thresholds,
            }

        return result


# =============================================================================
# Default Thresholds (REQ-9)
# =============================================================================

DEFAULT_THRESHOLDS: dict[str, dict[str, float]] = {
    "iperf3_tcp": {
        "min_throughput_percent": 95.0,
        "max_latency_ms": 50.0,
        "max_packet_loss_percent": 0.1,
    },
    "iperf3_udp": {
        "min_throughput_percent": 90.0,
        "max_latency_ms": 20.0,
        "max_packet_loss_percent": 1.0,
    },
    "rs485": {
        "min_response_rate": 99.5,
        "max_response_time_ms": 100.0,
    },
    "lidar": {
        "min_packet_rate": 99.0,
        "max_jitter_ms": 5.0,
    },
    "video": {
        "min_frame_rate": 95.0,
        "max_decode_errors": 0.0,
    },
}


# =============================================================================
# Report Generator
# =============================================================================

class ReportGenerator:
    """Generates stress test reports from session data."""

    def __init__(self, thresholds: Optional[dict[str, dict[str, float]]] = None):
        """Initialize report generator.

        Args:
            thresholds: Custom thresholds, or use defaults
        """
        self.thresholds = thresholds or DEFAULT_THRESHOLDS

    def generate_report_id(self) -> str:
        """Generate unique report ID."""
        date_str = datetime.utcnow().strftime("%Y-%m-%d")
        suffix = secrets.token_hex(4)
        return f"report-{date_str}-{suffix}"

    def generate(
        self,
        session_id: str,
        session_data: dict[str, Any],
        profile_name: str = "Unknown Profile",
        profile_id: Optional[str] = None,
    ) -> StressTestReport:
        """Generate a stress test report from session data.

        Args:
            session_id: Session identifier
            session_data: Complete session data including results
            profile_name: Profile name for report
            profile_id: Optional profile ID

        Returns:
            StressTestReport: Generated report
        """
        report_id = self.generate_report_id()
        timestamp = datetime.utcnow().isoformat() + "Z"

        # Extract config
        config_data = session_data.get("config", {})
        events = config_data.get("events", [])
        ports = config_data.get("ports", [])
        duration = config_data.get("duration_seconds", 0)
        test_method = config_data.get("test_method", "continuous")

        # Extract results
        results = session_data.get("results", {})
        port_results = results.get("port_results", [])
        metrics_history = results.get("metrics_history", [])

        # Calculate channel results
        channels = self._calculate_channel_results(port_results, config_data)

        # Calculate segments (for event-chunked tests)
        segments = None
        if test_method == "event-chunked" and events:
            segments = self._calculate_segment_results(events, metrics_history, results)

        # Calculate summary
        summary = self._calculate_summary(events, segments, results)

        # Detect anomalies
        anomalies = self._detect_anomalies(
            events, port_results, metrics_history, config_data
        )

        # Calculate aggregate metrics
        metrics = self._calculate_metrics(port_results, metrics_history)

        # Generate recommendations
        recommendations = self._generate_recommendations(anomalies, metrics, summary)

        # Calculate verdict
        verdict = self._calculate_verdict(anomalies, summary)

        # Build config snapshot
        config = ReportConfig(
            ports=ports,
            events=[{"time": e.get("time", 0), "name": e.get("name", "")} for e in events],
            thresholds=config_data.get("thresholds", {}),
        )

        return StressTestReport(
            id=report_id,
            session_id=session_id,
            schema_version=SCHEMA_VERSION,
            timestamp=timestamp,
            profile_name=profile_name,
            profile_id=profile_id,
            test_method=test_method,
            duration=duration,
            channels=channels,
            segments=segments,
            config=config,
            summary=summary,
            anomalies=anomalies,
            metrics=metrics,
            recommendations=recommendations,
            verdict=verdict,
        )

    def _calculate_channel_results(
        self,
        port_results: list[dict[str, Any]],
        config: dict[str, Any],
    ) -> list[ChannelResult]:
        """Calculate per-channel results."""
        channels = []
        channel_mapping = {"port1": "CH 1", "port2": "CH 2", "port3": "CH 3", "port4": "CH 4"}

        for pr in port_results:
            port_name = pr.get("port_name", "")
            channel_name = channel_mapping.get(port_name, port_name)
            traffic_type = pr.get("traffic_type", "iperf3_tcp")
            throughput = pr.get("throughput_mbps", 0)
            result = pr.get("result", "unknown")

            # Determine status
            if result == "pass":
                status: ChannelStatus = "pass"
            elif result == "fail":
                status = "fail"
            else:
                status = "warn"

            channels.append(ChannelResult(
                channel=channel_name,
                traffic_type=traffic_type,
                avg_throughput=throughput,
                status=status,
            ))

        return channels

    def _calculate_segment_results(
        self,
        events: list[dict[str, Any]],
        metrics_history: list[dict[str, Any]],
        results: dict[str, Any],
    ) -> list[SegmentResult]:
        """Calculate per-segment results for event-chunked tests."""
        segments = []
        segment_results = results.get("segment_results", [])

        for i, event in enumerate(events):
            event_name = event.get("name", f"Event {i}")
            start_time = event.get("time", 0)

            # Calculate end time (next event time or test end)
            if i + 1 < len(events):
                end_time = events[i + 1].get("time", start_time)
            else:
                end_time = start_time + results.get("duration_seconds", 10)

            # Find matching segment result
            seg_result = None
            for sr in segment_results:
                if sr.get("event_index") == i:
                    seg_result = sr
                    break

            # Determine status
            if seg_result:
                passed = seg_result.get("passed", False)
                skipped = seg_result.get("skipped", False)
                if skipped:
                    status: SegmentStatus = "skip"
                elif passed:
                    status = "pass"
                else:
                    status = "fail"
                metrics = seg_result.get("metrics", {})
            else:
                status = "skip"
                metrics = {}

            segments.append(SegmentResult(
                event_index=i,
                event_name=event_name,
                start_time=start_time,
                end_time=end_time,
                status=status,
                metrics=metrics,
            ))

        return segments

    def _calculate_summary(
        self,
        events: list[dict[str, Any]],
        segments: Optional[list[SegmentResult]],
        results: dict[str, Any],
    ) -> ReportSummary:
        """Calculate summary statistics."""
        total_events = len(events) if events else 1

        if segments:
            completed = sum(1 for s in segments if s.status != "skip")
            failed = sum(1 for s in segments if s.status == "fail")
        else:
            # For continuous tests, use overall result
            overall = results.get("overall_result", "unknown")
            completed = 1
            failed = 0 if overall == "pass" else 1

        pass_rate = ((completed - failed) / completed * 100) if completed > 0 else 0

        return ReportSummary(
            total_events=total_events,
            completed_events=completed,
            failed_events=failed,
            pass_rate=pass_rate,
        )

    def _detect_anomalies(
        self,
        events: list[dict[str, Any]],
        port_results: list[dict[str, Any]],
        metrics_history: list[dict[str, Any]],
        config: dict[str, Any],
    ) -> list[Anomaly]:
        """Detect anomalies based on threshold violations."""
        anomalies = []
        threshold_mbps = config.get("throughput_threshold_mbps", 900)

        for i, pr in enumerate(port_results):
            port_name = pr.get("port_name", "")
            throughput = pr.get("throughput_mbps", 0)
            latency = pr.get("latency_ms")
            packet_loss = pr.get("packet_loss_percent")
            traffic_type = pr.get("traffic_type", "iperf3_tcp")

            # Get thresholds for this traffic type
            type_thresholds = self.thresholds.get(traffic_type, {})
            min_throughput_pct = type_thresholds.get("min_throughput_percent", 95)
            max_latency = type_thresholds.get("max_latency_ms", 50)
            max_loss = type_thresholds.get("max_packet_loss_percent", 0.1)

            # Check throughput
            expected_throughput = threshold_mbps * (min_throughput_pct / 100)
            if throughput < expected_throughput:
                deviation = ((expected_throughput - throughput) / expected_throughput) * 100
                anomalies.append(Anomaly(
                    event_index=i,
                    event_name=events[i].get("name", f"Event {i}") if i < len(events) else f"Port {port_name}",
                    channel=port_name,
                    anomaly_type="throughput_low",
                    expected=expected_throughput,
                    actual=throughput,
                    deviation=deviation,
                    timestamp=pr.get("tested_at", datetime.utcnow().isoformat() + "Z"),
                ))

            # Check latency
            if latency is not None and latency > max_latency:
                deviation = ((latency - max_latency) / max_latency) * 100
                anomalies.append(Anomaly(
                    event_index=i,
                    event_name=events[i].get("name", f"Event {i}") if i < len(events) else f"Port {port_name}",
                    channel=port_name,
                    anomaly_type="latency_high",
                    expected=max_latency,
                    actual=latency,
                    deviation=deviation,
                    timestamp=pr.get("tested_at", datetime.utcnow().isoformat() + "Z"),
                ))

            # Check packet loss
            if packet_loss is not None and packet_loss > max_loss:
                deviation = ((packet_loss - max_loss) / max_loss) * 100 if max_loss > 0 else 100
                anomalies.append(Anomaly(
                    event_index=i,
                    event_name=events[i].get("name", f"Event {i}") if i < len(events) else f"Port {port_name}",
                    channel=port_name,
                    anomaly_type="packet_loss",
                    expected=max_loss,
                    actual=packet_loss,
                    deviation=deviation,
                    timestamp=pr.get("tested_at", datetime.utcnow().isoformat() + "Z"),
                ))

        return anomalies

    def _calculate_metrics(
        self,
        port_results: list[dict[str, Any]],
        metrics_history: list[dict[str, Any]],
    ) -> ReportMetrics:
        """Calculate aggregate metrics."""
        throughputs = [pr.get("throughput_mbps", 0) for pr in port_results]
        latencies = [pr.get("latency_ms", 0) for pr in port_results if pr.get("latency_ms") is not None]
        losses = [pr.get("packet_loss_percent", 0) for pr in port_results if pr.get("packet_loss_percent") is not None]

        # Also aggregate from metrics history if available
        for mh in metrics_history:
            if "throughput_mbps" in mh:
                throughputs.append(mh["throughput_mbps"])
            if "latency_ms" in mh:
                latencies.append(mh["latency_ms"])

        avg_throughput = sum(throughputs) / len(throughputs) if throughputs else 0
        min_throughput = min(throughputs) if throughputs else 0
        max_throughput = max(throughputs) if throughputs else 0
        avg_latency = sum(latencies) / len(latencies) if latencies else 0
        max_latency = max(latencies) if latencies else 0
        total_packet_loss = sum(losses) / len(losses) if losses else 0

        return ReportMetrics(
            avg_throughput=avg_throughput,
            min_throughput=min_throughput,
            max_throughput=max_throughput,
            avg_latency=avg_latency,
            max_latency=max_latency,
            total_packet_loss=total_packet_loss,
        )

    def _generate_recommendations(
        self,
        anomalies: list[Anomaly],
        metrics: ReportMetrics,
        summary: ReportSummary,
    ) -> list[str]:
        """Generate recommendations based on findings."""
        recommendations = []

        if not anomalies and summary.pass_rate >= 100:
            recommendations.append("System performance is within expected parameters.")
            return recommendations

        # Check for throughput issues
        throughput_anomalies = [a for a in anomalies if a.anomaly_type == "throughput_low"]
        if throughput_anomalies:
            recommendations.append(
                f"Throughput below threshold detected on {len(throughput_anomalies)} channel(s). "
                "Check network cable connections and switch configuration."
            )

        # Check for latency issues
        latency_anomalies = [a for a in anomalies if a.anomaly_type == "latency_high"]
        if latency_anomalies:
            recommendations.append(
                f"High latency detected on {len(latency_anomalies)} channel(s). "
                "Investigate network congestion or switch buffering issues."
            )

        # Check for packet loss
        loss_anomalies = [a for a in anomalies if a.anomaly_type == "packet_loss"]
        if loss_anomalies:
            recommendations.append(
                f"Packet loss detected on {len(loss_anomalies)} channel(s). "
                "Check for cable quality issues, duplex mismatch, or overloaded network."
            )

        # Check pass rate
        if summary.pass_rate < 80:
            recommendations.append(
                f"Low pass rate ({summary.pass_rate:.0f}%). "
                "Consider running individual channel tests to isolate issues."
            )

        return recommendations

    def _calculate_verdict(
        self,
        anomalies: list[Anomaly],
        summary: ReportSummary,
    ) -> TestVerdict:
        """Calculate overall test verdict."""
        # Check for critical anomalies
        critical_types = ["throughput_low", "packet_loss", "timeout", "error"]
        critical_anomalies = [a for a in anomalies if a.anomaly_type in critical_types]

        if critical_anomalies or summary.failed_events > 0:
            return "FAIL"

        # Check for warnings
        warning_types = ["latency_high"]
        warning_anomalies = [a for a in anomalies if a.anomaly_type in warning_types]

        if warning_anomalies or summary.pass_rate < 100:
            return "WARN"

        return "PASS"


# =============================================================================
# Export Functions (REQ-3)
# =============================================================================

def export_json(report: StressTestReport) -> str:
    """Export report as JSON."""
    return json.dumps(report.to_dict(), indent=2)


def export_markdown(report: StressTestReport) -> str:
    """Export report as Markdown."""
    verdict_emoji = {"PASS": "✅", "FAIL": "❌", "WARN": "⚠️"}.get(report.verdict, "❓")

    lines = [
        f"# Stress Test Report: {report.profile_name}",
        f"**Date:** {report.timestamp}",
        f"**Verdict:** {verdict_emoji} {report.verdict}",
        "",
        "## Summary",
        "| Metric | Value |",
        "|--------|-------|",
        f"| Total Events | {report.summary.total_events} |",
        f"| Completed | {report.summary.completed_events} |",
        f"| Failed | {report.summary.failed_events} |",
        f"| Pass Rate | {report.summary.pass_rate:.0f}% |",
        "",
        "## Performance Metrics",
        f"- **Avg Throughput:** {report.metrics.avg_throughput:.1f} Mbps",
        f"- **Min/Max Throughput:** {report.metrics.min_throughput:.1f} / {report.metrics.max_throughput:.1f} Mbps",
        f"- **Avg Latency:** {report.metrics.avg_latency:.1f} ms",
        f"- **Max Latency:** {report.metrics.max_latency:.1f} ms",
        f"- **Total Packet Loss:** {report.metrics.total_packet_loss:.2f}%",
        "",
    ]

    # Channels
    if report.channels:
        lines.extend([
            "## Channel Results",
            "| Channel | Traffic Type | Avg Throughput | Status |",
            "|---------|--------------|----------------|--------|",
        ])
        for ch in report.channels:
            status_emoji = {"pass": "✅", "fail": "❌", "warn": "⚠️"}.get(ch.status, "❓")
            lines.append(
                f"| {ch.channel} | {ch.traffic_type} | {ch.avg_throughput:.1f} Mbps | {status_emoji} |"
            )
        lines.append("")

    # Anomalies
    lines.append("## Anomalies")
    if report.anomalies:
        for anomaly in report.anomalies:
            lines.append(
                f"- **{anomaly.anomaly_type}** on {anomaly.channel or 'N/A'}: "
                f"Expected {anomaly.expected:.1f}, got {anomaly.actual:.1f} "
                f"({anomaly.deviation:.1f}% deviation)"
            )
    else:
        lines.append("_No anomalies detected._")
    lines.append("")

    # Recommendations
    lines.append("## Recommendations")
    for rec in report.recommendations:
        lines.append(f"- {rec}")
    lines.append("")

    # Footer
    lines.extend([
        "---",
        f"Report ID: `{report.id}`",
        f"Session ID: `{report.session_id}`",
        f"Schema Version: {report.schema_version}",
    ])

    return "\n".join(lines)


def export_csv(report: StressTestReport) -> str:
    """Export report as CSV."""
    output = io.StringIO()
    writer = csv.writer(output)

    # Header row
    writer.writerow([
        "id", "timestamp", "profileName", "verdict",
        "totalEvents", "completedEvents", "failedEvents", "passRate",
        "avgThroughput", "minThroughput", "maxThroughput",
        "avgLatency", "maxLatency", "totalPacketLoss",
    ])

    # Data row
    writer.writerow([
        report.id,
        report.timestamp,
        report.profile_name,
        report.verdict,
        report.summary.total_events,
        report.summary.completed_events,
        report.summary.failed_events,
        round(report.summary.pass_rate, 1),
        round(report.metrics.avg_throughput, 2),
        round(report.metrics.min_throughput, 2),
        round(report.metrics.max_throughput, 2),
        round(report.metrics.avg_latency, 2),
        round(report.metrics.max_latency, 2),
        round(report.metrics.total_packet_loss, 4),
    ])

    return output.getvalue()


# =============================================================================
# Singleton
# =============================================================================

_report_generator: Optional[ReportGenerator] = None


def get_report_generator() -> ReportGenerator:
    """Get global report generator instance."""
    global _report_generator
    if _report_generator is None:
        _report_generator = ReportGenerator()
    return _report_generator
