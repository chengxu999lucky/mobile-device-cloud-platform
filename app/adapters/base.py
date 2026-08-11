from __future__ import annotations

import subprocess
from pathlib import Path

from app.models import Device


class DeviceAdapter:
    platform = "mock"

    def discover(self) -> list[Device]:
        return []

    def screenshot(self, device_id: str, output_dir: Path) -> Path:
        raise NotImplementedError

    def install_app(self, device_id: str, package_path: Path) -> str:
        raise NotImplementedError

    def collect_logs(self, device_id: str, output_dir: Path) -> Path:
        raise NotImplementedError


def run_cmd(args: list[str], timeout: int = 8) -> tuple[int, str, str]:
    try:
        proc = subprocess.run(
            args,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        return proc.returncode, proc.stdout.strip(), proc.stderr.strip()
    except FileNotFoundError:
        return 127, "", f"{args[0]} not found"
    except subprocess.TimeoutExpired:
        return 124, "", "command timeout"


def first_line(value: str, default: str = "unknown") -> str:
    line = (value or "").splitlines()
    return line[0].strip() if line and line[0].strip() else default

