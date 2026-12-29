"""Real-time metadata-only packet capture, flow aggregation, and behavioral detection."""
from .capture_service import (
    NetworkCaptureService,
    check_capture_capabilities,
    discover_interfaces,
    get_network_capture_service,
)
from .flow_aggregator import FlowAggregator, canonical_flow_key, extract_cicids_78_features
from .models import (
    BehavioralAnomaly,
    CaptureState,
    CaptureStats,
    FlowSummary,
    InterfaceInfo,
    PacketMetadata,
)

__all__ = [
    "BehavioralAnomaly",
    "CaptureState",
    "CaptureStats",
    "FlowAggregator",
    "FlowSummary",
    "InterfaceInfo",
    "NetworkCaptureService",
    "PacketMetadata",
    "canonical_flow_key",
    "check_capture_capabilities",
    "discover_interfaces",
    "extract_cicids_78_features",
    "get_network_capture_service",
]
