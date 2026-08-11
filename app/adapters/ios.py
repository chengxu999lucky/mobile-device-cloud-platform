from __future__ import annotations

import json
from pathlib import Path

from app.adapters.base import DeviceAdapter, run_cmd
from app.models import Device


class IOSAdapter(DeviceAdapter):
    platform = "ios"

    def discover(self) -> list[Device]:
        devices: list[Device] = []
        code, out, _ = run_cmd(["xcrun", "simctl", "list", "devices", "booted", "-j"])
        if code != 0 or not out:
            return devices
        try:
            payload = json.loads(out)
        except json.JSONDecodeError:
            return devices

        for runtime, items in payload.get("devices", {}).items():
            os_version = runtime.split(".")[-1].replace("-", ".")
            for item in items:
                udid = item.get("udid")
                if not udid:
                    continue
                devices.append(
                    Device(
                        id=f"ios:{udid}",
                        name=item.get("name", "iOS Simulator"),
                        platform="ios",
                        os_version=os_version,
                        resolution="simulator",
                        battery="simulator",
                        capabilities=["screenshot", "install", "simctl"],
                    )
                )
        return devices

    def screenshot(self, device_id: str, output_dir: Path) -> Path:
        udid = _udid(device_id)
        output_dir.mkdir(parents=True, exist_ok=True)
        target = output_dir / f"{udid}_screen.png"
        code, _, err = run_cmd(["xcrun", "simctl", "io", udid, "screenshot", str(target)], timeout=10)
        if code != 0:
            raise RuntimeError(err or "iOS simulator screenshot failed")
        return target

    def install_app(self, device_id: str, package_path: Path) -> str:
        udid = _udid(device_id)
        code, out, err = run_cmd(["xcrun", "simctl", "install", udid, str(package_path)], timeout=90)
        if code != 0:
            raise RuntimeError(err or out or "install failed")
        return out or "install success"

    def collect_logs(self, device_id: str, output_dir: Path) -> Path:
        udid = _udid(device_id)
        output_dir.mkdir(parents=True, exist_ok=True)
        target = output_dir / f"{udid}_systemlog.txt"
        code, out, err = run_cmd(["xcrun", "simctl", "spawn", udid, "log", "show", "--last", "5m", "--style", "compact"], timeout=15)
        target.write_text(out or err or "no iOS simulator log output", encoding="utf-8")
        return target


def _udid(device_id: str) -> str:
    return device_id.split(":", 1)[1]

