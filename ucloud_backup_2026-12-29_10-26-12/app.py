from collections import Counter

from nicegui import ui

import core_functionality as core




INK = "#1B2A41"
TEAL = "#0F766E"
GREEN = "#2F7D4F"
AMBER = "#B7791F"
RED = "#B42318"

HEAD = f"""
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=IBM+Plex+Sans:wght@400;500;600&display=swap" rel="stylesheet">
<style>
  body {{ font-family: 'IBM Plex Sans', system-ui, -apple-system, 'Segoe UI', sans-serif;
          background: #F3F5F8; color: {INK}; }}
  .num {{ font-variant-numeric: tabular-nums; }}
  .app-header {{ background: {INK}; padding: 12px 28px; }}
  .app-title {{ font-size: 18px; font-weight: 600; letter-spacing: .1px; }}
  .app-sub {{ font-size: 13px; opacity: .72; }}
  .container {{ max-width: 1440px; margin: 0 auto; padding: 8px 12px 40px; width: 100%; }}
  .app-shell {{ display: flex; gap: 24px; align-items: flex-start; }}
  .side {{ width: 380px; flex: none; position: sticky; top: 76px; display: flex; flex-direction: column; gap: 16px; }}
  .main {{ flex: 1; min-width: 0; display: flex; flex-direction: column; gap: 16px; }}
  .panel {{ background: #fff; border: 1px solid #D9DEE7; border-radius: 6px; box-shadow: none; }}
  .pad {{ padding: 18px 20px; }}
  .h2 {{ font-size: 18px; font-weight: 600; }}
  .h3 {{ font-size: 15px; font-weight: 600; margin-bottom: 4px; }}
  .step {{ font-size: 15px; font-weight: 600; margin-bottom: 6px; }}
  .muted {{ color: #5B6B82; font-size: 13px; }}
  .small {{ font-size: 12px; }}
  .summary-text {{ font-size: 15px; line-height: 1.6; max-width: 78ch; white-space: pre-wrap; }}
  .finding {{ background: #fff; border: 1px solid #D9DEE7; border-radius: 6px; box-shadow: none; padding: 0; gap: 0; }}
  .finding.s-flag {{ border-left: 4px solid {RED}; }}
  .finding.s-ready {{ border-left: 4px solid #8A97AB; }}
  .finding.s-approved {{ border-left: 4px solid {GREEN}; }}
  .finding.s-corrected {{ border-left: 4px solid {TEAL}; }}
  .finding-head {{ display: grid; grid-template-columns: minmax(170px,1.2fr) minmax(130px,1fr) minmax(130px,1fr) 150px 24px;
                   gap: 16px; align-items: center; padding: 12px 16px; cursor: pointer; width: 100%; }}
  .finding-head:hover {{ background: #F8F9FB; }}
  .f-label {{ font-weight: 500; }}
  .f-value {{ font-weight: 600; font-size: 16px; }}
  .f-empty {{ color: #8A97AB; font-weight: 400; }}
  .chev {{ transition: transform .15s ease; color: #5B6B82; }}
  .chev.rot {{ transform: rotate(180deg); }}
  .detail {{ padding: 4px 20px 18px 20px; border-top: 1px solid #E8ECF2; width: 100%; gap: 14px; }}
  .field-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); gap: 10px 20px; width: 100%; }}
  .field-k {{ font-size: 12px; color: #5B6B82; }}
  .field-v {{ font-size: 14px; font-weight: 500; }}
  .quote {{ border-left: 3px solid {INK}; padding: 2px 0 2px 14px; font-size: 14px; line-height: 1.55; max-width: 85ch; }}
  .flag-line {{ color: {RED}; font-size: 14px; }}
  .passage {{ background: #F8F9FB; border: 1px solid #E8ECF2; border-radius: 4px; padding: 10px 12px;
              font-size: 13px; line-height: 1.5; white-space: pre-wrap; width: 100%; }}
  .ai-note {{ font-size: 12px; color: #5B6B82; max-width: 90ch; }}
  @media (max-width: 1000px) {{
    .app-shell {{ flex-direction: column; }}
    .side {{ width: 100%; position: static; }}
    .finding-head {{ grid-template-columns: 1fr auto 24px; }}
    .f-context {{ display: none; }}
  }}
</style>
"""


STATUS_TEXT = {
    "flag": ("For review", "negative"),
    "ready": ("Ready for approval", "blue-grey"),
    "corrected": ("Edited", "secondary"),
    "approved": ("Approved", "positive"),
}
STATUS_ORDER = {"flag": 0, "ready": 1, "corrected": 2, "approved": 3}

state: dict = {"pdf_path": None, "report": None, "filter": "all", "open": set()}


def status_of(f: core.Finding) -> str:
    if f.review == "approved":
        return "approved"
    if f.review == "corrected":
        return "corrected"
    return "flag" if f.status == "flag" else "ready"


def context_text(ex: core.Extraction) -> str:
    parts = [ex.period, ex.currency, ex.unit]
    return ", ".join(str(p) for p in parts if p)


@ui.page("/")
def index():
    ui.colors(primary=INK, secondary=TEAL, positive=GREEN, negative=RED, warning=AMBER)
    ui.add_head_html(HEAD)


    with ui.header().classes("app-header items-center justify-between").props("elevated=false"):
        with ui.column().classes("gap-0"):
            ui.label("Report Analyzer").classes("app-title")
            ui.label("Key financial figures from annual reports").classes("app-sub")
        header_file = ui.label("").classes("app-sub")

    with ui.element("div").classes("container"):
        with ui.element("div").classes("app-shell"):
            side = ui.element("div").classes("side")
            main = ui.element("div").classes("main")


    with main:
        empty_state = ui.element("div").classes("panel pad")
        with empty_state:
            ui.label("No analysis yet").classes("h2")
            ui.label(
                "Upload an annual report as PDF, choose the parameters to extract, and start the analysis. "
                "Each finding has a quote and page number so you can check it against the report."
            ).classes("muted").style("max-width: 70ch")

        results = ui.column().classes("w-full gap-4")
        results.set_visibility(False)
        with results:
            summary_box = ui.column().classes("w-full")
            with ui.row().classes("w-full items-center justify-between"):
                filter_toggle = ui.toggle(
                    {"all": "All", "review": "For review", "done": "Handled"}, value="all"
                ).props("no-caps unelevated toggle-color=primary color=white text-color=primary")
                export_button = ui.button("Export to Excel", icon="download").props("outline no-caps")
            list_box = ui.column().classes("w-full gap-2")
            ui.label(
                "The results are generated by an AI model and are only a draft. "
                "An analyst must check every value against the source before use."
            ).classes("ai-note")


    def refresh() -> None:
        if state["report"] is None:
            results.set_visibility(False)
            empty_state.set_visibility(True)
            return
        empty_state.set_visibility(False)
        results.set_visibility(True)
        header_file.set_text(state["report"].file_name)
        render_summary()
        render_list()

    def render_summary() -> None:
        report: core.Report = state["report"]
        counts = Counter(status_of(f) for f in report.findings)
        total = len(report.findings)
        handled = counts["approved"] + counts["corrected"]
        summary_box.clear()
        with summary_box:
            with ui.element("div").classes("panel pad w-full"):
                with ui.row().classes("items-baseline justify-between w-full"):
                    ui.label(report.file_name).classes("h2")
                    ui.label(f"{report.n_pages} pages").classes("muted")
                ui.linear_progress(
                    value=handled / total if total else 0, show_value=False
                ).props("rounded size=8px color=positive track-color=grey-3").classes("q-mt-sm")
                ui.label(
                    f"{handled} of {total} findings handled. {counts['flag']} for review, "
                    f"{counts['ready']} ready for approval."
                ).classes("muted num q-mt-xs")
                ui.separator().classes("q-my-md")
                ui.label("Summary").classes("h3")
                ui.label(report.summary).classes("summary-text")
                ui.label(
                    "The summary only uses unflagged findings. Findings for review are excluded."
                ).classes("muted small q-mt-sm")

    def render_list() -> None:
        report: core.Report = state["report"]
        flt = state["filter"]
        findings = sorted(report.findings, key=lambda f: (STATUS_ORDER[status_of(f)], f.label))
        if flt == "review":
            findings = [f for f in findings if status_of(f) in ("flag", "ready")]
        elif flt == "done":
            findings = [f for f in findings if status_of(f) in ("approved", "corrected")]
        list_box.clear()
        with list_box:
            if not findings:
                ui.label("No findings in this view.").classes("muted q-pa-md")
            for f in findings:
                render_finding(f)

    def render_finding(f: core.Finding) -> None:
        ex = f.extraction
        status = status_of(f)
        text, color = STATUS_TEXT[status]
        value = f.corrected_value or ex.value_text
        is_open = f.key in state["open"]

        with ui.element("div").classes(f"finding s-{status} w-full"):

            with ui.element("div").classes("finding-head") as head:
                ui.label(f.label).classes("f-label")
                if value:
                    ui.label(value).classes("f-value num")
                else:
                    ui.label("Not found").classes("f-value f-empty")
                ui.label(context_text(ex) or "").classes("muted num f-context")
                ui.badge(text).props(f"color={color} outline" if status == "ready" else f"color={color}")
                chevron = ui.icon("expand_more").classes("chev rot" if is_open else "chev")


            detail = ui.element("div").classes("detail")
            detail.set_visibility(is_open)
            with detail:
                for reason in f.flag_reasons:
                    with ui.row().classes("items-center gap-2 flag-line"):
                        ui.icon("error_outline", size="18px")
                        ui.label(reason)

                fields = {
                    "Period": ex.period, "Currency": ex.currency, "Unit": ex.unit,
                    "Source": f"Page {ex.page}" if ex.page else None,
                    "Normalized": (
                        f"{f.normalized_value:,.2f} {f.normalized_unit or ''}".strip()
                        if f.normalized_value is not None else None
                    ),
                    "Category": f.classification.subcategory.replace("_", " "),
                }
                with ui.element("div").classes("field-grid"):
                    for k, v in fields.items():
                        if v not in (None, ""):
                            with ui.column().classes("gap-0"):
                                ui.label(k).classes("field-k")
                                ui.label(str(v)).classes("field-v num")

                if ex.evidence_quote:
                    with ui.column().classes("gap-1"):
                        ui.label(f"Quote from the report, page {ex.page}").classes("field-k")
                        ui.label(f"“{ex.evidence_quote}”").classes("quote")

                with ui.expansion(f"All retrieved passages ({len(f.passages)})").props("dense").classes("w-full"):
                    for p in f.passages:
                        ui.label(f"Page {p['page']}").classes("field-k q-mt-sm")
                        ui.label(p["text"]).classes("passage")
                    if ex.reasoning:
                        ui.label("Model reasoning").classes("field-k q-mt-md")
                        ui.label(ex.reasoning).classes("muted")

                ui.separator()
                with ui.row().classes("items-end w-full gap-3"):
                    field = ui.input("Value", value=value or "").props("outlined dense").classes("grow").style(
                        "min-width: 220px; max-width: 360px"
                    )

                    def approve(finding=f) -> None:
                        finding.review = "approved"
                        core.save_report(state["report"])
                        refresh()

                    def correct(finding=f, inp=field) -> None:
                        finding.corrected_value = (inp.value or "").strip() or None
                        finding.review = "corrected"
                        core.save_report(state["report"])
                        refresh()

                    def reset(finding=f) -> None:
                        finding.review = "pending"
                        finding.corrected_value = None
                        core.save_report(state["report"])
                        refresh()

                    ui.button("Approve", icon="check", on_click=approve).props("unelevated no-caps color=positive")
                    ui.button("Save correction", icon="edit", on_click=correct).props("outline no-caps color=primary")
                    if f.review != "pending":
                        ui.button("Reset", on_click=reset).props("flat no-caps color=grey-8")

            def toggle(key=f.key, box=detail, chev=chevron) -> None:
                if key in state["open"]:
                    state["open"].discard(key)
                    box.set_visibility(False)
                    chev.classes(remove="rot")
                else:
                    state["open"].add(key)
                    box.set_visibility(True)
                    chev.classes("rot")

            head.on("click", toggle)

    def on_filter(e) -> None:
        state["filter"] = e.value
        if state["report"] is not None:
            render_list()

    filter_toggle.on_value_change(on_filter)

    def export() -> None:
        report = state["report"]
        if report is None:
            return
        data = core.export_csv(report)
        name = f"{report.file_name.rsplit('.', 1)[0]}_analysis.csv"
        try:
            ui.download.content(data, name, "text/csv")
        except AttributeError:
            ui.download(data, name)

    export_button.on_click(export)


    with side:
        with ui.element("div").classes("panel pad"):
            ui.label("Report").classes("step")
            file_label = ui.label("No file selected").classes("muted q-mb-sm")

            def open_saved() -> None:
                saved = core.load_report(state["pdf_path"].name)
                if saved:
                    state["report"] = saved
                    state["open"] = set()
                    refresh()

            saved_button = ui.button("Open saved analysis", icon="history", on_click=open_saved).props(
                "flat no-caps dense color=primary"
            )
            saved_button.set_visibility(False)

            async def handle_upload(e) -> None:

                if hasattr(e, "file"):
                    data = await e.file.read()
                    name = e.file.name
                else:
                    data = e.content.read()
                    name = e.name
                path = core.UPLOAD_DIR / name
                path.write_bytes(data)
                state["pdf_path"] = path
                file_label.set_text(f"{name} ({len(data) / 1_000_000:.1f} MB)")
                saved_button.set_visibility(core.load_report(name) is not None)
                ui.notify("Report uploaded", type="positive")

            ui.upload(
                on_upload=handle_upload, auto_upload=True, max_files=1, label="Drop a PDF here or click to choose"
            ).props("accept=.pdf flat bordered").classes("w-full")

        with ui.element("div").classes("panel pad"):
            ui.label("Parameters").classes("step")
            counter = ui.label("").classes("muted num q-mb-sm")
            boxes: dict[str, ui.checkbox] = {}

            def update_counter() -> None:
                n = sum(1 for cb in boxes.values() if cb.value)
                counter.set_text(f"{n} of {len(boxes)} selected")

            def set_keys(keys, value: bool) -> None:
                for k in keys:
                    boxes[k].set_value(value)
                update_counter()

            def keys_in_group(group: str) -> list[str]:
                return [k for k, v in core.PARAMETERS.items() if v["group"] == group]

            with ui.row().classes("gap-1 q-mb-sm"):
                ui.button("Select all", on_click=lambda: set_keys(
                    list(boxes), True)).props(
                    "outline dense no-caps size=sm")
                ui.button("Clear", on_click=lambda: set_keys(list(boxes), False)).props(
                    "flat dense no-caps size=sm color=grey-8")

            for group, group_label in core.GROUP_LABELS.items():
                keys = keys_in_group(group)
                with ui.expansion(group_label, value=group in ("income",)).props("dense").classes("w-full"):
                    with ui.row().classes("gap-1"):
                        ui.button("Select all", on_click=lambda ks=keys: set_keys(ks, True)).props(
                            "flat dense no-caps size=sm color=primary")
                        ui.button("Clear", on_click=lambda ks=keys: set_keys(ks, False)).props(
                            "flat dense no-caps size=sm color=grey-8")
                    for k in keys:
                        boxes[k] = ui.checkbox(
                            core.PARAMETERS[k]["label"], value=k in core.DEFAULT_SELECTED, on_change=update_counter
                        ).props("dense").classes("w-full")
            update_counter()

            question_input = ui.input(
                "Your own question (optional)", placeholder="E.g.: What drove the change in revenue?"
            ).props("outlined dense").classes("w-full q-mt-md")

        with ui.element("div").classes("panel pad"):
            run_button = ui.button("Analyze report", icon="analytics").props("unelevated no-caps color=primary").classes(
                "w-full"
            )
            progress = ui.linear_progress(show_value=False).props("indeterminate rounded").classes("q-mt-sm")
            progress.set_visibility(False)
            status_label = ui.label("").classes("muted q-mt-xs")

    async def run_analysis() -> None:
        if state["pdf_path"] is None:
            ui.notify("Upload a PDF report first", type="warning")
            return
        run_button.disable()
        progress.set_visibility(True)
        try:
            state["report"] = await core.analyze_report(
                state["pdf_path"],
                [k for k, cb in boxes.items() if cb.value],
                question_input.value or "",
                on_progress=status_label.set_text,
            )
            state["open"] = set()
            status_label.set_text("Analysis complete.")
            refresh()
        except Exception as err:
            status_label.set_text("")
            ui.notify(
                f"Analysis failed: {err}. Check the API key and that the PDF contains selectable text.",
                type="negative", multi_line=True, timeout=10000,
            )
        finally:
            progress.set_visibility(False)
            run_button.enable()

    run_button.on_click(run_analysis)


ui.run(host="0.0.0.0", port=8081, root_path="/proxy/8081", title="Report Analyzer")