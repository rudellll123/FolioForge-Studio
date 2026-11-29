
"""FolioForge Agent Engineering Studio — artifact-backed Streamlit workspace."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import zipfile
import tempfile
import time
from pathlib import Path
from datetime import datetime
from typing import Any

import streamlit as st


ROOT = Path(__file__).resolve().parent
RUN_ROOTS = [
    ROOT / "runs",
    ROOT / "local-runs",
    ROOT / "ui-runs",
    ROOT / "archive" / "local-runs",
]

NAV = [
    "Command Center",
    "Agent Builder",
    "Intake Studio",
    "Pipeline Monitor",
    "Agent Workspace",
    "Evaluation Lab",
    "Judge & Optimizer",
    "Evidence Explorer",
    "Audit & Regression",
    "Output Inspector",
    "Logs & Monitoring",
    "Export & Deployment",
]

ICON = {
    "Command Center": "◈",
    "Agent Builder": "＋",
    "Intake Studio": "⌘",
    "Pipeline Monitor": "◉",
    "Agent Workspace": "◇",
    "Evaluation Lab": "▤",
    "Judge & Optimizer": "⚖",
    "Evidence Explorer": "⌖",
    "Audit & Regression": "⛨",
    "Output Inspector": "▣",
    "Logs & Monitoring": "≋",
    "Export & Deployment": "⇩",
}


st.set_page_config(
    page_title="FolioForge · Agent Engineering Studio",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """<style>
:root{
    --bg:#0B0B0E;
    --surface:#101015;
    --card:#16161D;
    --raised:#1C1C25;
    --red:#E11D48;
    --red2:#FB3C5B;
    --txt:#F8FAFC;
    --muted:#A1A1AA;
    --dim:#71717A;
    --border:#292932;
    --green:#22C55E;
    --amber:#F59E0B;
    --err:#EF4444
}
[data-testid="stAppViewContainer"]{
    background:var(--bg);
    color:var(--txt)
}
[data-testid="stHeader"]{
    background:rgba(11,11,14,.94)
}
[data-testid="stSidebar"]{
    background:var(--surface);
    border-right:1px solid var(--border)
}
[data-testid="stSidebar"] *{
    color:var(--txt)
}
.block-container{
    padding-top:1.3rem;
    max-width:1600px
}
h1,h2,h3{
    letter-spacing:-.035em
}
h1{
    font-size:2rem!important
}
h2{
    font-size:1.4rem!important
}
h3{
    font-size:1.08rem!important
}
[data-testid="stMetric"]{
    background:var(--card);
    border:1px solid var(--border);
    padding:15px 18px;
    border-radius:12px
}
[data-testid="stMetricLabel"]{
    color:var(--muted)
}
[data-testid="stMetricValue"]{
    color:var(--txt)
}
[data-testid="stVerticalBlockBorderWrapper"]>div{
    background:var(--card);
    border-color:var(--border);
    border-radius:12px
}
.stButton>button{
    border-radius:8px;
    border:1px solid var(--border);
    background:var(--raised);
    color:var(--txt);
    transition:all .15s ease
}
.stButton>button:hover{
    border-color:var(--red);
    color:#fff
}
.stButton>button[kind="primary"]{
    background:var(--red);
    border-color:var(--red);
    color:white
}
.stButton>button[kind="primary"]:hover{
    background:var(--red2)
}
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea,
[data-testid="stSelectbox"] div[data-baseweb="select"]{
    background:var(--surface)
}
hr{
    border-color:var(--border)
}
.ff-muted{
    color:var(--muted);
    font-size:.88rem
}
.ff-chip{
    display:inline-block;
    padding:4px 9px;
    border:1px solid var(--border);
    border-radius:7px;
    color:var(--muted);
    font-size:.78rem;
    margin-right:6px
}
.ff-red{
    color:var(--red2)
}
[data-testid="stCode"]{
    border:1px solid var(--border)
}
[data-testid="stExpander"]{
    border:1px solid var(--border);
    border-radius:10px
}
[data-testid="stDataFrame"]{
    border:1px solid var(--border);
    border-radius:10px
}
.stTabs [data-baseweb="tab"]{
    padding-top:10px;
    padding-bottom:10px
}
</style>""",
    unsafe_allow_html=True,
)


# ============================================================
# UTILITIES
# ============================================================

def read_text(path: Path, limit: int | None = None) -> str:
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
        return text if limit is None else text[:limit]
    except Exception as exc:
        return f"Unable to read file: {exc}"


def read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        return {"_read_error": str(exc)}


def is_run(p: Path) -> bool:
    return p.is_dir() and any(
        (p / n).exists()
        for n in (
            "agent.json",
            "requirements.json",
            "manifest.json",
            "report.md",
        )
    )


def runs() -> list[Path]:
    found = []

    for root in RUN_ROOTS:
        if root.exists():
            try:
                found += [p for p in root.iterdir() if is_run(p)]
            except OSError:
                pass

    uniq = {str(p.resolve()): p for p in found}

    return sorted(
        uniq.values(),
        key=lambda p: p.stat().st_mtime if p.exists() else 0,
        reverse=True,
    )


def run_label(p: Path):
    return f"{p.name} · {p.parent.name}"


def choose_run():
    available = runs()

    if not available:
        return None

    labels = [run_label(p) for p in available]
    current = st.session_state.get("selected_run")

    default = labels.index(current) if current in labels else 0

    choice = st.selectbox(
        "Selected build",
        labels,
        index=default,
        key="run_picker",
    )

    selected = available[labels.index(choice)]
    st.session_state.selected_run = choice

    return selected


def artifact_files(folder: Path):
    if not folder or not folder.exists():
        return []

    items = []

    try:
        for p in folder.rglob("*"):
            if (
                p.is_file()
                and not any(
                    part in {".venv", "__pycache__", "node_modules"}
                    for part in p.parts
                )
            ):
                items.append(p)
    except OSError:
        pass

    return sorted(
        items,
        key=lambda p: str(p.relative_to(folder)).lower(),
    )


def fmt_bytes(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024


def metric(label, value, help=None):
    st.metric(label, value, help=help)


def header(title, sub=None):
    st.title(title)

    if sub:
        st.markdown(
            f'<div class="ff-muted">{sub}</div>',
            unsafe_allow_html=True,
        )


def status(text, kind="info"):
    getattr(st, kind, st.info)(text)


def nav_to(target):
    st.session_state["page"] = target


def safe_path(root: Path, candidate: Path):
    try:
        candidate.resolve().relative_to(root.resolve())
        return True
    except Exception:
        return False


VIEW_COUNTER = 0


def file_viewer(path: Path, *, label=None):
    global VIEW_COUNTER

    VIEW_COUNTER += 1
    scope = f"viewer_{VIEW_COUNTER}_{str(path)}"

    if not path or not path.is_file():
        st.warning("File unavailable.")
        return

    raw = read_text(path)
    ext = path.suffix.lower()
    meta = path.stat()

    c1, c2, c3 = st.columns([2, 1, 1])

    c1.caption(str(path))
    c2.caption(fmt_bytes(meta.st_size))
    c3.caption(
        datetime.fromtimestamp(meta.st_mtime).strftime("%Y-%m-%d %H:%M")
    )

    st.download_button(
        "Download original",
        data=path.read_bytes(),
        file_name=path.name,
        key=f"download_{scope}",
    )

    if ext in {".md", ".markdown"}:
        tab1, tab2 = st.tabs(["Rendered", "Raw"])

        with tab1:
            st.markdown(raw)

        with tab2:
            st.text_area(
                "Raw source",
                raw,
                height=450,
                key=f"raw_{scope}",
            )

    elif ext in {".json", ".jsonl"}:
        tab1, tab2 = st.tabs(["Structured", "Raw"])

        with tab1:
            try:
                data = json.loads(raw)
                st.json(data, expanded=2)
            except Exception:
                st.error("Invalid JSON. Showing raw contents.")
                st.code(raw)

        with tab2:
            st.text_area(
                "Raw source",
                raw,
                height=450,
                key=f"raw_{scope}",
            )

    else:
        st.code(raw, language="text", wrap_lines=True)

    search = st.text_input(
        "Search within this file",
        key=f"search_{scope}",
    )

    if search:
        hits = [
            (i, line)
            for i, line in enumerate(raw.splitlines(), 1)
            if search.casefold() in line.casefold()
        ]

        st.caption(f"{len(hits)} matching line(s)")

        for i, line in hits[:500]:
            st.text(f"{i}: {line}")

        if len(hits) > 500:
            st.info(
                "Showing first 500 matches; "
                "original file remains downloadable and fully viewable."
            )


def cases_table(data):
    if not isinstance(data, list):
        st.info("This artifact is not a list of cases.")
        return

    rows = []

    for r in data:
        if not isinstance(r, dict):
            continue

        judgment = (
            r.get("judgment", {})
            if isinstance(r.get("judgment"), dict)
            else {}
        )

        reply = (
            r.get("reply", {})
            if isinstance(r.get("reply"), dict)
            else {}
        )

        rows.append(
            {
                "ID": r.get("id", "—"),
                "Category": r.get(
                    "kind",
                    judgment.get("category", "—"),
                ),
                "Question": r.get("question", "—"),
                "Pass": judgment.get(
                    "passed",
                    r.get("passed", "—"),
                ),
                "Action": reply.get("action", "—"),
                "Explanation": judgment.get("reason", "—"),
            }
        )

    if rows:
        st.dataframe(
            rows,
            use_container_width=True,
            hide_index=True,
        )


def run_summary(folder: Path):
    manifest = (
        read_json(folder / "manifest.json")
        if (folder / "manifest.json").exists()
        else {}
    )

    score = (
        read_json(folder / "scorecards.json")
        if (folder / "scorecards.json").exists()
        else {}
    )

    dev = score.get("development", []) if isinstance(score, dict) else []
    audit = score.get("audit", {}) if isinstance(score, dict) else {}

    dev_pass = (
        dev[-1].get("passed")
        if dev and isinstance(dev[-1], dict)
        else None
    )

    dev_total = (
        dev[-1].get("total")
        if dev and isinstance(dev[-1], dict)
        else None
    )

    aud_pass = audit.get("passed") if isinstance(audit, dict) else None
    aud_total = audit.get("total") if isinstance(audit, dict) else None

    return manifest, score, dev_pass, dev_total, aud_pass, aud_total


# ============================================================
# NAVIGATION
# ============================================================

with st.sidebar:
    st.markdown(
        "<div style='font-size:1.15rem;font-weight:750;"
        "letter-spacing:-.04em'>◈ "
        "<span style='color:#FB3C5B'>FolioForge</span></div>"
        "<div class='ff-muted'>Agent Engineering Studio</div>",
        unsafe_allow_html=True,
    )

    st.markdown(
        "<div style='height:12px'></div>"
        "<span class='ff-chip'>LOCAL WORKSPACE</span>"
        "<span class='ff-chip'>STUDIO</span>",
        unsafe_allow_html=True,
    )

    page = st.radio(
        "Workspace",
        NAV,
        format_func=lambda n: f"{ICON[n]}  {n}",
        label_visibility="collapsed",
        key="page",
    )

    st.divider()
    st.caption("ENVIRONMENT")

    st.markdown(
        "<span style='color:#22C55E'>●</span> Local · CLI",
        unsafe_allow_html=True,
    )

    st.caption("Backend: FolioForge Python")
    st.caption(f"Python {sys.version.split()[0]}")
    st.caption("Build data: local artifacts")
    st.caption("Studio UI · 1.0")


# Topbar

col_title, col_run, col_profile = st.columns([2.1, 2.1, 1.3])

with col_title:
    st.markdown(f"**{ICON[page]} {page}**")

with col_run:
    top_run = choose_run()

with col_profile:
    profile_info = (
        read_json(top_run / "manifest.json")
        if top_run and (top_run / "manifest.json").exists()
        else {}
    )

    st.caption("PROFILE")

    st.markdown(
        f"{profile_info.get('profile', '—') if isinstance(profile_info, dict) else '—'}"
    )

st.divider()


# ============================================================
# COMMAND CENTER
# ============================================================

if page == "Command Center":

    header(
        "Build. Evaluate. Ship Agents.",
        "An engineering workspace for reliable, evidence-grounded AI agents.",
    )

    all_runs = runs()
    selected = top_run

    if selected:

        manifest, score, dp, dt, ap, at = run_summary(selected)

        total_builds = len(all_runs)

        profile = (
            manifest.get("profile", "unknown")
            if isinstance(manifest, dict)
            else "unknown"
        )

        c = st.columns(5)

        c[0].metric("Build artifacts", total_builds)
        c[1].metric("Selected build", selected.name)
        c[2].metric("Execution profile", profile)

        c[3].metric(
            "Development",
            f"{dp}/{dt}" if dp is not None and dt else "Not recorded",
        )

        c[4].metric(
            "Sealed audit",
            f"{ap}/{at}" if ap is not None and at else "Not recorded",
        )

        st.markdown("### Latest selected run")

        a, b, c, d = st.columns([1.5, 1, 1, 1])

        a.markdown(f"**{selected.name}**\n\n{selected}")

        b.metric(
            "Modified",
            datetime.fromtimestamp(
                selected.stat().st_mtime
            ).strftime("%Y-%m-%d %H:%M"),
        )

        c.metric("Profile", profile)
        d.metric("Files", len(artifact_files(selected)))

        report = selected / "report.md"

        if report.exists():
            with st.expander("Build report", expanded=True):
                st.markdown(read_text(report))

        development = (
            score.get("development", [])
            if isinstance(score, dict)
            else []
        )

        if development:
            st.markdown("### Development rounds")

            try:
                st.line_chart(
                    {
                        "Passed cases": [
                            r.get("passed", 0)
                            for r in development
                        ],
                        "Total cases": [
                            r.get("total", 0)
                            for r in development
                        ],
                    }
                )
            except Exception:
                st.write(development)

        st.markdown("### Recent runs")

        run_rows = []

        for p in all_runs[:12]:

            m, s, dpass, dtotal, apass, atotal = run_summary(p)

            run_rows.append(
                {
                    "Run": p.name,
                    "Location": str(p.parent.relative_to(ROOT)),
                    "Profile": (
                        m.get("profile", "—")
                        if isinstance(m, dict)
                        else "—"
                    ),
                    "Dev": (
                        f"{dpass}/{dtotal}"
                        if dpass is not None and dtotal
                        else "—"
                    ),
                    "Audit": (
                        f"{apass}/{atotal}"
                        if apass is not None and atotal
                        else "—"
                    ),
                    "Artifacts": len(artifact_files(p)),
                }
            )

        if run_rows:
            st.dataframe(
                run_rows,
                use_container_width=True,
                hide_index=True,
            )

    else:
        st.info(
            "No build artifacts were found. "
            "Use Agent Builder to create an actual build."
        )

    st.markdown("### Factory pipeline")

    st.markdown(
        "<div class='ff-muted'>Stages are shown as a conceptual workflow. "
        "No live stage state is inferred from this screen.</div>",
        unsafe_allow_html=True,
    )

    st.code(
        "Intake  →  Requirements  →  Evidence Guard  →  Synthesis  →  "
        "Test Construction  →  Evaluation  →  Optimization  →  Audit  →  Ship",
        language="text",
    )

    st.markdown("### Quick actions")

    q1, q2, q3 = st.columns(3)

    with q1:
        if st.button(
            "＋ Configure a build",
            type="primary",
            use_container_width=True,
            on_click=nav_to,
            args=("Agent Builder",),
        ):
            st.rerun()

    with q2:
        if st.button(
            "▣ Inspect selected artifacts",
            use_container_width=True,
            on_click=nav_to,
            args=("Output Inspector",),
        ):
            st.rerun()

    with q3:
        if st.button(
            "⌖ Explore evidence",
            use_container_width=True,
            on_click=nav_to,
            args=("Evidence Explorer",),
        ):
            st.rerun()


# ============================================================
# AGENT BUILDER
# ============================================================

elif page == "Agent Builder":

    header(
        "Agent Builder",
        "Configure and execute the existing FolioForge factory. "
        "No build is run until you confirm.",
    )

    with st.form("builder_form"):

        left, right = st.columns([1.3, 1])

        with left:

            st.markdown("#### Project configuration")

            brief = st.text_input(
                "Brief file",
                str(ROOT / "demos" / "loom" / "brief.txt"),
            )

            docs = st.text_input(
                "Knowledge corpus directory",
                str(ROOT / "demos" / "loom" / "docs"),
            )

            out = st.text_input(
                "New output directory",
                str(
                    ROOT
                    / "ui-runs"
                    / f"build-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
                ),
            )

            st.markdown("#### Model configuration")

            execution_profile = st.selectbox(
                "Execution profile",
                ["reference", "ollama"],
            )

            model_name = st.text_input(
                "Model",
                "qwen2.5:3b",
                disabled=execution_profile == "reference",
            )

            judge_name = st.text_input(
                "Judge model",
                "gemma3:4b",
                disabled=execution_profile == "reference",
            )

        with right:

            st.markdown("#### Evaluation & execution budgets")

            max_calls = st.number_input(
                "Model-call budget",
                1,
                10000,
                100,
                disabled=execution_profile == "reference",
            )

            max_tokens = st.number_input(
                "Estimated token budget",
                1000,
                10000000,
                120000,
                step=1000,
                disabled=execution_profile == "reference",
            )

            max_seconds = st.number_input(
                "Inference time budget (seconds)",
                30,
                86400,
                600,
                step=30,
                disabled=execution_profile == "reference",
            )

            interview = st.checkbox("Interactive intake interview", False)
            checkpoints = st.checkbox("Human approval checkpoints", False)

            st.caption(
                "Supported CLI flags only. Additional permissions/contracts "
                "are not editable here unless the backend exposes them."
            )

        st.markdown("#### Validation")

        st.caption(
            "Input paths and output-directory freshness are checked before execution."
        )

        confirm = st.checkbox(
            "I understand this runs the existing backend "
            "and may consume local model resources."
        )

        submitted = st.form_submit_button(
            "BUILD AGENT",
            type="primary",
            use_container_width=True,
        )

    if submitted:

        bp = Path(brief).expanduser()
        dp = Path(docs).expanduser()
        op = Path(out).expanduser()

        problems = []

        if not bp.is_file():
            problems.append("Brief file does not exist or is not a file.")

        if not dp.is_dir():
            problems.append(
                "Corpus directory does not exist or is not a directory."
            )

        if op.exists():
            problems.append(
                "Output directory already exists. Choose a new path; "
                "existing runs are never overwritten."
            )

        if not confirm:
            problems.append("Confirm execution before running.")

        if execution_profile == "ollama" and (
            not model_name.strip() or not judge_name.strip()
        ):
            problems.append(
                "Model and judge names are required for Ollama profile."
            )

        if problems:

            for problem in problems:
                st.error(problem)

        else:

            cmd = [
                sys.executable,
                "-m",
                "folio",
                "build",
                "--brief",
                str(bp),
                "--docs",
                str(dp),
                "--out",
                str(op),
                "--profile",
                execution_profile,
                "--model",
                model_name,
                "--judge-model",
                judge_name,
                "--max-model-calls",
                str(int(max_calls)),
                "--max-estimated-tokens",
                str(int(max_tokens)),
                "--max-seconds",
                str(int(max_seconds)),
            ]

            if interview:
                cmd.append("--interview")

            if checkpoints:
                cmd.append("--checkpoint")

            st.session_state.last_build = None

            with st.status(
                "Executing FolioForge CLI…",
                expanded=True,
            ) as box:

                st.code(" ".join(cmd), language="powershell")

                try:

                    result = subprocess.run(
                        cmd,
                        cwd=ROOT,
                        text=True,
                        capture_output=True,
                        timeout=None,
                    )

                    payload = {
                        "command": cmd,
                        "returncode": result.returncode,
                        "stdout": result.stdout,
                        "stderr": result.stderr,
                        "output": str(op),
                        "timestamp": time.time(),
                    }

                    st.session_state.last_build = payload

                    if (
                        result.returncode == 0
                        and op.is_dir()
                        and (op / "agent.json").exists()
                    ):

                        box.update(
                            label="Build process completed; required artifacts found",
                            state="complete",
                        )

                    else:

                        box.update(
                            label="Build failed or incomplete; "
                            "inspect captured output/artifacts",
                            state="error",
                        )

                except Exception as exc:

                    payload = {
                        "command": cmd,
                        "returncode": None,
                        "stdout": "",
                        "stderr": str(exc),
                        "output": str(op),
                        "timestamp": time.time(),
                    }

                    st.session_state.last_build = payload

                    box.update(
                        label="Build execution error",
                        state="error",
                    )

            st.session_state.selected_run = (
                run_label(op) if op.exists() else None
            )

    lb = st.session_state.get("last_build")

    if lb:

        st.markdown("### Last build execution")

        st.markdown(
            f"**Return code:** {lb.get('returncode')} · "
            f"**Output:** {lb.get('output')}"
        )

        with st.expander("Actual command", expanded=False):
            st.code(" ".join(lb.get("command", [])))

        tabs = st.tabs(["stdout", "stderr", "Artifacts"])

        with tabs[0]:
            st.text_area(
                "stdout",
                lb.get("stdout", ""),
                height=250,
            )

        with tabs[1]:
            st.text_area(
                "stderr",
                lb.get("stderr", ""),
                height=250,
            )

        with tabs[2]:

            op = Path(lb.get("output", ""))
            found = artifact_files(op)

            if found:
                st.write(
                    [str(f.relative_to(op)) for f in found]
                )
            else:
                st.warning(
                    "No output files were found in the selected directory."
                )


# ============================================================
# INTAKE STUDIO
# ============================================================

elif page == "Intake Studio":

    header(
        "Intake Studio",
        "Inspect original briefs, ingested facts and generated requirements "
        "without inventing extraction results.",
    )

    run = top_run

    if run:

        reqp = run / "requirements.json"
        agentp = run / "agent.json"

        brief_source = None

        manifest = (
            read_json(run / "manifest.json")
            if (run / "manifest.json").exists()
            else {}
        )

        if isinstance(manifest, dict):

            inputs = manifest.get("inputs", {})

            brief_source = (
                inputs.get("brief")
                if isinstance(inputs, dict)
                else None
            )

        col1, col2 = st.columns(2)

        with col1:

            st.markdown("#### Recorded requirements")

            if reqp.exists():
                st.json(read_json(reqp), expanded=2)
            else:
                st.info("requirements.json unavailable in this run.")

        with col2:

            st.markdown("#### Brief reference")

            if brief_source and Path(brief_source).exists():
                file_viewer(Path(brief_source))
            else:
                st.caption(
                    "Original brief path not available in manifest "
                    "or no longer accessible."
                )

        st.markdown("#### Agent requirement contract")

        if agentp.exists():

            agent = read_json(agentp)

            st.json(
                agent.get("requirements", {}),
                expanded=2,
            )

        cov = (
            read_json(reqp).get("coverage", [])
            if reqp.exists()
            else []
        )

        if isinstance(cov, list):

            st.markdown("#### Coverage / evidence gaps")

            # FIX: Avoid Streamlit magic rendering of conditional expressions.
            if cov:

                st.dataframe(
                    cov,
                    use_container_width=True,
                    hide_index=True,
                )

            else:

                st.caption("No coverage records available.")

    else:

        st.info(
            "Select a run from the top bar or build an agent first."
        )


# ============================================================
# PIPELINE MONITOR
# ============================================================

elif page == "Pipeline Monitor":

    header(
        "Pipeline Monitor",
        "Recorded run lifecycle and outputs. "
        "Historical artifacts are not presented as live telemetry.",
    )

    run = top_run

    if run:

        manifest = (
            read_json(run / "manifest.json")
            if (run / "manifest.json").exists()
            else {}
        )

        report = (
            read_text(run / "report.md")
            if (run / "report.md").exists()
            else ""
        )

        stage_map = [
            ("Intake", "requirements.json"),
            ("Requirement extraction", "requirements.json"),
            ("Evidence guard", "requirements.json"),
            ("Agent synthesis", "agent.json"),
            ("Test construction", "evals.json"),
            ("Evaluation", "round-0.json"),
            ("Optimization", "iterations.json"),
            ("Audit", "audit.json"),
            ("Ship", "agent.json"),
        ]

        cols = st.columns(3)

        for i, (stage, artifact) in enumerate(stage_map):

            exists = (run / artifact).exists()
            state = "Artifact recorded" if exists else "Artifact unavailable"

            with cols[i % 3]:

                st.markdown(f"**{stage}**")

                st.markdown(
                    f"<span style='color:"
                    f"{'#22C55E' if exists else '#71717A'}'>●</span> "
                    f"{state}",
                    unsafe_allow_html=True,
                )

                if exists:

                    with st.expander(f"Inspect {stage}"):
                        file_viewer(run / artifact)

        st.markdown("#### Run report")

        st.markdown(report if report else "Report unavailable.")

        st.caption(
            "Stage labels indicate artifact availability, "
            "not timestamped live execution. Detailed stage telemetry "
            "is not implemented in the backend."
        )

    else:

        st.info("Select a build to inspect.")


# ============================================================
# AGENT WORKSPACE
# ============================================================

elif page == "Agent Workspace":

    header(
        "Agent Workspace",
        "Inspect the selected agent definition and interact "
        "with the existing runner.",
    )

    run = top_run

    if run and (run / "agent.json").exists():

        agent = read_json(run / "agent.json")

        st.markdown("#### Agent definition")

        tabs = st.tabs(
            ["Overview", "Prompt", "Tools & retrieval", "Raw JSON"]
        )

        with tabs[0]:

            st.json(
                {
                    "version": agent.get("version"),
                    "profile": agent.get("profile"),
                    "model": agent.get("model"),
                    "judge_model": agent.get("judge_model"),
                    "requirements": agent.get("requirements"),
                    "output_contract": agent.get("output_contract"),
                },
                expanded=2,
            )

        with tabs[1]:

            st.text_area(
                "System instructions",
                agent.get("system_prompt", ""),
                height=400,
            )

        with tabs[2]:

            st.json(
                {
                    "tools": agent.get("tools"),
                    "chunking": agent.get("chunking"),
                    "retrieval": agent.get("retrieval"),
                },
                expanded=3,
            )

        with tabs[3]:

            st.json(agent, expanded=2)

        st.markdown("#### Runner playground")

        question = st.text_area(
            "Question to this agent",
            placeholder="Ask a question within the agent's defined scope…",
            key="playground_question",
        )

        if st.button(
            "Run agent",
            type="primary",
            disabled=not question.strip(),
        ):

            cmd = [
                sys.executable,
                "-m",
                "folio",
                "chat",
                "--agent",
                str(run / "agent.json"),
                "--question",
                question,
                "--json",
            ]

            with st.spinner("Calling actual FolioForge runner…"):

                try:

                    res = subprocess.run(
                        cmd,
                        cwd=ROOT,
                        text=True,
                        capture_output=True,
                        timeout=180,
                    )

                    st.session_state.runner_result = {
                        "cmd": cmd,
                        "rc": res.returncode,
                        "stdout": res.stdout,
                        "stderr": res.stderr,
                        "question": question,
                    }

                except Exception as exc:

                    st.session_state.runner_result = {
                        "cmd": cmd,
                        "rc": None,
                        "stdout": "",
                        "stderr": str(exc),
                        "question": question,
                    }

        rr = st.session_state.get("runner_result")

        if rr:

            st.caption(f"Return code: {rr['rc']}")

            try:
                st.json(json.loads(rr["stdout"]))
            except Exception:
                st.code(rr["stdout"])

            if rr.get("stderr"):
                st.error(rr["stderr"])

            with st.expander("Command and response trace"):
                st.code(" ".join(rr["cmd"]))
                st.text(rr["stdout"])

    else:

        st.warning("Selected run does not contain agent.json.")


# ============================================================
# EVALUATION LAB
# ============================================================

elif page == "Evaluation Lab":

    header(
        "Evaluation Lab",
        "Explore actual development evaluation records. "
        "Interpret scores within their documented limits.",
    )

    run = top_run

    if run:

        eval_path = run / "evals.json"
        round_path = run / "round-0.json"
        score_path = run / "scorecards.json"

        cases = (
            read_json(round_path)
            if round_path.exists()
            else (
                read_json(eval_path)
                if eval_path.exists()
                else []
            )
        )

        score = (
            read_json(score_path)
            if score_path.exists()
            else {}
        )

        devrounds = (
            score.get("development", [])
            if isinstance(score, dict)
            else []
        )

        latest = devrounds[-1] if devrounds else {}

        metrics = st.columns(4)

        metrics[0].metric(
            "Cases in displayed round",
            len(cases) if isinstance(cases, list) else 0,
        )

        metrics[1].metric(
            "Pass",
            latest.get("passed", "Not recorded"),
        )

        metrics[2].metric(
            "Total",
            latest.get("total", "Not recorded"),
        )

        metrics[3].metric(
            "Rounds",
            len(devrounds),
        )

        if isinstance(cases, list):

            filter_status = st.selectbox(
                "Filter cases",
                ["All", "Passed", "Failed"],
            )

            rows = []

            for c in cases:

                j = (
                    c.get("judgment", {})
                    if isinstance(c, dict)
                    else {}
                )

                passed = j.get("passed")

                if filter_status == "Passed" and passed is not True:
                    continue

                if filter_status == "Failed" and passed is not False:
                    continue

                rows.append(c)

            cases_table(rows)

            case_ids = [
                str(c.get("id"))
                for c in rows
                if isinstance(c, dict)
            ]

            if case_ids:

                sel = st.selectbox(
                    "Inspect test case",
                    case_ids,
                )

                chosen = next(
                    c for c in rows
                    if str(c.get("id")) == sel
                )

                st.json(chosen, expanded=3)

        with st.expander("Scorecards and round history"):
            st.json(score, expanded=3)

        with st.expander("Raw evaluation artifact"):

            if eval_path.exists():
                file_viewer(eval_path)

    else:

        st.info("Select a run first.")


# ============================================================
# JUDGE & OPTIMIZER
# ============================================================

elif page == "Judge & Optimizer":

    header(
        "Judge & Optimizer",
        "Review recorded iteration decisions, patch descriptions "
        "and evaluation outcomes.",
    )

    run = top_run

    if run:

        it = (
            read_json(run / "iterations.json")
            if (run / "iterations.json").exists()
            else []
        )

        rounds = [
            p for p in run.glob("round-*.json")
        ]

        c1, c2 = st.columns(2)

        c1.metric(
            "Recorded optimizer iterations",
            len(it) if isinstance(it, list) else 0,
        )

        c2.metric("Round artifacts", len(rounds))

        if isinstance(it, list) and it:

            for idx, row in enumerate(it):

                with st.expander(
                    f"Iteration {row.get('round', idx)} · "
                    f"{'Accepted' if row.get('accepted') else 'Rejected'}",
                    expanded=idx == len(it) - 1,
                ):

                    st.json(row, expanded=3)

        else:

            st.info(
                "No optimizer iterations recorded for this run. "
                "This may mean no development failures were present "
                "or no iteration artifact was produced."
            )

        st.markdown("#### Round artifacts")

        for rp in sorted(rounds):

            with st.expander(rp.name):
                file_viewer(rp)

        initial = run / "initial-agent.json"
        final = run / "agent.json"

        if initial.exists() and final.exists():

            st.markdown("#### Baseline / selected agent")

            a, b = st.columns(2)

            with a:
                st.caption("Baseline")
                st.json(read_json(initial), expanded=False)

            with b:
                st.caption("Selected")
                st.json(read_json(final), expanded=False)

    else:

        st.info("Select a build first.")


# ============================================================
# EVIDENCE EXPLORER
# ============================================================

elif page == "Evidence Explorer":

    header(
        "Evidence Explorer",
        "Inspect the source snapshot embedded in the selected agent definition.",
    )

    run = top_run

    if run and (run / "agent.json").exists():

        agent = read_json(run / "agent.json")

        corpus = (
            agent.get("corpus", [])
            if isinstance(agent, dict)
            else []
        )

        st.metric(
            "Embedded source facts",
            len(corpus) if isinstance(corpus, list) else 0,
        )

        if isinstance(corpus, list) and corpus:

            fields = sorted(
                set(
                    str(f.get("field", ""))
                    for f in corpus
                    if isinstance(f, dict)
                )
            )

            subjects = sorted(
                set(
                    str(f.get("subject", ""))
                    for f in corpus
                    if isinstance(f, dict)
                )
            )

            ffilter = st.selectbox(
                "Field",
                ["All fields"] + fields,
            )

            sfilter = st.selectbox(
                "Subject",
                ["All subjects"] + subjects,
            )

            search = st.text_input(
                "Search evidence text, source or ID"
            )

            filtered = []

            for f in corpus:

                if not isinstance(f, dict):
                    continue

                if ffilter != "All fields" and f.get("field") != ffilter:
                    continue

                if sfilter != "All subjects" and f.get("subject") != sfilter:
                    continue

                if search and search.casefold() not in json.dumps(
                    f,
                    ensure_ascii=False,
                ).casefold():
                    continue

                filtered.append(f)

            st.caption(
                f"Showing {len(filtered)} / {len(corpus)} facts"
            )

            st.dataframe(
                filtered,
                use_container_width=True,
                hide_index=True,
            )

            if filtered:

                ids = [
                    f.get("id", "unknown")
                    for f in filtered
                ]

                selected_id = st.selectbox(
                    "Inspect fact",
                    ids,
                )

                st.json(
                    next(
                        f for f in filtered
                        if f.get("id") == selected_id
                    ),
                    expanded=3,
                )

        else:

            st.info("No embedded facts are present in the selected definition.")

        st.markdown("#### Source input references")

        manifest = (
            read_json(run / "manifest.json")
            if (run / "manifest.json").exists()
            else {}
        )

        st.json(
            manifest.get("inputs", {})
            if isinstance(manifest, dict)
            else {}
        )

    else:

        st.warning("Agent corpus is unavailable in this run.")


# ============================================================
# AUDIT & REGRESSION
# ============================================================

elif page == "Audit & Regression":

    header(
        "Audit & Regression",
        "Inspect sealed audit and recorded regression artifacts. "
        "No test is rerun on this page.",
    )

    run = top_run

    if run:

        audit_path = run / "audit.json"
        reg_path = run / "regression.json"
        score_path = run / "scorecards.json"

        audit = (
            read_json(audit_path)
            if audit_path.exists()
            else []
        )

        regression = (
            read_json(reg_path)
            if reg_path.exists()
            else None
        )

        score = (
            read_json(score_path)
            if score_path.exists()
            else {}
        )

        a, b, c = st.columns(3)

        if (
            isinstance(score, dict)
            and isinstance(score.get("audit"), dict)
        ):

            a.metric(
                "Recorded audit pass",
                score["audit"].get("passed", "—"),
            )

            b.metric(
                "Audit total",
                score["audit"].get("total", "—"),
            )

        c.metric(
            "Regression artifact",
            "Available" if regression is not None else "Not recorded",
        )

        if audit_path.exists():

            st.markdown("#### Sealed audit cases")

            cases_table(audit)

            if isinstance(audit, list) and audit:

                ids = [
                    str(x.get("id"))
                    for x in audit
                    if isinstance(x, dict)
                ]

                pick = st.selectbox(
                    "Audit case detail",
                    ids,
                )

                st.json(
                    next(
                        x for x in audit
                        if str(x.get("id")) == pick
                    ),
                    expanded=3,
                )

        else:

            st.info("audit.json is not present for this run.")

        if regression is not None:

            st.markdown("#### Regression comparison")

            st.json(regression, expanded=3)

            if reg_path.exists():
                file_viewer(reg_path)

        with st.expander("Audit methodology / recorded scorecards"):
            st.json(score, expanded=3)

    else:

        st.info("Select a run first.")


# ============================================================
# OUTPUT INSPECTOR
# ============================================================

elif page == "Output Inspector":

    header(
        "Output Inspector",
        "Browse, inspect, search and download complete original run files. "
        "Nothing is silently replaced with summaries.",
    )

    run = top_run

    if run:

        files = artifact_files(run)

        rel = [
            str(f.relative_to(run))
            for f in files
        ]

        query = st.text_input(
            "Search artifact names",
            key="artifact_search",
        )

        typefilter = st.multiselect(
            "Filter file types",
            sorted(
                set(
                    p.suffix.lower() or "[no extension]"
                    for p in files
                )
            ),
        )

        filtered = [
            f for f in files
            if (
                not query
                or query.casefold() in str(f.relative_to(run)).casefold()
            )
            and (
                not typefilter
                or (f.suffix.lower() or "[no extension]") in typefilter
            )
        ]

        st.markdown(f"**{len(filtered)} files** · {run}")

        left, center, right = st.columns([1.15, 2.2, 1])

        with left:

            st.markdown("#### File tree")

            selected_rel = (
                st.selectbox(
                    "File",
                    [
                        str(f.relative_to(run))
                        for f in filtered
                    ],
                    label_visibility="collapsed",
                )
                if filtered
                else None
            )

            st.markdown("##### Hierarchy")

            tree = {}

            for f in filtered:

                parts = f.relative_to(run).parts
                node = tree

                for part in parts:
                    node = node.setdefault(part, {})

            def draw_tree(node, prefix=""):

                for k, v in node.items():

                    st.markdown(f"{prefix}{k}")

                    if v:
                        draw_tree(v, prefix + "  └ ")

            draw_tree(tree)

        with center:

            st.markdown("#### File contents")

            if selected_rel:
                file_viewer(run / selected_rel)
            else:
                st.info("No matching files.")

        with right:

            st.markdown("#### Metadata")

            if selected_rel:

                fp = run / selected_rel

                st.write("**Path**", selected_rel)
                st.write("**Type**", fp.suffix or "Plain file")
                st.write("**Size**", fmt_bytes(fp.stat().st_size))

                st.write(
                    "**Modified**",
                    datetime.fromtimestamp(
                        fp.stat().st_mtime
                    ).isoformat(timespec="seconds"),
                )

                st.write("**Read status**", "Available")

                st.download_button(
                    "Download selected",
                    fp.read_bytes(),
                    file_name=fp.name,
                    key="selected_download",
                )

    else:

        st.info("Select a run to browse its artifacts.")


# ============================================================
# LOGS & MONITORING
# ============================================================

elif page == "Logs & Monitoring":

    header(
        "Logs & Monitoring",
        "Inspect real CLI output captured by this Studio session "
        "and log-like artifacts in the selected run.",
    )

    last = st.session_state.get("last_build")
    run = top_run

    if last:

        st.markdown("#### Studio build execution")

        st.caption(
            f"Return code: {last.get('returncode')} · "
            f"Output: {last.get('output')}"
        )

        tabs = st.tabs(["stdout", "stderr", "Command"])

        with tabs[0]:

            st.text_area(
                "Captured stdout",
                last.get("stdout", ""),
                height=300,
            )

        with tabs[1]:

            st.text_area(
                "Captured stderr",
                last.get("stderr", ""),
                height=300,
            )

        with tabs[2]:

            st.code(" ".join(last.get("command", [])))

    else:

        st.info(
            "No build has been executed through this UI session. "
            "Logs from previous runs may still be inspected below."
        )

    if run:

        candidates = [
            f for f in artifact_files(run)
            if (
                f.name.lower().endswith(
                    (
                        ".log",
                        "log.txt",
                        "stdout.txt",
                        "stderr.txt",
                        "traceback.txt",
                    )
                )
                or f.name.lower() == "error.json"
            )
        ]

        st.markdown("#### Selected run log artifacts")

        if candidates:

            lp = st.selectbox(
                "Log artifact",
                [
                    str(f.relative_to(run))
                    for f in candidates
                ],
            )

            file_viewer(run / lp)

        else:

            st.caption(
                "No standalone log or error artifacts detected. "
                "Do not interpret this as absence of errors in the execution."
            )

        manifest = (
            read_json(run / "manifest.json")
            if (run / "manifest.json").exists()
            else {}
        )

        st.markdown("#### Run metadata / budget")

        st.json(manifest, expanded=2)


# ============================================================
# EXPORT & DEPLOYMENT
# ============================================================

elif page == "Export & Deployment":

    header(
        "Export & Deployment",
        "Package selected run artifacts. Deployment controls are unavailable "
        "because the backend does not implement deployment.",
    )

    run = top_run

    if run:

        files = artifact_files(run)

        rels = [
            str(f.relative_to(run))
            for f in files
        ]

        selected = st.multiselect(
            "Export contents",
            rels,
            default=rels,
        )

        st.markdown("#### Export summary")

        st.write(
            f"Run: {run} · {len(selected)} selected files"
        )

        # FIX: Explicit branching avoids conditional-expression rendering.
        if selected:

            st.dataframe(
                [
                    {
                        "File": r,
                        "Size": fmt_bytes((run / r).stat().st_size),
                    }
                    for r in selected
                ],
                use_container_width=True,
                hide_index=True,
            )

        else:

            st.caption("No files selected.")

        if selected:

            try:

                with tempfile.NamedTemporaryFile(
                    suffix=".zip",
                    delete=False,
                ) as tf:

                    zip_path = tf.name

                with zipfile.ZipFile(
                    zip_path,
                    "w",
                    zipfile.ZIP_DEFLATED,
                ) as z:

                    for r in selected:

                        z.write(
                            run / r,
                            arcname=f"{run.name}/{r}",
                        )

                st.download_button(
                    "Download selected artifacts as ZIP",
                    Path(zip_path).read_bytes(),
                    file_name=f"{run.name}-export.zip",
                    mime="application/zip",
                )

            except Exception as exc:

                st.error(f"ZIP creation failed: {exc}")

        st.markdown("#### Deployment readiness")

        st.warning(
            "Deployment is not implemented in the current FolioForge backend. "
            "This page packages artifacts only; it does not deploy agents, "
            "expose endpoints, provision infrastructure or claim production readiness."
        )

    else:

        st.info("Select a run to export.")


# ============================================================
# FOOTER
# ============================================================

st.divider()

st.caption(
    "FolioForge Studio · Artifact-backed interface · "
    "Results reflect available run data, not inferred live status"
)
