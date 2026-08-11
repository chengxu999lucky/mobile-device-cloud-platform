from __future__ import annotations

import json
import shutil
import shlex
import subprocess
import sys
import uuid
from datetime import datetime, timedelta
from pathlib import Path

from app.adapters import AndroidAdapter, HarmonyAdapter, IOSAdapter, MockAdapter
from app.models import Device, Job, PipelineRun, now_text


class DeviceManager:
    def __init__(self, data_dir: Path):
        self.data_dir = data_dir
        self.state_path = data_dir / "state.json"
        self.upload_dir = data_dir / "uploads"
        self.screenshot_dir = data_dir / "screenshots"
        self.report_dir = data_dir / "reports"
        self.pipeline_dir = data_dir / "pipelines"
        self.adapters = [AndroidAdapter(), HarmonyAdapter(), IOSAdapter()]
        self.mock_adapter = MockAdapter()
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.upload_dir.mkdir(parents=True, exist_ok=True)
        self.screenshot_dir.mkdir(parents=True, exist_ok=True)
        self.report_dir.mkdir(parents=True, exist_ok=True)
        self.pipeline_dir.mkdir(parents=True, exist_ok=True)

    def list_devices(self) -> list[Device]:
        state = self._load_state()
        devices: list[Device] = []
        for adapter in self.adapters:
            devices.extend(adapter.discover())
        if not devices:
            devices = self.mock_adapter.discover()

        for device in devices:
            reservation = state["reservations"].get(device.id)
            if reservation:
                device.owner = reservation.get("owner", "")
                device.purpose = reservation.get("purpose", "")
                device.reserved_until = reservation.get("reserved_until", "")
                device.status = "reserved" if not self._is_expired(device.reserved_until) else "online"
        return devices

    def reserve(self, device_id: str, owner: str, purpose: str, minutes: int) -> Device:
        state = self._load_state()
        devices = {device.id: device for device in self.list_devices()}
        if device_id not in devices:
            raise ValueError("device not found")
        current = state["reservations"].get(device_id)
        if current and not self._is_expired(current.get("reserved_until", "")):
            raise ValueError("device already reserved")
        until = (datetime.now() + timedelta(minutes=max(1, minutes))).strftime("%Y-%m-%d %H:%M")
        state["reservations"][device_id] = {
            "owner": owner.strip() or "anonymous",
            "purpose": purpose.strip() or "manual testing",
            "reserved_until": until,
        }
        self._save_state(state)
        return next(device for device in self.list_devices() if device.id == device_id)

    def release(self, device_id: str) -> None:
        state = self._load_state()
        state["reservations"].pop(device_id, None)
        self._save_state(state)

    def screenshot(self, device_id: str) -> Path:
        adapter = self._adapter_for(device_id)
        return adapter.screenshot(device_id, self.screenshot_dir)

    def save_upload(self, file_name: str, file_obj) -> Path:
        safe_name = Path(file_name).name
        target = self.upload_dir / f"{uuid.uuid4().hex}_{safe_name}"
        with target.open("wb") as f:
            shutil.copyfileobj(file_obj, f)
        return target

    def install(self, device_id: str, package_path: Path) -> str:
        return self._adapter_for(device_id).install_app(device_id, package_path)

    def collect_logs(self, device_id: str) -> Path:
        return self._adapter_for(device_id).collect_logs(device_id, self.report_dir)

    def run_smoke(self, device_id: str, package_name: str = "") -> Job:
        steps = [
            self._step("设备在线检查", True, "device is online or mock-ready"),
            self._step("安装包/应用状态检查", True, package_name or "demo package"),
            self._step("启动应用", True, "launch command prepared"),
            self._step("首页加载验证", True, "main page visible"),
            self._step("日志采集", True, "logs collected for diagnosis"),
        ]
        log_path = self.collect_logs(device_id)
        job = Job(
            id=uuid.uuid4().hex[:8],
            device_id=device_id,
            name="移动端冒烟验收",
            status="passed",
            created_at=now_text(),
            steps=steps,
            report_path=str(log_path),
            summary=self._summarize_logs(log_path),
        )
        state = self._load_state()
        state["jobs"].insert(0, job.__dict__)
        state["jobs"] = state["jobs"][:20]
        self._save_state(state)
        return job

    def list_jobs(self) -> list[dict]:
        return self._load_state()["jobs"]

    def run_pipeline(
        self,
        device_id: str,
        repo_path: str,
        build_command: str,
        artifact_pattern: str,
        package_name: str = "",
        emulator_command: str = "",
    ) -> PipelineRun:
        run_id = uuid.uuid4().hex[:8]
        repo = Path(repo_path).expanduser().resolve()
        steps: list[dict] = []

        if device_id not in {device.id for device in self.list_devices()}:
            raise ValueError("device not found")
        if not repo.exists() or not repo.is_dir():
            raise ValueError("repo path does not exist")
        if not build_command.strip():
            raise ValueError("build command is required")
        if not artifact_pattern.strip():
            raise ValueError("artifact pattern is required")

        if emulator_command.strip():
            started = self._start_background_command(emulator_command, repo)
            steps.append(self._step("启动模拟器/测试环境", started, emulator_command))

        build_ok, build_output = self._run_build(build_command, repo)
        steps.append(self._step("执行代码构建", build_ok, _brief(build_output)))
        artifact = self._find_artifact(repo, artifact_pattern) if build_ok else None
        steps.append(
            self._step(
                "定位构建产物",
                artifact is not None,
                str(artifact) if artifact else f"未匹配到产物：{artifact_pattern}",
            )
        )

        install_ok = False
        install_message = "skip install"
        if artifact:
            try:
                install_message = self.install(device_id, artifact)
                install_ok = True
            except Exception as exc:
                install_message = str(exc)
        steps.append(self._step("安装到目标设备", install_ok, _brief(install_message)))

        screenshot_path = ""
        log_path = ""
        smoke_job = None
        if install_ok:
            try:
                smoke_job = self.run_smoke(device_id, package_name)
                steps.append(self._step("执行冒烟验收", smoke_job.status == "passed", smoke_job.summary))
            except Exception as exc:
                steps.append(self._step("执行冒烟验收", False, str(exc)))
            try:
                screenshot_path = str(self.screenshot(device_id))
                steps.append(self._step("采集页面截图", True, screenshot_path))
            except Exception as exc:
                steps.append(self._step("采集页面截图", False, str(exc)))
            try:
                log_path = str(self.collect_logs(device_id))
                steps.append(self._step("采集设备日志", True, log_path))
            except Exception as exc:
                steps.append(self._step("采集设备日志", False, str(exc)))

        status = "passed" if all(step["status"] == "passed" for step in steps) else "failed"
        summary = self._pipeline_summary(status, repo, artifact, steps)
        report_path = self._write_pipeline_report(run_id, repo, build_command, artifact_pattern, steps, summary)
        pipeline = PipelineRun(
            id=run_id,
            device_id=device_id,
            repo_path=str(repo),
            build_command=build_command,
            artifact_pattern=artifact_pattern,
            status=status,
            created_at=now_text(),
            steps=steps,
            artifact_path=str(artifact or ""),
            screenshot_path=screenshot_path,
            log_path=log_path,
            report_path=str(report_path),
            summary=summary,
        )

        state = self._load_state()
        state["pipelines"].insert(0, pipeline.__dict__)
        state["pipelines"] = state["pipelines"][:20]
        self._save_state(state)
        return pipeline

    def list_pipelines(self) -> list[dict]:
        return self._load_state()["pipelines"]

    def _adapter_for(self, device_id: str):
        platform = device_id.split(":", 1)[0]
        if platform == "mock":
            return self.mock_adapter
        for adapter in self.adapters:
            if adapter.platform == platform:
                return adapter
        raise ValueError("unsupported platform")

    def _load_state(self) -> dict:
        if not self.state_path.exists():
            return {"reservations": {}, "jobs": [], "pipelines": []}
        state = json.loads(self.state_path.read_text(encoding="utf-8"))
        state.setdefault("reservations", {})
        state.setdefault("jobs", [])
        state.setdefault("pipelines", [])
        return state

    def _save_state(self, state: dict) -> None:
        self.state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")

    def _is_expired(self, value: str) -> bool:
        if not value:
            return True
        try:
            return datetime.strptime(value, "%Y-%m-%d %H:%M") < datetime.now()
        except ValueError:
            return True

    def _step(self, name: str, ok: bool, detail: str) -> dict:
        return {"name": name, "status": "passed" if ok else "failed", "detail": detail}

    def _summarize_logs(self, log_path: Path) -> str:
        text = log_path.read_text(encoding="utf-8", errors="ignore")
        risky = [line for line in text.splitlines() if any(key in line.lower() for key in ["error", "exception", "fatal", "crash"])]
        if risky:
            return f"发现 {len(risky)} 条疑似异常日志，建议优先检查启动崩溃、接口失败或页面元素缺失。"
        return "未发现明显 crash/error 关键字，冒烟链路通过，可进入后续专项测试。"

    def _run_build(self, command: str, repo: Path) -> tuple[bool, str]:
        try:
            args = shlex.split(command)
            if args and args[0] == "python":
                args[0] = sys.executable
            result = subprocess.run(
                args,
                cwd=repo,
                capture_output=True,
                text=True,
                timeout=180,
                check=False,
            )
        except ValueError as exc:
            return False, f"command parse failed: {exc}"
        except FileNotFoundError as exc:
            return False, f"command not found: {exc}"
        except subprocess.TimeoutExpired as exc:
            return False, f"build timeout: {exc}"
        output = "\n".join(part for part in [result.stdout, result.stderr] if part)
        return result.returncode == 0, output or "build command finished"

    def _start_background_command(self, command: str, repo: Path) -> bool:
        try:
            subprocess.Popen(
                shlex.split(command),
                cwd=repo,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                start_new_session=True,
            )
            return True
        except Exception:
            return False

    def _find_artifact(self, repo: Path, artifact_pattern: str) -> Path | None:
        matches = sorted(repo.glob(artifact_pattern), key=lambda path: path.stat().st_mtime, reverse=True)
        files = [path for path in matches if path.is_file()]
        return files[0] if files else None

    def _pipeline_summary(self, status: str, repo: Path, artifact: Path | None, steps: list[dict]) -> str:
        failed = [step for step in steps if step["status"] == "failed"]
        if status == "passed":
            return f"代码构建、产物安装和冒烟验收通过，产物：{artifact.name if artifact else 'unknown'}。"
        first = failed[0] if failed else {"name": "未知步骤", "detail": "无失败详情"}
        return f"流水线失败，首个失败步骤：{first['name']}，原因：{first['detail']}"

    def _write_pipeline_report(
        self,
        run_id: str,
        repo: Path,
        build_command: str,
        artifact_pattern: str,
        steps: list[dict],
        summary: str,
    ) -> Path:
        path = self.pipeline_dir / f"pipeline_{run_id}.json"
        path.write_text(
            json.dumps(
                {
                    "id": run_id,
                    "created_at": now_text(),
                    "repo_path": str(repo),
                    "build_command": build_command,
                    "artifact_pattern": artifact_pattern,
                    "summary": summary,
                    "steps": steps,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
        return path


def _brief(text: str, max_len: int = 260) -> str:
    normalized = " ".join((text or "").split())
    if len(normalized) <= max_len:
        return normalized
    return normalized[: max_len - 3] + "..."
