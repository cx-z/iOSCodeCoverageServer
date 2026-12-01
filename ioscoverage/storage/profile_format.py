"""Fixed profile locations; metadata can never supply a filesystem path."""

from typing import Mapping
from ioscoverage.storage.common import CoverageStoreError


def profile_format(metadata: Mapping[str, object]) -> str:
    """Resolves the optional schema-1 extension without changing legacy identity."""
    if metadata.get("schema_version") == 2 and metadata.get("platform") == "android" and metadata.get("profile_format") == "jacoco_exec":
        return "jacoco_exec"
    value = metadata.get("profile_format", "raw")
    if value not in ("raw", "indexed"):
        raise CoverageStoreError("invalid_metadata", "unsupported profile_format")
    return str(value)


def payload_name(metadata: Mapping[str, object]) -> str:
    """Returns only a server-owned constant for the validated format."""
    if profile_format(metadata) == "jacoco_exec":
        return "payload.exec"
    return "payload.profdata" if profile_format(metadata) == "indexed" else "payload.profraw"


def profile_extension(metadata: Mapping[str, object]) -> str:
    """Keeps the HTTP filename and durable payload format in agreement."""
    if profile_format(metadata) == "jacoco_exec":
        return ".exec"
    return ".profdata" if profile_format(metadata) == "indexed" else ".profraw"
