from __future__ import annotations

from pathlib import Path

from app.adapters.base import DeviceAdapter, first_line, run_cmd
from app.models import Device


class AndroidAdapter(DeviceAdapter):
    platform = "android"

    def discover(self) -> list[Device]:
        code, out, _ = run_cmd(["adb", "devices", "-l"])
        if code != 0:
            return []

        devices: list[Device] = []
        for line in out.splitlines()[1:]:
            line = line.strip()
            if not line or "\tdevice" not in line:
                continue
            serial = line.split()[0]
            devices.append(
                Device(
                    id=f"android:{serial}",
                    name=self._get_prop(serial, "ro.product.model"),
                    platform="android",
                    os_version=self._get_prop(serial, "ro.build.version.release"),
                    resolution=self._screen_size(serial),
                    battery=self._battery(serial),
                    capabilities=["screenshot", "install", "logcat", "smoke"],
                )
            )
        return devices

    def screenshot(self, device_id: str, output_dir: Path) -> Path:
        serial = _serial(device_id)
        output_dir.mkdir(parents=True, exist_ok=True)
        remote = "/sdcard/cloud_screen.png"
        target = output_dir / f"{serial}_screen.png"
        run_cmd(["adb", "-s", serial, "shell", "screencap", "-p", remote], timeout=10)
        code, _, err = run_cmd(["adb", "-s", serial, "pull", remote, str(target)], timeout=10)
        if code != 0:
            raise RuntimeError(err or "failed to pull screenshot")
        return target

    def install_app(self, device_id: str, package_path: Path) -> str:
        serial = _serial(device_id)
        code, out, err = run_cmd(["adb", "-s", serial, "install", "-r", str(package_path)], timeout=90)
        if code != 0:
            raise RuntimeError(err or out or "install failed")
        return out or "install success"

    def collect_logs(self, device_id: str, output_dir: Path) -> Path:
        serial = _serial(device_id)
        output_dir.mkdir(parents=True, exist_ok=True)
        target = output_dir / f"{serial}_logcat.txt"
        code, out, err = run_cmd(["adb", "-s", serial, "logcat", "-d", "-t", "300"], timeout=10)
        target.write_text(out or err or "no logcat output", encoding="utf-8")
        return target

    def _get_prop(self, serial: str, prop: str) -> str:
        _, out, _ = run_cmd(["adb", "-s", serial, "shell", "getprop", prop])
        return first_line(out)

    def _screen_size(self, serial: str) -> str:
        _, out, _ = run_cmd(["adb", "-s", serial, "shell", "wm", "size"])
        return first_line(out.replace("Physical size:", "").strip())

    def _battery(self, serial: str) -> str:
        _, out, _ = run_cmd(["adb", "-s", serial, "shell", "dumpsys", "battery"])
        for line in out.splitlines():
            if "level:" in line:
                return f"{line.split(':', 1)[1].strip()}%"
        return "unknown"


def _serial(device_id: str) -> str:
    return device_id.split(":", 1)[1]

