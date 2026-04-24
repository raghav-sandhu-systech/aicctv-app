import sys
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path

import streamlit as st

current_dir = Path(__file__).parent
sys.path.append(str(current_dir))

from app.ask_video import answer_question
from app.engine import YoloStoreAnalyticsEngine
from app.models import ConversationTurn, VideoAsset, utc_now
from app.settings import get_settings, is_running_in_snowflake

try:
    from snowflake.snowpark.context import get_active_session
except Exception:
    get_active_session = None


def resolve_snowflake_session():
    if get_active_session is None:
        return None
    try:
        return get_active_session()
    except Exception:
        return None


def persist_upload_to_stage(session, uploaded_file, video_id: str) -> str | None:
    settings = get_settings()
    if session is None or not settings.snowflake_stage:
        return None

    stage_prefix = settings.snowflake_stage.rstrip("/")
    stage_folder = settings.snowflake_video_stage_path.strip("/")
    target = f"{stage_prefix}/{stage_folder}/{video_id}_{uploaded_file.name}"

    try:
        uploaded_file.seek(0)
        session.file.put_stream(
            input_stream=uploaded_file,
            stage_location=target,
            auto_compress=False,
            overwrite=True,
        )
        uploaded_file.seek(0)
        return target
    except Exception:
        uploaded_file.seek(0)
        return None


st.set_page_config(
    page_title="CoreVision Analytics",
    page_icon="CCTV",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
<style>
    .stApp {
        background-color: #0B0F19;
        color: #E2E8F0;
        font-family: "Segoe UI", sans-serif;
    }

    h1, h2, h3 {
        color: #FFFFFF !important;
        font-family: "Trebuchet MS", sans-serif;
        letter-spacing: -0.02em;
    }

    .glass-panel {
        background: rgba(255, 255, 255, 0.03);
        backdrop-filter: blur(16px);
        -webkit-backdrop-filter: blur(16px);
        border: 1px solid rgba(255, 255, 255, 0.05);
        border-radius: 12px;
        padding: 24px;
        margin-bottom: 24px;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
    }

    .metric-value {
        font-size: 2.5rem;
        font-weight: 700;
        color: #00D4FF;
        line-height: 1.2;
    }

    .metric-label {
        font-size: 0.875rem;
        color: #94A3B8;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        font-weight: 600;
    }

    [data-testid="stSidebar"] {
        background-color: #111827 !important;
        border-right: 1px solid rgba(255, 255, 255, 0.05);
    }
</style>
""",
    unsafe_allow_html=True,
)

session = resolve_snowflake_session()
settings = get_settings()
snowflake_runtime = is_running_in_snowflake() and session is not None

if "engine" not in st.session_state:
    st.session_state.engine = YoloStoreAnalyticsEngine()
if "results" not in st.session_state:
    st.session_state.results = None
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

st.title("CoreVision Analytics")
st.markdown("Advanced AI CCTV Surveillance and Tracking powered by Snowflake Cortex AI")
runtime_label = "Snowflake container runtime" if snowflake_runtime else "Local development runtime"
st.caption(f"Runtime: {runtime_label}")

if snowflake_runtime and not settings.snowflake_stage:
    st.info("Optional: set `SNOWFLAKE_STAGE` if you want uploads copied into an internal Snowflake stage.")

sidebar = st.sidebar
sidebar.title("Controls")

uploaded_file = sidebar.file_uploader("Upload Video", type=["mp4", "avi", "mov"])

if uploaded_file is not None:
    if st.session_state.get("last_uploaded") != uploaded_file.name:
        video_id = f"video-{uuid.uuid4().hex[:8]}"
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=".mp4", mode="wb")
        uploaded_file.seek(0)
        while chunk := uploaded_file.read(8192):
            temp_file.write(chunk)
        temp_file.close()

        file_path = Path(temp_file.name)
        stage_path = persist_upload_to_stage(session, uploaded_file, video_id)
        recorded_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

        video_asset = VideoAsset(
            id=video_id,
            store_name="Demo Store",
            camera_name="Cam 1",
            recorded_at=recorded_at,
            original_filename=uploaded_file.name,
            stored_filename=file_path.name,
            uploaded_at=utc_now(),
            file_path=str(file_path),
            file_size_bytes=file_path.stat().st_size,
        )

        st.session_state.video_asset = video_asset
        st.session_state.stage_path = stage_path
        st.session_state.last_uploaded = uploaded_file.name
        st.session_state.results = None
        st.session_state.chat_history = []
        sidebar.success("Video uploaded successfully.")
        if stage_path:
            sidebar.caption(f"Copied to stage: `{stage_path}`")

    if sidebar.button("Run Analysis", type="primary"):
        progress_bar = sidebar.progress(0)
        status_text = sidebar.empty()

        def progress_callback(stage_key: str, progress: int, message: str):
            progress_bar.progress(progress / 100.0)
            status_text.text(f"{stage_key}: {message}")

        with st.spinner("Analyzing video using YOLO..."):
            try:
                result = st.session_state.engine.analyze(
                    st.session_state.video_asset,
                    progress_callback=progress_callback,
                )
                st.session_state.results = result
                sidebar.success("Analysis complete.")
            except Exception as exc:
                sidebar.error(f"Analysis failed: {exc}")

if st.session_state.results:
    res = st.session_state.results

    st.markdown('<div class="glass-panel">', unsafe_allow_html=True)
    st.markdown("### Executive Summary")
    st.write(res.executive_summary)
    st.markdown("</div>", unsafe_allow_html=True)

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.markdown(
            f'<div class="glass-panel"><div class="metric-label">Total Visitors</div><div class="metric-value">{res.summary_metrics.visitors}</div></div>',
            unsafe_allow_html=True,
        )
    with col2:
        st.markdown(
            f'<div class="glass-panel"><div class="metric-label">Peak Occupancy</div><div class="metric-value">{res.summary_metrics.peak_occupancy}</div></div>',
            unsafe_allow_html=True,
        )
    with col3:
        st.markdown(
            f'<div class="glass-panel"><div class="metric-label">Avg Dwell (min)</div><div class="metric-value">{res.summary_metrics.avg_dwell_minutes:.1f}</div></div>',
            unsafe_allow_html=True,
        )
    with col4:
        st.markdown(
            f'<div class="glass-panel"><div class="metric-label">Anomalies</div><div class="metric-value" style="color:#FF4B4B;">{res.summary_metrics.anomaly_count}</div></div>',
            unsafe_allow_html=True,
        )

    st.markdown("### Zone Breakdown")
    for zone in res.zone_insights:
        st.markdown(
            f"""
        <div class="glass-panel" style="padding:16px;">
            <h4 style="margin:0;color:white;">{zone.zone_name}</h4>
            <span style="color:#94A3B8;">Entries: {zone.entries} | Avg Stay: {zone.avg_dwell_minutes}m | Congestion: {zone.congestion_score * 100:.0f}%</span>
        </div>
        """,
            unsafe_allow_html=True,
        )

    st.markdown("---")
    st.markdown("### Ask Cortex AI")

    for msg in st.session_state.chat_history:
        with st.chat_message(msg.role):
            st.write(msg.text)

    if prompt := st.chat_input("Ask a question about the video analytics..."):
        st.session_state.chat_history.append(
            ConversationTurn(role="user", text=prompt, created_at=utc_now())
        )
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Cortex is analyzing..."):
                response = answer_question(
                    st.session_state.results,
                    prompt,
                    history=st.session_state.chat_history[:-1],
                )
                st.markdown(response.answer)
                st.session_state.chat_history.append(
                    ConversationTurn(role="assistant", text=response.answer, created_at=utc_now())
                )
else:
    st.info("Upload a video and run analysis to view insights and chat with Snowflake Cortex AI.")
