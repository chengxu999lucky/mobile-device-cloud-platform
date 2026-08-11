from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import Literal

Platform = Literal["android", "ios", "harmony", "mock"]
DeviceStatus = Literal["online", "offline", "reserved", "busy"]
JobStatus = Literal["passed", "failed", "running"]
PipelineStatus = Literal["passed", "failed", "running"]


@dataclass
class Device:
    id: str
    name: str
    platform: Platform
    os_version: str = "unknown"
    resolution: str = "unknown"
    battery: str = "unknown"
    status: DeviceStatus = "online"
    owner: str = ""
    purpose: str = ""
    reserved_until: str = ""
    source: str = "real"
    capabilities: list[str] = field(default_factory=list)


@dataclass
class Job:
    id: str
    device_id: str
    name: str
    status: JobStatus
    created_at: str
    steps: list[dict]
    report_path: str = ""
    summary: str = ""


@dataclass
class PipelineRun:
    id: str
    device_id: str
    repo_path: str
    build_command: str
    artifact_pattern: str
    status: PipelineStatus
    created_at: str
    steps: list[dict]
    artifact_path: str = ""
    screenshot_path: str = ""
    log_path: str = ""
    report_path: str = ""
    summary: str = ""


def now_text() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")
