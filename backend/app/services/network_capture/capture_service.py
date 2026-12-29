"""Isolated, metadata-only network packet capture service with explicit lifecycle & tenant isolation."""
from __future__ import annotations

import importlib.util
import logging
import os
import platform
import queue
import socket
import threading
import time
import uuid
from collections import deque
from typing import Any, Deque, Dict, List, Optional

from .flow_aggregator import FlowAggregator, canonical_flow_key
from .models import (
    BehavioralAnomaly,
    CaptureState,
    CaptureStats,
    FlowSummary,
    InterfaceInfo,
    PacketMetadata,
)

logger = logging.getLogger("Cyberai.NetworkCapture")


def _classify_interface(name: str) -> str:
    n = name.lower()
    if n.startswith("lo"):
        return "loopback"
    if n.startswith(("wl", "en0", "wifi")):
        return "wifi"
    if n.startswith(("eth", "en")):
        return "ethernet"
    if n.startswith(("utun", "awdl", "llw", "gif", "stf", "bridge", "docker", "veth", "ap")):
        return "virtual"
    return "unknown"


def discover_interfaces() -> List[InterfaceInfo]:
    """Discover real OS network interfaces using psutil (if installed) or socket.if_nameindex."""
    results: List[InterfaceInfo] = []
    try:
        import psutil  # type: ignore

        addrs = psutil.net_if_addrs()
        stats = psutil.net_if_stats()
        for name, addr_list in addrs.items():
            ip_list = [
                a.address
                for a in addr_list
                if a.family in (socket.AF_INET, socket.AF_INET6) and a.address
            ]
            st = stats.get(name)
            results.append(
                InterfaceInfo(
                    name=name,
                    kind=_classify_interface(name),
                    is_up=bool(st.isup) if st else True,
                    addresses=ip_list,
                )
            )
    except Exception:
        for _, name in socket.if_nameindex():
            results.append(InterfaceInfo(name=name, kind=_classify_interface(name), is_up=True))
    results.sort(key=lambda i: (0 if i.kind == "loopback" else 1 if i.kind in ("wifi", "ethernet") else 2, i.name))
    return results


def check_capture_capabilities() -> Dict[str, Any]:
    """Report truthful OS/backend packet capture capability and permission status."""
    scapy_available = importlib.util.find_spec("scapy") is not None
    os_name = platform.system()
    is_root = hasattr(os, "geteuid") and os.geteuid() == 0
    has_permission = is_root

    if os_name == "Darwin" and not is_root:
        bpf_devices = [p for p in ("/dev/bpf0", "/dev/bpf1", "/dev/bpf2") if os.path.exists(p)]
        has_permission = any(os.access(p, os.R_OK) for p in bpf_devices)
    elif os_name == "Linux" and not is_root:
        # Non-root Linux requires CAP_NET_RAW/CAP_NET_ADMIN; probe safely without side effects.
        try:
            s = socket.socket(socket.AF_PACKET, socket.SOCK_RAW, socket.ntohs(3))
            s.close()
            has_permission = True
        except PermissionError:
            has_permission = False
        except Exception:
            has_permission = False

    if not scapy_available:
        permission_hint = (
            "Scapy is not installed. Install with `pip install scapy` in backend environment."
        )
    elif os_name == "Darwin" and not has_permission:
        permission_hint = (
            "macOS non-root capture requires read access to /dev/bpf* "
            "(e.g., Wireshark ChmodBPF or `sudo chmod o+r /dev/bpf*`)."
        )
    elif os_name == "Linux" and not has_permission:
        permission_hint = (
            "Linux non-root capture requires `sudo setcap cap_net_raw,cap_net_admin=eip <python-binary>`."
        )
    else:
        permission_hint = None

    return {
        "os": os_name,
        "backend": "scapy" if scapy_available else "unavailable",
        "scapy_available": scapy_available,
        "has_capture_permission": has_permission,
        "can_capture": scapy_available and has_permission,
        "is_root": is_root,
        "permission_hint": permission_hint,
        "payload_capture": False,
        "ml_feature_contract": "cicids_prod_78_v1",
        "ml_from_metadata_only": False,
        "behavioral_detection": True,
    }


def parse_scapy_packet(pkt: Any, interface: str) -> Optional[PacketMetadata]:
    """Extract strictly metadata-only fields from a Scapy packet (IPv4/IPv6, TCP/UDP/ICMP)."""
    try:
        from scapy.layers.inet import ICMP, IP, TCP, UDP  # type: ignore
        from scapy.layers.inet6 import IPv6  # type: ignore

        if IP in pkt:
            ip_layer = pkt[IP]
            src_ip = str(ip_layer.src)
            dst_ip = str(ip_layer.dst)
            ip_ver = 4
        elif IPv6 in pkt:
            ip_layer = pkt[IPv6]
            src_ip = str(ip_layer.src)
            dst_ip = str(ip_layer.dst)
            ip_ver = 6
        else:
            return None

        src_port: Optional[int] = None
        dst_port: Optional[int] = None
        tcp_flags = ""
        if TCP in pkt:
            proto = "TCP"
            src_port = int(pkt[TCP].sport)
            dst_port = int(pkt[TCP].dport)
            tcp_flags = str(pkt[TCP].flags)
        elif UDP in pkt:
            proto = "UDP"
            src_port = int(pkt[UDP].sport)
            dst_port = int(pkt[UDP].dport)
        elif ICMP in pkt:
            proto = "ICMP"
        else:
            proto = "ICMPv6" if ip_ver == 6 else "OTHER"

        flow_id, direction = canonical_flow_key(src_ip, dst_ip, src_port, dst_port, proto)
        return PacketMetadata(
            event_id=str(uuid.uuid4()),
            timestamp=float(getattr(pkt, "time", time.time())),
            interface=interface,
            src_ip=src_ip,
            dst_ip=dst_ip,
            src_port=src_port,
            dst_port=dst_port,
            protocol=proto,
            length=int(len(pkt)),
            tcp_flags=tcp_flags,
            direction=direction,
            flow_id=flow_id,
            ip_version=ip_ver,
        )
    except Exception:
        return None


class NetworkCaptureService:
    """Tenant-aware, bounded, metadata-only live packet capture manager."""

    def __init__(
        self,
        *,
        max_queue_size: int = 2048,
        max_recent_packets: int = 200,
        max_recent_anomalies: int = 200,
        max_flows: int = 4096,
    ) -> None:
        self._lock = threading.Lock()
        self._state: CaptureState = CaptureState.STOPPED
        self._interface: Optional[str] = None
        self._owner_tenant_id: Optional[str] = None
        self._bpf_filter: str = ""
        self._error_message: Optional[str] = None
        self._started_at: Optional[float] = None
        self._stop_event = threading.Event()
        self._sniffer_thread: Optional[threading.Thread] = None
        self._processor_thread: Optional[threading.Thread] = None

        self._packet_queue: "queue.Queue[PacketMetadata]" = queue.Queue(maxsize=max_queue_size)
        self._aggregator = FlowAggregator(max_flows=max_flows)
        self._recent_packets: Deque[PacketMetadata] = deque(maxlen=max_recent_packets)
        self._recent_anomalies: Deque[BehavioralAnomaly] = deque(maxlen=max_recent_anomalies)
        self._captured_packets = 0
        self._capture_drops = 0
        self._bytes_observed = 0

    def get_status(self) -> Dict[str, Any]:
        with self._lock:
            return {
                "state": self._state.value,
                "interface": self._interface,
                "bpf_filter": self._bpf_filter or None,
                "error": self._error_message,
                "started_at": self._started_at,
                "active_duration_s": round(time.time() - self._started_at, 2)
                if self._started_at and self._state == CaptureState.RUNNING
                else 0.0,
                "owner_tenant_id": self._owner_tenant_id,
                "capabilities": check_capture_capabilities(),
            }

    def get_stats(self, *, tenant_id: Optional[str] = None) -> CaptureStats:
        with self._lock:
            if tenant_id and self._owner_tenant_id and self._owner_tenant_id != tenant_id:
                return CaptureStats(
                    captured_packets=0,
                    observed_flows=0,
                    normal_flows=0,
                    anomalies_detected=0,
                    capture_drops=0,
                    bytes_observed=0,
                    packets_per_second=0.0,
                    active_duration_s=0.0,
                    interface=None,
                    state=CaptureState.STOPPED,
                )
            duration = (
                max(0.001, time.time() - self._started_at)
                if self._started_at and self._state == CaptureState.RUNNING
                else 0.0
            )
            pps = self._captured_packets / duration if duration > 0 else 0.0
            total_flows, normal_flows, _ = self._aggregator.summary_counts()
            return CaptureStats(
                captured_packets=self._captured_packets,
                observed_flows=total_flows,
                normal_flows=normal_flows,
                anomalies_detected=len(self._recent_anomalies),
                capture_drops=self._capture_drops,
                bytes_observed=self._bytes_observed,
                packets_per_second=round(pps, 2),
                active_duration_s=round(duration, 2),
                interface=self._interface,
                state=self._state,
            )

    def ingest_packet_metadata(self, pkt: PacketMetadata, *, tenant_id: str) -> List[BehavioralAnomaly]:
        """Direct metadata ingestion hook (used by processor thread and deterministic tests)."""
        anomalies = self._aggregator.ingest(pkt, tenant_id=tenant_id)
        with self._lock:
            self._captured_packets += 1
            self._bytes_observed += pkt.length
            self._recent_packets.append(pkt)
            for a in anomalies:
                self._recent_anomalies.append(a)
        return anomalies

    def _enqueue_packet(self, pkt: PacketMetadata) -> None:
        try:
            self._packet_queue.put_nowait(pkt)
        except queue.Full:
            with self._lock:
                self._capture_drops += 1

    def _processor_loop(self, tenant_id: str) -> None:
        while not self._stop_event.is_set() or not self._packet_queue.empty():
            try:
                pkt = self._packet_queue.get(timeout=0.1)
            except queue.Empty:
                continue
            self.ingest_packet_metadata(pkt, tenant_id=tenant_id)

    def _sniff_loop(self, interface: str, bpf_filter: str) -> None:
        try:
            from scapy.all import sniff  # type: ignore

            sniff(
                iface=interface,
                filter=bpf_filter or None,
                prn=lambda p: (
                    self._enqueue_packet(m)
                    if (m := parse_scapy_packet(p, interface)) is not None
                    else None
                ),
                store=False,
                stop_filter=lambda _: self._stop_event.is_set(),
            )
        except PermissionError:
            with self._lock:
                self._state = CaptureState.PERMISSION_DENIED
                self._error_message = "Permission denied opening packet capture interface."
        except Exception as exc:
            logger.error("Network capture backend error: %s", type(exc).__name__)
            with self._lock:
                if self._state != CaptureState.STOPPING:
                    self._state = CaptureState.ERROR
                    self._error_message = f"Capture error: {type(exc).__name__}"
        finally:
            with self._lock:
                if self._state in (CaptureState.RUNNING, CaptureState.STOPPING, CaptureState.STARTING):
                    self._state = CaptureState.STOPPED
                self._started_at = None

    def start(
        self,
        *,
        interface: str,
        tenant_id: str,
        bpf_filter: str = "",
    ) -> Dict[str, Any]:
        """Start real packet capture on an authorized, discovered interface. Never simulates."""
        available = {i.name for i in discover_interfaces()}
        if interface not in available:
            raise ValueError(f"Interface '{interface}' is not available on this host.")

        caps = check_capture_capabilities()
        if not caps["scapy_available"]:
            with self._lock:
                self._state = CaptureState.ERROR
                self._error_message = caps["permission_hint"]
                self._interface = interface
            return self.get_status()

        if not caps["has_capture_permission"]:
            with self._lock:
                self._state = CaptureState.PERMISSION_DENIED
                self._error_message = caps["permission_hint"]
                self._interface = interface
            return self.get_status()

        with self._lock:
            if self._state in (CaptureState.RUNNING, CaptureState.STARTING):
                raise RuntimeError("A capture session is already active.")
            self._state = CaptureState.STARTING
            self._interface = interface
            self._owner_tenant_id = tenant_id
            self._bpf_filter = (bpf_filter or "").strip()[:256]
            self._error_message = None
            self._stop_event.clear()
            self._aggregator = FlowAggregator()
            self._recent_packets.clear()
            self._recent_anomalies.clear()
            self._captured_packets = 0
            self._capture_drops = 0
            self._bytes_observed = 0
            while not self._packet_queue.empty():
                try:
                    self._packet_queue.get_nowait()
                except queue.Empty:
                    break

            self._processor_thread = threading.Thread(
                target=self._processor_loop,
                args=(tenant_id,),
                name="netcap-processor",
                daemon=True,
            )
            self._sniffer_thread = threading.Thread(
                target=self._sniff_loop,
                args=(interface, self._bpf_filter),
                name="netcap-sniffer",
                daemon=True,
            )
            self._processor_thread.start()
            self._sniffer_thread.start()
            self._state = CaptureState.RUNNING
            self._started_at = time.time()

        return self.get_status()

    def stop(self, *, tenant_id: Optional[str] = None) -> Dict[str, Any]:
        with self._lock:
            if tenant_id and self._owner_tenant_id and self._owner_tenant_id != tenant_id:
                raise PermissionError("Cross-tenant capture stop denied.")
            if self._state in (CaptureState.STOPPED, CaptureState.PERMISSION_DENIED, CaptureState.ERROR):
                self._state = CaptureState.STOPPED
                return self.get_status()
            self._state = CaptureState.STOPPING
            self._stop_event.set()
            sniffer = self._sniffer_thread
            proc = self._processor_thread

        if sniffer and sniffer.is_alive():
            sniffer.join(timeout=1.5)
        if proc and proc.is_alive():
            proc.join(timeout=1.5)

        with self._lock:
            self._state = CaptureState.STOPPED
            self._started_at = None
            self._sniffer_thread = None
            self._processor_thread = None
        return self.get_status()

    def get_recent_packets(self, *, tenant_id: str, limit: int = 100) -> List[PacketMetadata]:
        with self._lock:
            if self._owner_tenant_id and self._owner_tenant_id != tenant_id:
                return []
            items = list(self._recent_packets)[-max(1, limit) :]
            items.reverse()
            return items

    def get_flows(self, *, tenant_id: str, limit: int = 100) -> List[FlowSummary]:
        with self._lock:
            if self._owner_tenant_id and self._owner_tenant_id != tenant_id:
                return []
            return self._aggregator.get_flows(limit=limit)

    def get_anomalies(self, *, tenant_id: str, limit: int = 100) -> List[BehavioralAnomaly]:
        with self._lock:
            if self._owner_tenant_id and self._owner_tenant_id != tenant_id:
                return []
            items = list(self._recent_anomalies)[-max(1, limit) :]
            items.reverse()
            return items


_capture_service: Optional[NetworkCaptureService] = None


def get_network_capture_service() -> NetworkCaptureService:
    global _capture_service
    if _capture_service is None:
        _capture_service = NetworkCaptureService()
    return _capture_service
