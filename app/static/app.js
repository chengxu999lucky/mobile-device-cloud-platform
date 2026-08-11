let devices = [];
let selectedDeviceId = "";

const grid = document.querySelector("#deviceGrid");
const count = document.querySelector("#deviceCount");
const selected = document.querySelector("#selectedDevice");
const activity = document.querySelector("#activityList");
const preview = document.querySelector("#preview");
const jobs = document.querySelector("#jobs");
const pipelines = document.querySelector("#pipelines");

document.querySelector("#refreshBtn").addEventListener("click", loadDevices);
document.querySelector("#screenBtn").addEventListener("click", captureScreenshot);
document.querySelector("#logBtn").addEventListener("click", collectLogs);
document.querySelector("#releaseBtn").addEventListener("click", releaseDevice);
document.querySelector("#reserveForm").addEventListener("submit", reserveDevice);
document.querySelector("#installForm").addEventListener("submit", installPackage);
document.querySelector("#smokeForm").addEventListener("submit", runSmoke);
document.querySelector("#pipelineForm").addEventListener("submit", runPipeline);

function apiId(id) {
  return encodeURIComponent(id).replace("%3A", ":");
}

async function loadDevices() {
  devices = await fetch("/api/devices").then((r) => r.json());
  if (!selectedDeviceId && devices[0]) selectedDeviceId = devices[0].id;
  count.textContent = `${devices.length} 台`;
  renderDevices();
  renderSelected();
  loadJobs();
  loadPipelines();
}

function renderDevices() {
  grid.innerHTML = devices
    .map((device) => {
      const reserved = device.status === "reserved";
      return `
        <article class="device-card ${device.id === selectedDeviceId ? "active" : ""}" data-id="${device.id}">
          <div class="device-head">
            <div>
              <div class="device-name">${device.name}</div>
              <p>${device.id}</p>
            </div>
            <span class="platform ${device.platform}">${device.platform}</span>
          </div>
          <div class="meta">
            <span>系统：${device.os_version}</span>
            <span>电量：${device.battery}</span>
            <span>分辨率：${device.resolution}</span>
            <span>来源：${device.source}</span>
          </div>
          ${
            reserved
              ? `<div class="reserved">占用：${device.owner}，${device.purpose}，至 ${device.reserved_until}</div>`
              : ""
          }
        </article>`;
    })
    .join("");
  document.querySelectorAll(".device-card").forEach((card) => {
    card.addEventListener("click", () => {
      selectedDeviceId = card.dataset.id;
      renderDevices();
      renderSelected();
    });
  });
}

function renderSelected() {
  const device = devices.find((item) => item.id === selectedDeviceId);
  if (!device) {
    selected.innerHTML = "请选择一台设备";
    return;
  }
  selected.innerHTML = `
    <div class="device-name">${device.name}</div>
    <p>${device.platform} / ${device.os_version}</p>
    <p>能力：${device.capabilities.join("、")}</p>
  `;
}

async function reserveDevice(event) {
  event.preventDefault();
  if (!selectedDeviceId) return pushActivity("请先选择设备", true);
  const form = new FormData(event.target);
  const res = await fetch(`/api/devices/${apiId(selectedDeviceId)}/reserve`, { method: "POST", body: form });
  if (!res.ok) return pushActivity(await errorText(res), true);
  pushActivity("设备预约成功");
  await loadDevices();
}

async function releaseDevice() {
  if (!selectedDeviceId) return pushActivity("请先选择设备", true);
  await fetch(`/api/devices/${apiId(selectedDeviceId)}/release`, { method: "POST" });
  pushActivity("设备已释放");
  await loadDevices();
}

async function captureScreenshot() {
  if (!selectedDeviceId) return pushActivity("请先选择设备", true);
  const res = await fetch(`/api/devices/${apiId(selectedDeviceId)}/screenshot`, { method: "POST" });
  if (!res.ok) return pushActivity(await errorText(res), true);
  const payload = await res.json();
  preview.innerHTML = `<img src="${payload.url}?t=${Date.now()}" alt="device screenshot" />`;
  pushActivity(`截图已生成：${payload.file}`);
}

async function collectLogs() {
  if (!selectedDeviceId) return pushActivity("请先选择设备", true);
  const res = await fetch(`/api/devices/${apiId(selectedDeviceId)}/logs`, { method: "POST" });
  if (!res.ok) return pushActivity(await errorText(res), true);
  const payload = await res.json();
  pushActivity(`日志已采集：${payload.file}`);
}

async function installPackage(event) {
  event.preventDefault();
  if (!selectedDeviceId) return pushActivity("请先选择设备", true);
  const form = new FormData(event.target);
  if (!form.get("package") || !form.get("package").name) return pushActivity("请选择安装包", true);
  const res = await fetch(`/api/devices/${apiId(selectedDeviceId)}/install`, { method: "POST", body: form });
  if (!res.ok) return pushActivity(await errorText(res), true);
  const payload = await res.json();
  pushActivity(payload.message);
}

async function runSmoke(event) {
  event.preventDefault();
  if (!selectedDeviceId) return pushActivity("请先选择设备", true);
  const form = new FormData(event.target);
  form.append("device_id", selectedDeviceId);
  const res = await fetch("/api/jobs/smoke", { method: "POST", body: form });
  if (!res.ok) return pushActivity(await errorText(res), true);
  const job = await res.json();
  pushActivity(`冒烟任务完成：${job.status}`);
  await loadJobs();
}

async function runPipeline(event) {
  event.preventDefault();
  if (!selectedDeviceId) return pushActivity("请先选择设备", true);
  const form = new FormData(event.target);
  form.append("device_id", selectedDeviceId);
  pushActivity("一键验收流水线已启动");
  const res = await fetch("/api/pipelines/run", { method: "POST", body: form });
  if (!res.ok) return pushActivity(await errorText(res), true);
  const pipeline = await res.json();
  pushActivity(`流水线完成：${pipeline.status}`);
  await loadDevices();
  await loadJobs();
  await loadPipelines();
}

async function loadJobs() {
  const data = await fetch("/api/jobs").then((r) => r.json());
  jobs.innerHTML =
    data
      .map(
        (job) => `
      <article class="job">
        <strong>${job.name} <span class="status">${job.status}</span></strong>
        <span>${job.created_at} / ${job.device_id}</span>
        <span>${job.summary}</span>
      </article>`
      )
      .join("") || "暂无测试任务";
}

async function loadPipelines() {
  const data = await fetch("/api/pipelines").then((r) => r.json());
  pipelines.innerHTML =
    data
      .map(
        (item) => `
      <article class="job">
        <strong>流水线 ${item.id} <span class="${item.status === "passed" ? "status" : "error"}">${item.status}</span></strong>
        <span>${item.created_at} / ${item.device_id}</span>
        <span>${item.summary}</span>
        <div class="step-list">
          ${item.steps
            .map(
              (step) => `
            <div class="step">
              <strong>${step.name}</strong>
              <span class="${step.status === "passed" ? "status" : "error"}">${step.status}</span>
            </div>`
            )
            .join("")}
        </div>
      </article>`
      )
      .join("") || "暂无一键验收记录";
}

function pushActivity(message, isError = false) {
  const item = document.createElement("div");
  item.className = `activity-item ${isError ? "error" : ""}`;
  item.textContent = `${new Date().toLocaleTimeString()}  ${message}`;
  activity.prepend(item);
}

async function errorText(res) {
  try {
    const payload = await res.json();
    return payload.detail || "操作失败";
  } catch {
    return "操作失败";
  }
}

loadDevices();
