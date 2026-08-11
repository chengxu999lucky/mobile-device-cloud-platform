from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from app.device_manager import DeviceManager

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

app = FastAPI(title="移动端研发自测验收平台", version="0.2.0")
app.mount("/static", StaticFiles(directory=BASE_DIR / "app" / "static"), name="static")
app.mount("/artifacts", StaticFiles(directory=DATA_DIR), name="artifacts")
templates = Jinja2Templates(directory=BASE_DIR / "app" / "templates")
manager = DeviceManager(DATA_DIR)


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/api/devices")
def devices():
    return [device.__dict__ for device in manager.list_devices()]


@app.post("/api/devices/{device_id:path}/reserve")
def reserve(device_id: str, owner: str = Form(...), purpose: str = Form(""), minutes: int = Form(60)):
    try:
        return manager.reserve(device_id, owner, purpose, minutes).__dict__
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@app.post("/api/devices/{device_id:path}/release")
def release(device_id: str):
    manager.release(device_id)
    return {"ok": True}


@app.post("/api/devices/{device_id:path}/screenshot")
def screenshot(device_id: str):
    try:
        path = manager.screenshot(device_id)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return {"url": f"/artifacts/screenshots/{path.name}", "file": path.name}


@app.post("/api/devices/{device_id:path}/install")
def install(device_id: str, package: UploadFile = File(...)):
    saved = manager.save_upload(package.filename or "package.bin", package.file)
    try:
        message = manager.install(device_id, saved)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return {"ok": True, "message": message, "package": saved.name}


@app.post("/api/devices/{device_id:path}/logs")
def logs(device_id: str):
    try:
        path = manager.collect_logs(device_id)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    return {"url": f"/artifacts/reports/{path.name}", "file": path.name}


@app.post("/api/jobs/smoke")
def smoke(device_id: str = Form(...), package_name: str = Form("")):
    try:
        return manager.run_smoke(device_id, package_name).__dict__
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/api/jobs")
def jobs():
    return manager.list_jobs()


@app.post("/api/pipelines/run")
def run_pipeline(
    device_id: str = Form(...),
    repo_path: str = Form(...),
    build_command: str = Form(...),
    artifact_pattern: str = Form(...),
    package_name: str = Form(""),
    emulator_command: str = Form(""),
):
    try:
        return manager.run_pipeline(
            device_id=device_id,
            repo_path=repo_path,
            build_command=build_command,
            artifact_pattern=artifact_pattern,
            package_name=package_name,
            emulator_command=emulator_command,
        ).__dict__
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc


@app.get("/api/pipelines")
def pipelines():
    return manager.list_pipelines()


@app.get("/download/{path:path}")
def download(path: str):
    target = DATA_DIR / path
    if not target.exists() or not target.is_file():
        raise HTTPException(status_code=404, detail="file not found")
    return FileResponse(target)
