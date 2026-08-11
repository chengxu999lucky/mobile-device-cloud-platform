from pathlib import Path

from app.device_manager import DeviceManager


def test_mock_devices_are_available_without_real_devices(tmp_path: Path):
    manager = DeviceManager(tmp_path)
    manager.adapters = []
    devices = manager.list_devices()
    assert {device.platform for device in devices} == {"android", "ios", "harmony"}


def test_reserve_and_release_device(tmp_path: Path):
    manager = DeviceManager(tmp_path)
    manager.adapters = []
    device_id = manager.list_devices()[0].id
    reserved = manager.reserve(device_id, "tester", "smoke", 30)
    assert reserved.status == "reserved"
    assert reserved.owner == "tester"

    manager.release(device_id)
    released = next(device for device in manager.list_devices() if device.id == device_id)
    assert released.status == "online"


def test_smoke_job_generates_summary(tmp_path: Path):
    manager = DeviceManager(tmp_path)
    manager.adapters = []
    device_id = manager.list_devices()[0].id
    job = manager.run_smoke(device_id, "com.demo.app")
    assert job.status == "passed"
    assert "冒烟链路通过" in job.summary


def test_pipeline_builds_installs_and_records_report(tmp_path: Path):
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "build.py").write_text(
        "from pathlib import Path\n"
        "Path('dist').mkdir(exist_ok=True)\n"
        "Path('dist/app-debug.apk').write_text('demo apk', encoding='utf-8')\n",
        encoding="utf-8",
    )

    manager = DeviceManager(tmp_path / "state")
    manager.adapters = []
    device_id = manager.list_devices()[0].id
    pipeline = manager.run_pipeline(
        device_id=device_id,
        repo_path=str(repo),
        build_command="python build.py",
        artifact_pattern="dist/*.apk",
        package_name="com.demo.app",
    )

    assert pipeline.status == "passed"
    assert pipeline.artifact_path.endswith("app-debug.apk")
    assert Path(pipeline.report_path).exists()
    assert manager.list_pipelines()[0]["id"] == pipeline.id
