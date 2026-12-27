"""
ML Artifact Integrity Verifier for CyberAI.

Implements SHA-256 verification against a trusted manifest before
allowing model artifacts to be unpickled by ModelLoader.

Phase 4A: Production Security & Reliability Hardening

Trust Model:
- The manifest (artifacts_manifest.json) is the trust source.
- Checksums are NEVER regenerated automatically at startup.
- Mismatched artifacts are rejected in production (refused to unpickle).
- In development, mismatches produce warnings but loading proceeds.
"""

import hashlib
import json
import logging
import os
from dataclasses import dataclass, field
from typing import Dict, List, Optional

logger = logging.getLogger("Cyberai.ArtifactVerifier")


@dataclass
class ArtifactVerificationResult:
    """Result of verifying a single artifact."""
    filename: str
    subfolder: str
    expected_sha256: str
    actual_sha256: Optional[str] = None
    verified: bool = False
    error: Optional[str] = None


@dataclass
class VerificationReport:
    """Aggregated verification report for all artifacts."""
    manifest_loaded: bool = False
    total_artifacts: int = 0
    verified_count: int = 0
    failed_count: int = 0
    skipped_count: int = 0
    results: List[ArtifactVerificationResult] = field(default_factory=list)

    @property
    def all_verified(self) -> bool:
        return self.manifest_loaded and self.failed_count == 0


def calculate_sha256(filepath: str) -> str:
    """
    Calculate SHA-256 checksum of a file.
    
    Reads file in chunks to handle large model artifacts
    without excessive memory usage.
    """
    sha256 = hashlib.sha256()
    with open(filepath, "rb") as f:
        for chunk in iter(lambda: f.read(8192), b""):
            sha256.update(chunk)
    return sha256.hexdigest()


def load_manifest(manifest_path: str) -> Optional[Dict]:
    """
    Load the trusted artifacts manifest.
    
    Returns None if manifest is missing or malformed.
    Never generates or regenerates the manifest.
    """
    if not os.path.isfile(manifest_path):
        logger.warning(f"[ArtifactVerifier] Manifest not found: {manifest_path}")
        return None
    
    try:
        with open(manifest_path, "r") as f:
            manifest = json.load(f)
        
        if "artifacts" not in manifest or not isinstance(manifest["artifacts"], list):
            logger.error("[ArtifactVerifier] Manifest malformed: missing 'artifacts' list")
            return None
        
        return manifest
    except (json.JSONDecodeError, OSError) as e:
        logger.error(f"[ArtifactVerifier] Failed to load manifest: {e}")
        return None


def verify_artifact(filepath: str, expected_sha256: str) -> ArtifactVerificationResult:
    """
    Verify a single artifact's SHA-256 against the expected checksum.
    
    Args:
        filepath: Absolute path to the artifact file
        expected_sha256: Expected SHA-256 from the trusted manifest
    
    Returns:
        ArtifactVerificationResult with verification status
    """
    filename = os.path.basename(filepath)
    subfolder = os.path.basename(os.path.dirname(filepath))
    
    result = ArtifactVerificationResult(
        filename=filename,
        subfolder=subfolder,
        expected_sha256=expected_sha256
    )
    
    if not os.path.isfile(filepath):
        result.error = f"Artifact file not found: {filepath}"
        return result
    
    try:
        actual = calculate_sha256(filepath)
        result.actual_sha256 = actual
        
        if actual == expected_sha256:
            result.verified = True
        else:
            result.error = (
                f"SHA-256 mismatch for {filename}: "
                f"expected={expected_sha256[:16]}... actual={actual[:16]}..."
            )
    except OSError as e:
        result.error = f"Failed to read artifact {filename}: {e}"
    
    return result


def verify_all_artifacts(manifest_path: str, artifacts_dir: str) -> VerificationReport:
    """
    Verify all artifacts listed in the manifest against their on-disk checksums.
    
    This is called at startup by ModelLoader.
    Checksum calculation happens ONCE at load time, not per inference.
    
    Args:
        manifest_path: Path to artifacts_manifest.json
        artifacts_dir: Root directory containing artifact subfolders
    
    Returns:
        VerificationReport with per-artifact results
    """
    report = VerificationReport()
    
    manifest = load_manifest(manifest_path)
    if manifest is None:
        logger.warning("[ArtifactVerifier] No manifest available — verification skipped")
        return report
    
    report.manifest_loaded = True
    report.total_artifacts = len(manifest["artifacts"])
    
    for entry in manifest["artifacts"]:
        filename = entry.get("filename")
        subfolder = entry.get("subfolder")
        expected_sha256 = entry.get("sha256")
        
        if not all([filename, subfolder, expected_sha256]):
            logger.warning(f"[ArtifactVerifier] Skipping malformed manifest entry: {entry}")
            report.skipped_count += 1
            continue
        
        filepath = os.path.join(artifacts_dir, subfolder, filename)
        
        if not os.path.exists(filepath):
            # Artifact doesn't exist on disk — not necessarily an error
            # (some artifacts are optional/legacy)
            report.skipped_count += 1
            continue
        
        result = verify_artifact(filepath, expected_sha256)
        report.results.append(result)
        
        if result.verified:
            report.verified_count += 1
        else:
            report.failed_count += 1
            logger.error(f"[ArtifactVerifier] INTEGRITY FAILURE: {result.error}")
    
    # Summary log
    if report.all_verified:
        logger.info(
            f"[ArtifactVerifier] All {report.verified_count} artifacts verified successfully"
        )
    else:
        logger.error(
            f"[ArtifactVerifier] Verification complete: "
            f"{report.verified_count} verified, {report.failed_count} FAILED, "
            f"{report.skipped_count} skipped"
        )
    
    return report


def get_manifest_checksums(manifest_path: str) -> Dict[str, str]:
    """
    Build a lookup dictionary of {subfolder/filename: sha256} from the manifest.
    
    Used by ModelLoader to quickly look up expected checksums during loading.
    """
    manifest = load_manifest(manifest_path)
    if manifest is None:
        return {}
    
    checksums = {}
    for entry in manifest["artifacts"]:
        key = os.path.join(entry.get("subfolder", ""), entry.get("filename", ""))
        checksums[key] = entry.get("sha256", "")
    
    return checksums
