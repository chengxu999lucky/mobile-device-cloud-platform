from __future__ import annotations

from pathlib import Path

from app.adapters.base import DeviceAdapter, first_line, run_cmd
from app.models import Device


class HarmonyAdapter(DeviceAdapter):
    platform = "harmony"

    def discover(self) -> list[Device]:
        code, out, _ = run_cmd(["hdc", "list", "targets"])
        if code != 0:
            return []

        devices: list[Device] = []
        for line in out.splitlines():
            serial = line.strip()
            if not serial or "[Empty]" in serial:
                continue
            devices.append(
                Device(
                    id=f"harmony:{serial}",
                    name="HarmonyOS Device",
                    platform="harmony",
                    os_version=self._shell(serial, "param get const.ohos.apiversion"),
                    resolution="unknown",
                    battery="unknown",
                    capabilities=["screenshot", "install", "hilog"],
                )
            )
        return devices

    def screenshot(self, device_id: str, output_dir: Path) -> Path:
        serial = _serial(device_id)
        output_dir.mkdir(parents=True, exist_ok=True)
        target = output_dir / f"{serial}_screen.jpeg"
        code, _, err = run_cmd(["hdc", "-t", serial, "shell", "snapshot_display", "-f", "/data/local/tmp/cloud_screen.jpeg"], timeout=10)
        if code != 0:
            raise RuntimeError(err or "Harmony screenshot command failed")
        code, _, err = run_cmd(["hdc", "-t", serial, "file", "recv", "/data/local/tmp/cloud_screen.jpeg", str(target)], timeout=10)
        if code != 0:
            raise RuntimeError(err or "Harmony screenshot pull failed")
        return target

    def install_app(self, device_id: str, package_path: Path) -> str:
        serial = _serial(device_id)
        code, out, err = run_cmd(["hdc", "-t", serial, "install", str(package_path)], timeout=90)
        if code != 0:
            raise RuntimeError(err or out or "install failed")
        return out or "install success"

    def collect_logs(self, device_id: str, output_dir: Path) -> Path:
        serial = _serial(device_id)
        output_dir.mkdir(parents=True, exist_ok=True)
        target = output_dir / f"{serial}_hilog.txt"
        code, out, err = run_cmd(["hdc", "-t", serial, "hilog", "-r"], timeout=10)
        target.write_text(out or err or "no hilog output", encoding="utf-8")
        return target

    def _shell(self, serial: str, command: str) -> str:
        _, out, _ = run_cmd(["hdc", "-t", serial, "shell", command])
        return first_line(out)


def _serial(device_id: str) -> str:
    return device_id.split(":", 1)[1]

