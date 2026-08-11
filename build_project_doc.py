from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


OUT = Path("/Users/chengxu/Desktop/移动端研发自测验收平台_项目开发面试文档.docx")

BLUE = RGBColor(46, 116, 181)
DARK_BLUE = RGBColor(31, 77, 120)
INK = RGBColor(32, 32, 32)
MUTED = RGBColor(95, 104, 116)
FILL = "E8EEF5"
LIGHT = "F4F6F9"


def set_font(run, size=11, color=INK, bold=False, name="Calibri"):
    run.font.name = name
    run._element.rPr.rFonts.set(qn("w:ascii"), name)
    run._element.rPr.rFonts.set(qn("w:hAnsi"), name)
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    run.font.size = Pt(size)
    run.font.color.rgb = color
    run.bold = bold


def set_para(p, before=0, after=6, line=1.25):
    p.paragraph_format.space_before = Pt(before)
    p.paragraph_format.space_after = Pt(after)
    p.paragraph_format.line_spacing = line


def add_heading(doc, text, level=1):
    p = doc.add_paragraph()
    set_para(p, before=18 if level == 1 else 12, after=8 if level == 1 else 5)
    run = p.add_run(text)
    set_font(run, size=16 if level == 1 else 13, color=BLUE if level == 1 else DARK_BLUE, bold=True)
    return p


def add_body(doc, text, bold_prefix=None):
    p = doc.add_paragraph()
    set_para(p)
    if bold_prefix and text.startswith(bold_prefix):
        r = p.add_run(bold_prefix)
        set_font(r, bold=True)
        r = p.add_run(text[len(bold_prefix):])
        set_font(r)
    else:
        set_font(p.add_run(text))
    return p


def add_bullets(doc, items):
    for item in items:
        p = doc.add_paragraph(style=None)
        p.style = doc.styles["List Bullet"]
        set_para(p, after=4)
        set_font(p.add_run(item))


def shade_cell(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_cell_text(cell, text, bold=False, fill=None):
    cell.text = ""
    if fill:
        shade_cell(cell, fill)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    p = cell.paragraphs[0]
    set_para(p, after=2, line=1.15)
    set_font(p.add_run(text), size=10.5, bold=bold)


def add_table(doc, headers, rows, widths):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.autofit = False
    for i, h in enumerate(headers):
        set_cell_text(table.rows[0].cells[i], h, bold=True, fill=FILL)
        table.rows[0].cells[i].width = Inches(widths[i])
    for row in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row):
            set_cell_text(cells[i], value)
            cells[i].width = Inches(widths[i])
    doc.add_paragraph()
    return table


def add_code(doc, code, caption):
    p = doc.add_paragraph()
    set_para(p, before=4, after=2)
    set_font(p.add_run(caption), size=9.5, color=MUTED, bold=True)
    table = doc.add_table(rows=1, cols=1)
    table.style = "Table Grid"
    cell = table.cell(0, 0)
    shade_cell(cell, LIGHT)
    cell.text = ""
    p = cell.paragraphs[0]
    set_para(p, after=0, line=1.05)
    r = p.add_run(code)
    r.font.name = "Menlo"
    r._element.rPr.rFonts.set(qn("w:ascii"), "Menlo")
    r._element.rPr.rFonts.set(qn("w:hAnsi"), "Menlo")
    r.font.size = Pt(8.5)
    doc.add_paragraph()


def build():
    doc = Document()
    section = doc.sections[0]
    section.top_margin = Inches(0.75)
    section.bottom_margin = Inches(0.75)
    section.left_margin = Inches(0.85)
    section.right_margin = Inches(0.85)

    styles = doc.styles
    styles["Normal"].font.name = "Calibri"
    styles["Normal"]._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    styles["Normal"].font.size = Pt(11)

    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_para(title, after=4)
    set_font(title.add_run("移动端研发自测验收平台"), size=22, color=RGBColor(15, 50, 76), bold=True)
    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_para(sub, after=14)
    set_font(sub.add_run("项目开发与面试讲解文档｜FastAPI + ADB/HDC/simctl + pytest"), size=11, color=MUTED)

    add_table(
        doc,
        ["项目定位", "一句话解释"],
        [["公司内部效率工具", "把代码构建、安装到模拟器/设备、冒烟测试、截图和日志采集做成一键验收流水线。"]],
        [1.5, 5.0],
    )

    add_heading(doc, "1. 为什么做这个项目")
    add_body(doc, "真实团队里测试机/模拟器资源有限，研发改完代码后经常需要手动构建、找设备、安装包、点冒烟、查日志。这个项目把这些重复动作平台化，目标是提升研发自测和测试验收效率。")
    add_bullets(
        doc,
        [
            "解决设备占用不透明：页面展示 Android、iOS、HarmonyOS 设备状态和预约信息。",
            "解决重复操作耗时：平台封装截图、安装、日志采集、冒烟任务。",
            "解决改代码后验收割裂：新增一键流水线，从代码构建直接串到设备验收。",
        ],
    )

    add_heading(doc, "2. 项目整体架构")
    add_table(
        doc,
        ["层级", "核心文件", "作用"],
        [
            ["Web 控制台", "app/templates/index.html, app/static/app.js", "展示设备池、预约表单、安装包上传、一键验收流水线和任务记录。"],
            ["接口层", "app/main.py", "提供设备、预约、截图、安装、日志、冒烟和流水线 API。"],
            ["业务层", "app/device_manager.py", "编排设备管理、构建命令、产物查找、安装验收、报告生成。"],
            ["设备适配层", "app/adapters/*.py", "用 Adapter 模式封装 ADB、HDC、xcrun simctl，屏蔽不同系统差异。"],
            ["数据层", "data/state.json, data/pipelines", "保存预约状态、测试任务和流水线报告。"],
        ],
        [1.0, 2.05, 3.45],
    )
    add_body(doc, "面试表达：我把平台拆成接口层、业务编排层和设备适配层。这样新增设备类型时，只需要实现新的 Adapter，不需要改页面和主流程。", bold_prefix="面试表达：")

    add_heading(doc, "3. 核心开发流程")
    add_table(
        doc,
        ["步骤", "实现思路"],
        [
            ["1. 设备发现", "Android 调 adb devices，HarmonyOS 调 hdc list targets，iOS 模拟器调 xcrun simctl list devices。无真实设备时返回 mock 设备，保证项目可演示。"],
            ["2. 设备操作", "根据 device_id 前缀选择适配器，例如 android:xxx 走 AndroidAdapter，mock:xxx 走 MockAdapter。"],
            ["3. 一键流水线", "接收仓库路径、构建命令、产物匹配规则，执行构建后用 glob 找最新安装包。"],
            ["4. 安装验收", "定位产物后调用 install，再执行冒烟任务、截图和日志采集。"],
            ["5. 报告沉淀", "把每一步状态、产物路径、截图路径、日志路径写入 JSON，页面展示最近流水线记录。"],
        ],
        [0.9, 5.6],
    )

    add_heading(doc, "4. 关键代码怎么讲")
    add_code(
        doc,
        """def _adapter_for(self, device_id: str):
    platform = device_id.split(":", 1)[0]
    if platform == "mock":
        return self.mock_adapter
    for adapter in self.adapters:
        if adapter.platform == platform:
            return adapter
    raise ValueError("unsupported platform")""",
        "设备适配器选择：app/device_manager.py",
    )
    add_body(doc, "这段代码是多端统一的关键。页面不需要关心设备是 Android、iOS 还是鸿蒙，只传 device_id。后端根据前缀找到对应 Adapter，后续截图、安装、日志采集都走统一方法。")

    add_code(
        doc,
        """def run_pipeline(...):
    build_ok, build_output = self._run_build(build_command, repo)
    artifact = self._find_artifact(repo, artifact_pattern) if build_ok else None
    if artifact:
        install_message = self.install(device_id, artifact)
        smoke_job = self.run_smoke(device_id, package_name)
        screenshot_path = str(self.screenshot(device_id))
        log_path = str(self.collect_logs(device_id))""",
        "一键验收主流程：app/device_manager.py",
    )
    add_body(doc, "这段是项目最核心的业务编排：先构建代码，再找安装包，再安装到设备，最后做冒烟、截图和日志采集。它体现的是测试开发里的流程自动化能力。")

    add_heading(doc, "5. 一键验收如何操作")
    add_bullets(
        doc,
        [
            "启动服务：cd /Users/chengxu/Desktop/mobile-device-cloud-platform && .venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8010",
            "打开页面：http://127.0.0.1:8010",
            "默认 demo 可直接点击“一键构建并验收”。真实 Android 项目可填写 ./gradlew assembleDebug 和 app/build/outputs/apk/debug/*.apk。",
            "执行完成后，在“一键验收流水线”区域查看构建、产物、安装、冒烟、截图、日志每一步是否通过。",
        ],
    )

    add_heading(doc, "6. 面试时怎么介绍")
    add_body(doc, "可以用下面 60 秒版本：")
    add_body(
        doc,
        "我做的是一个移动端研发自测验收平台，场景是团队测试机和模拟器资源有限，研发改完代码后需要反复手动构建、安装、截图、查日志和冒烟验证。平台用 FastAPI 做后端，通过 Adapter 模式封装 ADB、HDC 和 xcrun simctl，统一接入 Android、HarmonyOS 和 iOS 模拟器。核心功能是一键验收流水线，用户在页面选择设备，填写代码仓库、构建命令和产物匹配规则，平台自动完成代码构建、安装到设备、冒烟测试、截图和日志采集，并生成每一步的结果记录。这个项目体现了我对移动端测试流程、自动化工具封装和测试开发平台化的理解。",
    )

    add_heading(doc, "7. 高频追问与回答")
    add_table(
        doc,
        ["问题", "回答要点"],
        [
            ["为什么用 Adapter 模式？", "不同系统设备控制命令不同，Adapter 可以把差异封装在各自文件里，主流程只调用 discover/screenshot/install/logs。"],
            ["没有真实设备怎么办？", "平台会自动返回 mock 设备，保证页面和流水线可演示；真实设备接入后优先展示真实设备。"],
            ["如何接真实 Android 项目？", "启动模拟器或连接手机，确认 adb devices 可见；填写仓库路径、./gradlew assembleDebug、APK 匹配路径和包名。"],
            ["项目最大亮点是什么？", "不是单点工具，而是把代码构建到设备验收串成闭环，接近公司研发自测和测试验收场景。"],
            ["后续如何扩展？", "可接 uiautomator2/Appium 做真实 UI 自动化，接 SQLite/MySQL 做多用户预约，接 WebSocket/WebRTC 做实时投屏。"],
        ],
        [1.75, 4.75],
    )

    add_heading(doc, "8. 简历写法")
    add_bullets(
        doc,
        [
            "移动端研发自测验收平台｜Python + FastAPI + ADB + HDC + simctl + pytest",
            "基于 FastAPI 搭建移动端研发自测验收平台，支持多端设备发现、预约占用、安装包上传、截图、日志采集和冒烟任务执行。",
            "使用 Adapter 模式封装 ADB、HDC、xcrun simctl，统一 Android、HarmonyOS、iOS 模拟器设备操作差异。",
            "设计代码构建与一键验收流水线，支持配置仓库路径、构建命令和产物匹配规则，自动完成构建、安装、冒烟、截图和日志采集。",
        ],
    )

    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_font(footer.add_run("移动端研发自测验收平台项目文档"), size=9, color=MUTED)
    doc.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()
