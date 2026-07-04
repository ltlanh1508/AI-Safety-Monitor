import os
import json
import time
import subprocess
import sys
import shutil
import smtplib
import tempfile
import urllib.request
import urllib.parse
import base64
from datetime import datetime
from pathlib import Path
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication

import cv2
import numpy as np
import pandas as pd
import streamlit as st

try:
    from ultralytics import YOLO
    ULTRALYTICS_AVAILABLE = True
except Exception:
    YOLO = None
    ULTRALYTICS_AVAILABLE = False



APP_NAME = "AI-Safety Monitor"
VERSION_LABEL = "FINAL CONTEST UI - V2 CHECKED"
CONTEST_NAME = "Cuộc thi Sáng tạo Thanh thiếu niên, Nhi đồng năm 2026"
DEFAULT_REPORT_RECIPIENT = "lanhautoman@gmail.com"
DEFAULT_SENDER_EMAIL = "editoral.technology.team@gmail.com"
DEFAULT_SENDER_APP_PASSWORD = ""

EMAIL_SETTINGS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "email_settings.json")


def load_email_settings():
    """Load saved recipient/sender email settings from local JSON file."""
    try:
        if os.path.exists(EMAIL_SETTINGS_FILE):
            with open(EMAIL_SETTINGS_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception:
        pass
    return {}


def save_email_settings(settings):
    """Save recipient/sender email settings to local JSON file."""
    with open(EMAIL_SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(settings, f, ensure_ascii=False, indent=2)


def get_saved_email_value(key, default_value):
    settings = load_email_settings()
    return settings.get(key, default_value)

AUTHOR_INFO = {
    "project_title": "HỆ THỐNG AI-SAFETY MONITOR CẢNH BÁO SỚM HÀNH VI BẤT THƯỜNG NHẰM HỖ TRỢ GIÁM SÁT AN TOÀN ĐA BỐI CẢNH",
    "project_title_en": "AI-Safety Monitor: An AI-Based Early Warning System for Abnormal Behavior in Multi-Context Safety Monitoring",
    "school_unit": "Trường Trung học Cơ sở Quang Trung, phường Tân Phú, TP. Đồng Nai",
    "team_name": "Nhóm phát triển AI-Safety Monitor",
    "authors": [
        "Nguyễn Vũ Trâm Anh - 09/09/2009 - Lớp 11D3, Trường THPT Đoàn Kết",
        "Phương Minh Hoàng - 16/02/2012 - Lớp 8A2, Trường THCS Quang Trung",
        "Phạm Mỹ Tâm - 03/01/2012 - Trường THCS Quang Trung",
    ],
}


LOGO_FILENAME = "school_logo.jpg"


def get_logo_path():
    current_dir = os.path.dirname(os.path.abspath(__file__))
    path = os.path.join(current_dir, LOGO_FILENAME)
    return path if os.path.exists(path) else None


def get_logo_html(max_width=92):
    logo_path = get_logo_path()
    if not logo_path:
        return ""
    try:
        with open(logo_path, "rb") as f:
            encoded = base64.b64encode(f.read()).decode("utf-8")
        return f'<img src="data:image/jpeg;base64,{encoded}" style="width:{max_width}px;height:{max_width}px;object-fit:contain;border-radius:16px;background:white;border:1px solid #D7E3F4;padding:6px;box-shadow:0 8px 18px rgba(15,23,42,.08);" />'
    except Exception:
        return ""


APPLICATION_CONTEXTS = {
    "Trường học": {
        "icon": "🏫",
        "subtitle": "Giám sát lớp học, sân trường, hành lang, cổng trường",
        "goal": "Phát hiện sớm bạo lực học đường và té ngã để giáo viên/cán bộ trực can thiệp kịp thời.",
        "priority": "Té ngã + bạo lực học đường",
        "risk_note": "Môi trường có nhiều học sinh, cần giảm báo động giả khi các em chạy nhảy bình thường.",
        "conf_delta": 0.00,
        "fall_delta": 0.00,
        "fight_delta": 0.00,
        "motion_delta": 0.00,
        "fight_hold_delta": 0,
        "teacher_hold_delta": 0,
        "recommended_camera": "Hành lang, sân trường, cổng trường, khu vực cầu thang.",
        "fall_detection_required": True,
    },
    "Nhà dân": {
        "icon": "🏠",
        "subtitle": "Hỗ trợ an toàn gia đình, người già, trẻ nhỏ",
        "goal": "Ưu tiên phát hiện té ngã và tình huống cần hỗ trợ trong gia đình.",
        "priority": "Té ngã / cần kiểm tra ngay",
        "risk_note": "Ít người hơn trường học; cần nhạy hơn với té ngã, nhưng không nên gắn nhãn bạo lực quá nhanh.",
        "conf_delta": -0.03,
        "fall_delta": -0.07,
        "fight_delta": +0.08,
        "motion_delta": -0.01,
        "fight_hold_delta": +2,
        "teacher_hold_delta": -2,
        "recommended_camera": "Phòng khách, hành lang, cửa ra vào, khu vực cầu thang.",
        "fall_detection_required": True,
    },
    "Công viên": {
        "icon": "🌳",
        "subtitle": "Giám sát khu vực công cộng ngoài trời",
        "goal": "Phát hiện xô xát, té ngã hoặc tình huống cần hỗ trợ tại nơi công cộng.",
        "priority": "Té ngã + xô xát nơi công cộng",
        "risk_note": "Nhiều chuyển động tự nhiên như đi bộ, chạy bộ; cần xác nhận nhiều frame để tránh báo động giả.",
        "conf_delta": +0.02,
        "fall_delta": +0.02,
        "fight_delta": +0.04,
        "motion_delta": +0.01,
        "fight_hold_delta": +2,
        "teacher_hold_delta": +3,
        "recommended_camera": "Lối đi chính, khu vui chơi, khu tập thể dục, cổng công viên.",
        "fall_detection_required": True,
    },
    "Bến xe": {
        "icon": "🚌",
        "subtitle": "Giám sát khu vực đông người, nhà chờ, lối lên xe",
        "goal": "Cảnh báo xô xát, chen lấn bất thường và té ngã trong môi trường đông người.",
        "priority": "Té ngã + đám đông + xô xát",
        "risk_note": "Mật độ người cao; thuật toán yêu cầu tương tác gần + chuyển động mạnh liên tục trước khi cảnh báo bạo lực.",
        "conf_delta": +0.04,
        "fall_delta": +0.03,
        "fight_delta": +0.05,
        "motion_delta": +0.015,
        "fight_hold_delta": +3,
        "teacher_hold_delta": +4,
        "recommended_camera": "Nhà chờ, quầy vé, cửa lên xe, bãi đón trả khách.",
        "fall_detection_required": True,
    },
    "Bệnh viện / Viện dưỡng lão": {
        "icon": "🏥",
        "subtitle": "Theo dõi an toàn bệnh nhân, người cao tuổi",
        "goal": "Ưu tiên phát hiện té ngã, nằm bất thường hoặc cần hỗ trợ khẩn cấp.",
        "priority": "Té ngã / cấp cứu hỗ trợ",
        "risk_note": "Cần nhạy với té ngã nhưng giảm cảnh báo bạo lực vì không phải mục tiêu chính.",
        "conf_delta": -0.02,
        "fall_delta": -0.09,
        "fight_delta": +0.10,
        "motion_delta": -0.005,
        "fight_hold_delta": +3,
        "teacher_hold_delta": -3,
        "recommended_camera": "Hành lang, phòng sinh hoạt chung, khu vực gần giường bệnh, cửa phòng.",
        "fall_detection_required": True,
    },
    "Nhà máy / Khu công nghiệp": {
        "icon": "🏭",
        "subtitle": "An toàn lao động và cảnh báo sự cố con người",
        "goal": "Phát hiện té ngã, va chạm mạnh hoặc tình huống lao động cần kiểm tra.",
        "priority": "Té ngã / tai nạn lao động",
        "risk_note": "Có nhiều chuyển động máy móc và công nhân; nên dùng YOLO để chỉ phân tích vùng có người.",
        "conf_delta": +0.03,
        "fall_delta": -0.02,
        "fight_delta": +0.06,
        "motion_delta": +0.02,
        "fight_hold_delta": +2,
        "teacher_hold_delta": +2,
        "recommended_camera": "Lối đi trong xưởng, khu máy móc, kho hàng, khu bốc xếp.",
        "fall_detection_required": True,
    },
    "Trung tâm thương mại": {
        "icon": "🏬",
        "subtitle": "Giám sát khu vực đông khách và khu vui chơi",
        "goal": "Cảnh báo té ngã, xô xát hoặc tình huống bất thường trong khu thương mại.",
        "priority": "Té ngã + đám đông + hỗ trợ an toàn",
        "risk_note": "Môi trường đông người, dễ che khuất; cần camera góc cao và xác nhận theo chuỗi frame.",
        "conf_delta": +0.04,
        "fall_delta": +0.02,
        "fight_delta": +0.05,
        "motion_delta": +0.015,
        "fight_hold_delta": +3,
        "teacher_hold_delta": +4,
        "recommended_camera": "Sảnh chính, thang cuốn, khu vui chơi, hành lang mua sắm.",
        "fall_detection_required": True,
    },
    "Ký túc xá / Khu dân cư": {
        "icon": "🏘️",
        "subtitle": "Giám sát hành lang, cổng ra vào, khu sinh hoạt chung",
        "goal": "Phát hiện xô xát, té ngã hoặc bất thường tại khu lưu trú.",
        "priority": "Té ngã + an ninh cộng đồng",
        "risk_note": "Có cả tình huống sinh hoạt bình thường và tình huống an ninh; dùng mức cân bằng.",
        "conf_delta": +0.01,
        "fall_delta": -0.01,
        "fight_delta": +0.02,
        "motion_delta": +0.005,
        "fight_hold_delta": +1,
        "teacher_hold_delta": +1,
        "recommended_camera": "Cổng, hành lang, khu sinh hoạt chung, bãi xe.",
        "fall_detection_required": True,
    },
}


def clamp_value(value, low, high):
    return max(low, min(high, value))


def current_context_name():
    return st.session_state.get("application_context", "Trường học")


def current_context():
    return APPLICATION_CONTEXTS.get(current_context_name(), APPLICATION_CONTEXTS["Trường học"])



def is_school_context(context_name=None):
    """Return True when the selected context is school."""
    name = context_name or current_context_name()
    return str(name).strip().lower() == "trường học"


def get_state_short(state, context_name=None):
    """Context-aware state label for UI/video overlays."""
    if state == "Teacher Check Required":
        return "Teacher Check" if is_school_context(context_name) else "Need Check"
    return STATES[state]["short"]


def get_state_vi(state, context_name=None):
    """Context-aware Vietnamese description for event/report/UI."""
    if state == "Teacher Check Required":
        return "Cần giáo viên kiểm tra" if is_school_context(context_name) else "Cần người phụ trách kiểm tra"
    return STATES[state]["vi"]


def context_badge_html():
    ctx = current_context()
    check_label = "Teacher Check" if is_school_context() else "Need Check" if "is_school_context" in globals() else "Teacher Check"
    return f"""
    <div class="helpbox">
    <b>{ctx['icon']} Bối cảnh: {current_context_name()}</b><br>
    <b>Ưu tiên:</b> {ctx['priority']}<br>
    <b>Bắt buộc:</b> Phát hiện té ngã<br>
    <b>Nhãn kiểm tra:</b> {check_label}
    </div>
    """


STATES = {
    "Normal Activity": {
        "short": "Normal",
        "vi": "Hoạt động bình thường",
        "color": (48, 166, 78),
        "hex": "#16A34A",
        "icon": "✅",
    },
    "Abnormal Behavior Warning": {
        "short": "Fighting / Abnormal",
        "vi": "Nghi ngờ đánh nhau / hành vi bất thường",
        "color": (0, 0, 255),
        "hex": "#DC2626",
        "icon": "⚠️",
    },
    "Teacher Check Required": {
        "short": "Teacher Check",
        "vi": "Cần giáo viên kiểm tra",
        "color": (0, 100, 255),
        "hex": "#F97316",
        "icon": "👨‍🏫",
    },
    "Fall Detected": {
        "short": "Fall Detected",
        "vi": "Phát hiện té ngã",
        "color": (0, 0, 255),
        "hex": "#EF4444",
        "icon": "🚨",
    },
    "Immediate Check Required": {
        "short": "Immediate Check",
        "vi": "Cần kiểm tra ngay",
        "color": (0, 0, 180),
        "hex": "#991B1B",
        "icon": "🆘",
    },
}


def get_secret_value(key, default_value=""):
    """Read sensitive values from Streamlit secrets, environment variables, or fallback."""
    try:
        if hasattr(st, "secrets") and key in st.secrets:
            return st.secrets[key]
    except Exception:
        pass
    try:
        return os.environ.get(key, default_value)
    except Exception:
        return default_value


def init_state():
    if "page" not in st.session_state:
        st.session_state.page = "Dashboard"
    if "counts" not in st.session_state:
        st.session_state.counts = {k: 0 for k in STATES}
        st.session_state.counts["total"] = 0
    if "events" not in st.session_state:
        st.session_state.events = []
    if "history" not in st.session_state:
        st.session_state.history = []
    if "output_path" not in st.session_state:
        st.session_state.output_path = None
    if "last_video_name" not in st.session_state:
        st.session_state.last_video_name = ""
    if "camera_last_frame" not in st.session_state:
        st.session_state.camera_last_frame = None
    if "ai_model_note" not in st.session_state:
        st.session_state.ai_model_note = ""

    if "author_info" not in st.session_state:
        st.session_state.author_info = AUTHOR_INFO.copy()
    if "application_context" not in st.session_state:
        st.session_state.application_context = "Trường học"


def reset_detection_session():
    st.session_state.counts = {k: 0 for k in STATES}
    st.session_state.counts["total"] = 0
    st.session_state.events = []


def css():
    st.markdown(
        """
        <style>
        :root {
            --primary:#0B2E6B;
            --primary-2:#155EEF;
            --accent:#06B6D4;
            --success:#16A34A;
            --warning:#F97316;
            --danger:#DC2626;
            --dark:#0F172A;
            --muted:#64748B;
            --line:#DDE7F5;
            --soft:#F5F8FC;
            --card:#FFFFFF;
        }

        .stApp {
            background:
                radial-gradient(circle at top left, rgba(21,94,239,.12), transparent 34%),
                radial-gradient(circle at top right, rgba(6,182,212,.10), transparent 30%),
                linear-gradient(180deg, #F7FAFF 0%, #EEF4FB 100%);
            color: var(--dark);
        }

        .block-container {
            max-width: 1400px;
            padding-top: 0.9rem;
            padding-bottom: 1.4rem;
        }

        #MainMenu, footer { visibility: hidden; }
        header[data-testid="stHeader"] { background: transparent; }

        [data-testid="stSidebar"] {
            min-width: 320px !important;
            width: 320px !important;
            background:
                linear-gradient(180deg, #081E42 0%, #0B2E6B 45%, #102A54 100%);
            border-right: 1px solid rgba(255,255,255,.08);
            box-shadow: 12px 0 34px rgba(15, 23, 42, .18);
        }

        [data-testid="stSidebar"] * {
            white-space: normal !important;
            overflow: visible !important;
            text-overflow: clip !important;
        }

        [data-testid="stSidebar"] .stMarkdown,
        [data-testid="stSidebar"] label,
        [data-testid="stSidebar"] p,
        [data-testid="stSidebar"] span,
        [data-testid="stSidebar"] div {
            color: rgba(255,255,255,.92);
        }

        [data-testid="stSidebar"] img {
            border-radius: 22px;
            background: white;
            padding: 7px;
            box-shadow: 0 16px 34px rgba(0,0,0,.28);
            margin-bottom: 10px;
        }

        .sidebar-brand {
            text-align:center;
            padding: 10px 8px 8px 8px;
            margin-bottom: 8px;
        }

        .sidebar-title {
            color:#FFFFFF;
            font-size:25px;
            font-weight:950;
            margin-top:8px;
            letter-spacing:.2px;
        }

        .sidebar-subtitle {
            color:rgba(255,255,255,.72);
            font-size:13px;
            line-height:1.35;
            margin-top:5px;
        }

        [data-testid="stSidebar"] .stRadio > div {
            gap: 6px;
        }

        [data-testid="stSidebar"] .stRadio label {
            background: rgba(255,255,255,.075);
            border: 1px solid rgba(255,255,255,.11);
            border-radius: 14px;
            padding: 8px 10px;
            margin-bottom: 4px;
            transition: all .15s ease;
        }

        [data-testid="stSidebar"] .stRadio label:hover {
            background: rgba(255,255,255,.15);
            border-color: rgba(255,255,255,.22);
            transform: translateX(2px);
        }

        .app-header {
            background: rgba(255,255,255,.82);
            backdrop-filter: blur(14px);
            border: 1px solid rgba(221,231,245,.95);
            border-radius: 28px;
            padding: 22px 26px;
            margin-bottom: 18px;
            box-shadow: 0 18px 46px rgba(15, 23, 42, 0.08);
            display: flex;
            justify-content: space-between;
            align-items: center;
            gap: 18px;
            flex-wrap: wrap;
            position: relative;
            overflow: hidden;
        }

        .app-header:before {
            content:"";
            position:absolute;
            inset:0;
            background: linear-gradient(120deg, rgba(21,94,239,.08), transparent 45%, rgba(6,182,212,.08));
            pointer-events:none;
        }

        .brand-wrap {
            display:flex;
            align-items:center;
            gap:18px;
            flex-wrap:wrap;
            position: relative;
            z-index:1;
        }

        .brand-title {
            color:var(--primary);
            font-size:35px;
            font-weight:950;
            line-height:1.05;
            letter-spacing:-.4px;
        }

        .brand-subtitle {
            color:#475569;
            font-size:15px;
            margin-top:7px;
            max-width:830px;
            line-height:1.52;
        }

        .contest-title {
            display:inline-flex;
            align-items:center;
            gap:8px;
            background: linear-gradient(135deg, #EFF6FF 0%, #ECFEFF 100%);
            color:var(--primary);
            border:1px solid #BFDBFE;
            padding:8px 14px;
            border-radius:999px;
            font-weight:900;
            margin-top:12px;
            font-size:13px;
            box-shadow: 0 8px 18px rgba(21,94,239,.08);
        }

        .top-badge {
            background: linear-gradient(135deg, #0B2E6B 0%, #155EEF 55%, #06B6D4 100%);
            color:white;
            border:1px solid rgba(255,255,255,.26);
            padding:11px 16px;
            border-radius:999px;
            font-weight:950;
            letter-spacing:.4px;
            box-shadow: 0 14px 28px rgba(21,94,239,.22);
            position: relative;
            z-index:1;
        }

        .hero-panel {
            background:
                radial-gradient(circle at 88% 15%, rgba(255,255,255,.18), transparent 18%),
                linear-gradient(135deg, #061A3A 0%, #0B2E6B 48%, #155EEF 100%);
            color: white;
            border-radius: 30px;
            padding: 30px;
            box-shadow: 0 26px 58px rgba(11,46,107,.28);
            margin-bottom: 18px;
            position: relative;
            overflow: hidden;
            border: 1px solid rgba(255,255,255,.15);
        }

        .hero-panel:before {
            content:"";
            position:absolute;
            left:-110px;
            bottom:-130px;
            width:330px;
            height:330px;
            border-radius:50%;
            background: rgba(6,182,212,.20);
            filter: blur(2px);
        }

        .hero-panel:after {
            content:"";
            position:absolute;
            right:-95px;
            top:-95px;
            width:270px;
            height:270px;
            border-radius:999px;
            background: rgba(255,255,255,.13);
        }

        .hero-title {
            position: relative;
            z-index:1;
            font-size:40px;
            font-weight:950;
            letter-spacing:-.7px;
            line-height:1.05;
            margin-bottom:10px;
        }

        .hero-subtitle {
            position: relative;
            z-index:1;
            font-size:15.5px;
            opacity:.95;
            max-width:980px;
            line-height:1.62;
        }

        .hero-tags {
            position: relative;
            z-index:1;
            display:flex;
            flex-wrap:wrap;
            gap:9px;
            margin-top:18px;
        }

        .hero-tag {
            background:rgba(255,255,255,.14);
            border:1px solid rgba(255,255,255,.25);
            border-radius:999px;
            padding:8px 12px;
            font-weight:900;
            font-size:13px;
            box-shadow: inset 0 1px 0 rgba(255,255,255,.12);
        }

        .dashboard-grid {
            display:grid;
            grid-template-columns:repeat(auto-fit,minmax(220px,1fr));
            gap:16px;
            margin:16px 0 20px 0;
        }

        .dash-card {
            background: rgba(255,255,255,.92);
            border:1px solid #DDE7F5;
            border-radius:22px;
            padding:18px;
            box-shadow:0 14px 34px rgba(15,23,42,.06);
            position:relative;
            overflow:hidden;
        }

        .dash-card:after {
            content:"";
            position:absolute;
            right:-45px;
            top:-45px;
            width:120px;
            height:120px;
            border-radius:50%;
            background: rgba(21,94,239,.08);
        }

        .dash-icon {
            width:44px;
            height:44px;
            display:flex;
            align-items:center;
            justify-content:center;
            border-radius:16px;
            font-size:25px;
            background: linear-gradient(135deg,#EFF6FF,#ECFEFF);
            border:1px solid #D7E7FF;
            margin-bottom:10px;
        }

        .dash-label {
            font-size:13px;
            color:#64748B;
            font-weight:900;
            text-transform: uppercase;
            letter-spacing:.4px;
        }

        .dash-value {
            font-size:29px;
            color:#0B2E6B;
            font-weight:950;
            line-height:1.1;
            margin-top:7px;
        }

        .dash-note {
            font-size:12.5px;
            color:#64748B;
            margin-top:8px;
            line-height:1.35;
        }

        .main-card {
            background: rgba(255,255,255,.92);
            border:1px solid #DDE7F5;
            border-radius:26px;
            padding:22px;
            box-shadow:0 16px 38px rgba(15,23,42,.065);
            margin-bottom:18px;
        }

        .page-title {
            color:#0B2E6B;
            font-size:27px;
            font-weight:950;
            margin-bottom:15px;
            letter-spacing:-.25px;
        }

        .feature-grid {
            display:grid;
            grid-template-columns:repeat(auto-fit,minmax(255px,1fr));
            gap:16px;
            margin:14px 0;
        }

        .feature-card {
            background:linear-gradient(180deg,#FFFFFF 0%,#F8FBFF 100%);
            border:1px solid #E1EAF7;
            border-radius:22px;
            padding:18px;
            box-shadow:0 10px 26px rgba(15,23,42,.045);
            transition: transform .15s ease, box-shadow .15s ease;
        }

        .feature-card:hover {
            transform: translateY(-2px);
            box-shadow:0 18px 34px rgba(15,23,42,.075);
        }

        .feature-title {
            font-size:17px;
            color:#0B2E6B;
            font-weight:950;
            margin-bottom:8px;
        }

        .feature-text {
            font-size:13.5px;
            color:#475569;
            line-height:1.55;
        }

        .state-card {
            background: linear-gradient(180deg,#FFFFFF 0%,#F8FBFF 100%);
            border:1px solid #E1EAF7;
            border-radius:18px;
            padding:14px;
            margin-bottom:11px;
            display:grid;
            grid-template-columns:42px 1fr 56px;
            gap:10px;
            align-items:center;
            box-shadow:0 7px 18px rgba(15,23,42,.04);
        }

        .state-name {
            font-size:13px;
            font-weight:950;
            color:#111827;
            line-height:1.2;
        }

        .state-vi {
            font-size:12.5px;
            color:#64748B;
            line-height:1.32;
            margin-top:3px;
        }

        .state-count {
            font-size:25px;
            font-weight:950;
            text-align:right;
        }

        .helpbox {
            background: linear-gradient(135deg, #EFF6FF 0%, #ECFEFF 100%);
            color:#0B2E6B;
            border:1px solid #CFE0FF;
            border-radius:18px;
            padding:15px;
            font-size:13.5px;
            line-height:1.52;
            margin-top:12px;
            box-shadow: 0 8px 20px rgba(21,94,239,.055);
        }

        [data-testid="stSidebar"] .helpbox {
            background: rgba(255,255,255,.09);
            color:rgba(255,255,255,.94);
            border:1px solid rgba(255,255,255,.16);
            box-shadow:none;
        }

        .small-note {
            background:linear-gradient(135deg,#FFFBEB 0%, #FFF7ED 100%);
            border:1px solid #FDE68A;
            color:#92400E;
            border-radius:18px;
            padding:14px;
            margin-top:10px;
            font-size:14px;
            line-height:1.48;
            box-shadow:0 8px 18px rgba(245,158,11,.06);
        }

        .context-hero {
            display:grid;
            grid-template-columns:repeat(auto-fit,minmax(240px,1fr));
            gap:16px;
            margin:15px 0 6px 0;
        }

        .mini-card {
            border:1px solid #E1EAF7;
            border-radius:20px;
            padding:16px;
            background:linear-gradient(180deg, #FFFFFF 0%, #F8FBFF 100%);
            box-shadow:0 10px 24px rgba(15,23,42,.045);
        }

        .mini-title {
            font-size:13px;
            color:#64748B;
            font-weight:900;
            margin-bottom:8px;
            text-transform: uppercase;
            letter-spacing:.35px;
        }

        .mini-value {
            font-size:20px;
            color:#0B2E6B;
            font-weight:950;
            line-height:1.25;
        }

        .author-card {
            background:linear-gradient(135deg,#FFFFFF 0%,#F6FAFF 100%);
            border:1px solid #DDE7F5;
            border-radius:24px;
            padding:20px;
            box-shadow:0 13px 32px rgba(15,23,42,.06);
            margin-bottom:14px;
        }

        .author-title {
            font-size:22px;
            font-weight:950;
            color:#0B2E6B;
            line-height:1.28;
        }

        .author-line {
            font-size:14px;
            color:#475569;
            line-height:1.58;
            margin-top:7px;
        }

        .report-preview {
            background:linear-gradient(180deg,#FFFFFF 0%,#F8FBFF 100%);
            border:1px solid #DDE7F5;
            border-radius:22px;
            padding:18px;
            box-shadow:0 12px 28px rgba(15,23,42,.055);
            margin-bottom:14px;
        }

        .stButton>button,
        .stDownloadButton>button {
            background: linear-gradient(135deg, #0B2E6B 0%, #155EEF 65%, #06B6D4 100%);
            color:white;
            border-radius:14px;
            border:none;
            font-weight:900;
            padding:.68rem 1.06rem;
            box-shadow:0 13px 24px rgba(21,94,239,.20);
            transition: transform .14s ease, box-shadow .14s ease;
        }

        .stButton>button:hover,
        .stDownloadButton>button:hover {
            transform: translateY(-1px);
            box-shadow:0 18px 30px rgba(21,94,239,.26);
            color:white;
        }

        .stSelectbox div[data-baseweb="select"] > div,
        .stTextInput input,
        .stNumberInput input,
        .stTextArea textarea {
            border-radius:14px !important;
            border-color:#DDE7F5 !important;
            background:#FFFFFF !important;
        }

        .stMetric {
            background:linear-gradient(180deg,#FFFFFF 0%,#F8FBFF 100%);
            border:1px solid #E1EAF7;
            padding:12px 14px;
            border-radius:18px;
            box-shadow:0 9px 22px rgba(15,23,42,.045);
        }

        .stDataFrame,
        div[data-testid="stTable"] {
            border-radius:18px;
            overflow:hidden;
            border:1px solid #DDE7F5;
            box-shadow:0 10px 22px rgba(15,23,42,.04);
        }

        video {
            border-radius:20px;
            max-height:580px;
            object-fit:contain;
            background:black;
            box-shadow:0 14px 36px rgba(15,23,42,.18);
        }

        .element-container img {
            border-radius:18px;
        }

        hr {
            border:none;
            height:1px;
            background:#DDE7F5;
            margin:18px 0;
        }

        /* ===== V10 sidebar visibility fix ===== */
        [data-testid="stSidebar"] {
            overflow-y: auto !important;
        }

        [data-testid="stSidebar"] section,
        [data-testid="stSidebar"] > div {
            overflow-y: auto !important;
        }

        [data-testid="stSidebar"] .block-container {
            padding-top: 0.55rem !important;
            padding-bottom: 1.5rem !important;
        }

        [data-testid="stSidebar"] img {
            max-width: 104px !important;
            margin: 0 auto 4px auto !important;
            display: block !important;
            border-radius: 18px !important;
            padding: 5px !important;
        }

        .sidebar-brand {
            padding: 2px 4px 2px 4px !important;
            margin-bottom: 2px !important;
        }

        .sidebar-title {
            font-size: 22px !important;
            margin-top: 4px !important;
            line-height: 1.1 !important;
        }

        .sidebar-subtitle {
            font-size: 12px !important;
            line-height: 1.25 !important;
            margin-top: 3px !important;
        }

        [data-testid="stSidebar"] .helpbox {
            padding: 10px 11px !important;
            font-size: 12.2px !important;
            line-height: 1.35 !important;
            margin-top: 8px !important;
            border-radius: 16px !important;
        }

        [data-testid="stSidebar"] .stSelectbox {
            margin-bottom: 2px !important;
        }

        [data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"] > div {
            min-height: 40px !important;
            border-radius: 14px !important;
        }

        [data-testid="stSidebar"] .stRadio {
            margin-top: 4px !important;
        }

        [data-testid="stSidebar"] .stRadio > label {
            margin-bottom: 4px !important;
            font-size: 13px !important;
        }

        [data-testid="stSidebar"] .stRadio > div {
            gap: 4px !important;
        }

        [data-testid="stSidebar"] .stRadio label {
            min-height: 38px !important;
            padding: 6px 10px !important;
            margin-bottom: 3px !important;
            border-radius: 13px !important;
            display: flex !important;
            align-items: center !important;
        }

        [data-testid="stSidebar"] .stRadio label p {
            font-size: 13px !important;
            line-height: 1.15 !important;
        }

        [data-testid="stSidebar"] [role="radiogroup"] {
            max-height: 410px !important;
            overflow-y: auto !important;
            padding-right: 4px !important;
        }

        [data-testid="stSidebar"] [role="radiogroup"]::-webkit-scrollbar {
            width: 6px;
        }

        [data-testid="stSidebar"] [role="radiogroup"]::-webkit-scrollbar-thumb {
            background: rgba(255,255,255,.25);
            border-radius: 999px;
        }

        [data-testid="stSidebar"] [data-testid="stCaptionContainer"] p {
            font-size: 11.5px !important;
            line-height: 1.2 !important;
        }


        /* ===== V11 context selectbox text color fix ===== */
        [data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"] span,
        [data-testid="stSidebar"] .stSelectbox div[data-baseweb="select"] div {
            color: #DC2626 !important;
            font-weight: 900 !important;
        }

        [data-testid="stSidebar"] .stSelectbox label,
        [data-testid="stSidebar"] .stSelectbox label p {
            color: #FFFFFF !important;
            font-weight: 900 !important;
        }

        div[data-baseweb="popover"] li,
        div[data-baseweb="popover"] li div,
        div[data-baseweb="popover"] li span {
            color: #DC2626 !important;
            font-weight: 800 !important;
        }

        </style>
        """,
        unsafe_allow_html=True,
    )



def sidebar():
    logo_path = get_logo_path()
    if logo_path:
        st.sidebar.image(logo_path, width=108)
    st.sidebar.markdown(f"<div class='sidebar-brand'><div class='sidebar-title'>{APP_NAME}</div><div class='sidebar-subtitle'>Nền tảng AI giám sát an toàn đa bối cảnh</div></div>", unsafe_allow_html=True)
    st.sidebar.caption(f"Phiên bản: {VERSION_LABEL}")
    st.session_state.application_context = st.sidebar.selectbox(
        "Bối cảnh ứng dụng",
        list(APPLICATION_CONTEXTS.keys()),
        index=list(APPLICATION_CONTEXTS.keys()).index(current_context_name()) if current_context_name() in APPLICATION_CONTEXTS else 0,
        help="Chọn môi trường triển khai để phần mềm tự gợi ý ngưỡng phát hiện và nội dung báo cáo phù hợp.",
    )
    st.sidebar.markdown(context_badge_html(), unsafe_allow_html=True)
    pages = ["Dashboard", "Giám sát video", "Camera realtime", "Bối cảnh ứng dụng", "Nhóm tác giả", "Sự kiện", "Cảnh báo", "Lịch sử video", "Báo cáo"]
    if st.session_state.page not in pages:
        st.session_state.page = "Giám sát video"
    st.session_state.page = st.sidebar.radio(
        "Menu",
        pages,
        index=pages.index(st.session_state.page),
    )
    st.sidebar.markdown(
        f"""
        <div class="helpbox">
        <b>{CONTEST_NAME}</b><br><br>
        <b>Tên dự án chính thức:</b><br>HỆ THỐNG AI-SAFETY MONITOR CẢNH BÁO SỚM HÀNH VI BẤT THƯỜNG NHẰM HỖ TRỢ GIÁM SÁT AN TOÀN ĐA BỐI CẢNH<br><br><b>Chức năng chính:</b><br>
        • Lựa chọn bối cảnh: trường học, nhà dân, công viên, bến xe...<br>
        • Phân tích video từ máy tính, YouTube hoặc link video<br>
        • Phân tích video demo hoặc camera realtime<br>
        • YOLO phát hiện người<br>
        • Pose estimation phát hiện té ngã chính xác hơn<br>
        • Phân tích tương tác để cảnh báo bạo lực / xô xát<br>
        • Cảnh báo trực tiếp trên video và xuất báo cáo
        </div>
        """,
        unsafe_allow_html=True,
    )


def header():
    logo_html = get_logo_html(96)
    st.markdown(
        f"""
        <div class="app-header">
            <div class="brand-wrap">
                <div>{logo_html}</div>
                <div>
                    <div class="brand-title">{APP_NAME}</div>
                    <div class="brand-subtitle">
                        Nền tảng AI giám sát an toàn đa bối cảnh với camera realtime, YOLO, Pose Estimation,
                        phát hiện người, cảnh báo hành vi bất thường và hỗ trợ kiểm tra sự cố.
                    </div>
                    <div class="contest-title">🏆 {CONTEST_NAME}</div>
                </div>
            </div>
            <div class="top-badge">COMMERCIAL UI V20 - GITHUB READY</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def save_upload(uploaded_file):
    suffix = os.path.splitext(uploaded_file.name)[1]
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    tmp.write(uploaded_file.read())
    tmp.close()
    return tmp.name



def is_youtube_url(url):
    url = str(url or "").lower()
    return "youtube.com" in url or "youtu.be" in url


def download_video_from_url(url):
    """Download a direct video URL to a temporary local file."""
    if not url:
        raise RuntimeError("Chưa nhập link video.")
    parsed = urllib.parse.urlparse(url)
    suffix = os.path.splitext(parsed.path)[1]
    if suffix.lower() not in [".mp4", ".avi", ".mov", ".mkv", ".webm"]:
        suffix = ".mp4"
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
    tmp.close()
    headers = {"User-Agent": "Mozilla/5.0"}
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=60) as response, open(tmp.name, "wb") as out:
        shutil.copyfileobj(response, out)
    return tmp.name


def ensure_yt_dlp_available():
    """Ensure yt-dlp is installed for the same Python running Streamlit."""
    try:
        import yt_dlp  # noqa: F401
        return True
    except Exception:
        pass

    install_box = st.empty()
    install_box.warning("Máy chưa có thư viện yt-dlp. Phần mềm đang tự cài yt-dlp cho Python hiện tại...")
    cmd = [sys.executable, "-m", "pip", "install", "--upgrade", "yt-dlp"]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    if result.returncode != 0:
        install_box.error("Không tự cài được yt-dlp. Hãy chạy INSTALL_FIRST.bat hoặc cài bằng lệnh: python -m pip install yt-dlp")
        raise RuntimeError(
            "Không cài được yt-dlp cho Python hiện tại.\n"
            "Lệnh cần chạy thủ công:\n"
            "python -m pip install --upgrade yt-dlp\n\n"
            + result.stderr[-800:]
        )

    try:
        import yt_dlp  # noqa: F401
        install_box.success("Đã cài yt-dlp thành công. Đang tải video YouTube...")
        return True
    except Exception as e:
        raise RuntimeError(f"Đã cài yt-dlp nhưng Python vẫn chưa import được: {e}")


def download_youtube_video(url):
    """Download YouTube video using yt-dlp Python API. Requires internet."""
    if not url:
        raise RuntimeError("Chưa nhập link YouTube.")

    ensure_yt_dlp_available()
    import yt_dlp

    tmp_dir = tempfile.mkdtemp(prefix="ai_safety_youtube_")
    output_template = os.path.join(tmp_dir, "youtube_video.%(ext)s")

    ydl_opts = {
        "format": "mp4[height<=720]/best[height<=720]/best",
        "outtmpl": output_template,
        "merge_output_format": "mp4",
        "quiet": True,
        "no_warnings": True,
        "noplaylist": True,
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
    except Exception as e:
        raise RuntimeError(
            "Không tải được video YouTube. Hãy kiểm tra Internet, link YouTube hoặc thử video khác.\n"
            f"Chi tiết lỗi: {e}"
        )

    candidates = list(Path(tmp_dir).glob("youtube_video.*"))
    if not candidates:
        candidates = list(Path(tmp_dir).glob("*.*"))
    if not candidates:
        raise RuntimeError("Không tìm thấy file video YouTube sau khi tải.")

    return str(candidates[0])


def prepare_video_input(source_type, uploaded_file=None, youtube_url="", video_url=""):
    """Prepare video path from upload, YouTube, direct URL, or stream URL."""
    if source_type == "Tải video từ máy tính":
        if uploaded_file is None:
            raise RuntimeError("Vui lòng chọn file video từ máy tính.")
        return save_upload(uploaded_file), uploaded_file.name

    if source_type == "Link YouTube":
        if not youtube_url.strip():
            raise RuntimeError("Vui lòng nhập link YouTube.")
        path = download_youtube_video(youtube_url.strip())
        return path, "YouTube video"

    if source_type == "Link video trực tiếp":
        if not video_url.strip():
            raise RuntimeError("Vui lòng nhập link video.")
        url = video_url.strip()
        if url.lower().startswith("rtsp://"):
            return url, "RTSP video stream"
        if any(url.lower().split("?")[0].endswith(ext) for ext in [".mp4", ".avi", ".mov", ".mkv", ".webm"]):
            path = download_video_from_url(url)
            return path, "Video URL"
        return url, "Video stream URL"

    raise RuntimeError("Nguồn video không hợp lệ.")



def open_video_safely(path):
    cap = cv2.VideoCapture(path)
    if not cap.isOpened():
        raise RuntimeError("Không mở được video. Hãy dùng file MP4 chuẩn H.264.")

    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps <= 0 or fps > 120:
        fps = 25

    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH) or 0)
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT) or 0)
    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)

    first_frame = None
    for _ in range(60):
        ok, frame = cap.read()
        if ok and frame is not None and frame.size > 0:
            first_frame = frame
            break

    if first_frame is None:
        cap.release()
        raise RuntimeError("Video không có frame hợp lệ hoặc codec không hỗ trợ. Hãy xuất lại video dạng MP4 H.264.")

    h2, w2 = first_frame.shape[:2]
    if width <= 0:
        width = w2
    if height <= 0:
        height = h2

    return cap, first_frame, fps, width, height, total_frames


def open_camera_safely(source):
    cap = cv2.VideoCapture(source)
    if not cap.isOpened():
        raise RuntimeError("Không mở được camera. Kiểm tra webcam, link RTSP/HTTP, user/password hoặc cùng mạng LAN.")

    ok, frame = cap.read()
    if not ok or frame is None or frame.size == 0:
        cap.release()
        raise RuntimeError("Camera không trả về hình ảnh hợp lệ. Hãy kiểm tra lại nguồn camera.")

    return cap, frame


def draw_red_banner(frame, state):
    if state == "Normal Activity":
        return

    h, w = frame.shape[:2]
    banner_h = max(42, int(h * 0.08))
    overlay = frame.copy()
    cv2.rectangle(overlay, (0, 0), (w, banner_h), (0, 0, 220), -1)
    cv2.addWeighted(overlay, 0.82, frame, 0.18, 0, frame)

    text = "RED ALERT: " + get_state_short(state, current_context_name())
    font = cv2.FONT_HERSHEY_SIMPLEX
    scale = max(0.55, min(1.0, w / 1450))
    thickness = 2
    (tw, th), _ = cv2.getTextSize(text, font, scale, thickness)
    cv2.putText(
        frame,
        text,
        (max(10, (w - tw) // 2), int((banner_h + th) / 2) - 4),
        font,
        scale,
        (255, 255, 255),
        thickness,
        cv2.LINE_AA,
    )


def draw_label(frame, state, x, y):
    text = get_state_short(state, current_context_name())
    color = STATES[state]["color"]
    h, w = frame.shape[:2]
    font = cv2.FONT_HERSHEY_SIMPLEX
    scale = max(0.48, min(0.70, w / 1500))
    thickness = 2

    (tw, th), _ = cv2.getTextSize(text, font, scale, thickness)
    x = max(5, min(x, w - tw - 35))
    y = max(th + 12, min(y, h - 12))

    cv2.rectangle(frame, (x, y - th - 12), (x + tw + 14, y + 6), color, -1)
    cv2.putText(frame, text, (x + 7, y - 5), font, scale, (255, 255, 255), thickness, cv2.LINE_AA)


def draw_dashboard(frame, state, counts, idx):
    h, w = frame.shape[:2]
    x1, y1 = 10, max(50, int(h * 0.09))
    x2, y2 = min(w - 10, 545), y1 + 100

    overlay = frame.copy()
    cv2.rectangle(overlay, (x1, y1), (x2, y2), (255, 255, 255), -1)
    cv2.addWeighted(overlay, 0.75, frame, 0.25, 0, frame)

    cv2.rectangle(frame, (x1, y1), (x2, y2), STATES[state]["color"], 2)
    font = cv2.FONT_HERSHEY_SIMPLEX
    cv2.putText(frame, APP_NAME, (x1 + 10, y1 + 24), font, 0.52, (7, 46, 116), 1, cv2.LINE_AA)
    cv2.putText(frame, f"State: {state}", (x1 + 10, y1 + 49), font, 0.43, (25, 25, 25), 1, cv2.LINE_AA)
    cv2.putText(
        frame,
        f"Abnormal: {counts['Abnormal Behavior Warning']} | Fall: {counts['Fall Detected']} | Immediate: {counts['Immediate Check Required']}",
        (x1 + 10, y1 + 73),
        font,
        0.40,
        (60, 60, 60),
        1,
        cv2.LINE_AA,
    )
    cv2.putText(frame, f"Frame: {idx}", (x1 + 10, y1 + 94), font, 0.38, (70, 70, 70), 1, cv2.LINE_AA)


def motion_region(prev_gray, gray, sensitivity):
    diff = cv2.absdiff(prev_gray, gray)
    diff = cv2.GaussianBlur(diff, (7, 7), 0)

    _, thresh = cv2.threshold(diff, sensitivity, 255, cv2.THRESH_BINARY)

    kernel = np.ones((7, 7), np.uint8)
    thresh = cv2.morphologyEx(thresh, cv2.MORPH_CLOSE, kernel)
    thresh = cv2.dilate(thresh, kernel, iterations=2)

    contours, _ = cv2.findContours(thresh, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    valid = [c for c in contours if cv2.contourArea(c) > 500]

    if not valid:
        return None, 0.0, 0

    xs, ys, xe, ye = [], [], [], []
    total_area = 0
    for c in valid:
        x, y, ww, hh = cv2.boundingRect(c)
        xs.append(x)
        ys.append(y)
        xe.append(x + ww)
        ye.append(y + hh)
        total_area += cv2.contourArea(c)

    h, w = gray.shape[:2]
    ratio = total_area / max(1, h * w)
    return (min(xs), min(ys), max(xe), max(ye)), ratio, len(valid)


def decide_state(bbox, ratio, regions, shape, abnormal_th, fight_th, fall_hold, immediate_hold, fall_streak, abnormal_streak):
    if bbox is None:
        return "Normal Activity", 0, max(0, abnormal_streak - 1)

    h, w = shape[:2]
    x1, y1, x2, y2 = bbox
    bw = max(1, x2 - x1)
    bh = max(1, y2 - y1)

    aspect = bw / bh
    center_y = (y1 + y2) / 2 / h

    fall_like = aspect > 1.35 and center_y > 0.52
    fighting_like = ratio > fight_th or (regions >= 2 and ratio > abnormal_th)
    abnormal_like = ratio > abnormal_th

    fall_streak = fall_streak + 1 if fall_like else max(0, fall_streak - 1)
    abnormal_streak = abnormal_streak + 1 if fighting_like else max(0, abnormal_streak - 1)

    if fall_streak >= immediate_hold:
        return "Immediate Check Required", fall_streak, abnormal_streak
    if fall_streak >= fall_hold:
        return "Fall Detected", fall_streak, abnormal_streak
    if abnormal_streak >= 12:
        return "Teacher Check Required", fall_streak, abnormal_streak
    if fighting_like or abnormal_like:
        return "Abnormal Behavior Warning", fall_streak, abnormal_streak

    return "Normal Activity", fall_streak, abnormal_streak



@st.cache_resource(show_spinner=False)
def load_yolo_model(model_name):
    """Load YOLO model once. The first run may download the .pt file automatically."""
    if not ULTRALYTICS_AVAILABLE:
        raise RuntimeError("Chưa cài ultralytics. Hãy chạy INSTALL_FIRST.bat hoặc pip install ultralytics.")
    return YOLO(model_name)


def get_ai_models(engine):
    """Return YOLO object and/or pose models based on selected engine."""
    object_model = None
    pose_model = None
    if engine in ["YOLO person detection", "YOLO + Pose estimation"]:
        object_model = load_yolo_model("yolov8n.pt")
    if engine == "YOLO + Pose estimation":
        pose_model = load_yolo_model("yolov8n-pose.pt")
    return object_model, pose_model


def safe_xyxy(box):
    vals = box.xyxy[0].detach().cpu().numpy().astype(int).tolist()
    return tuple(vals)


def bbox_center(box):
    x1, y1, x2, y2 = box
    return ((x1 + x2) / 2.0, (y1 + y2) / 2.0)


def bbox_iou(a, b):
    ax1, ay1, ax2, ay2 = a
    bx1, by1, bx2, by2 = b
    ix1, iy1 = max(ax1, bx1), max(ay1, by1)
    ix2, iy2 = min(ax2, bx2), min(ay2, by2)
    iw, ih = max(0, ix2 - ix1), max(0, iy2 - iy1)
    inter = iw * ih
    area_a = max(1, (ax2 - ax1) * (ay2 - ay1))
    area_b = max(1, (bx2 - bx1) * (by2 - by1))
    return inter / max(1, area_a + area_b - inter)


def motion_score_in_bbox(prev_gray, gray, box):
    x1, y1, x2, y2 = box
    h, w = gray.shape[:2]
    x1, y1 = max(0, x1), max(0, y1)
    x2, y2 = min(w - 1, x2), min(h - 1, y2)
    if x2 <= x1 or y2 <= y1:
        return 0.0
    diff = cv2.absdiff(prev_gray[y1:y2, x1:x2], gray[y1:y2, x1:x2])
    return float(np.mean(diff) / 255.0)


def draw_person_box(frame, box, label, color=(37, 99, 235), highlight=False, highlight_mode="Red box + transparent overlay"):
    x1, y1, x2, y2 = [int(v) for v in box]
    h, w = frame.shape[:2]
    x1 = max(0, min(x1, w - 1))
    x2 = max(0, min(x2, w - 1))
    y1 = max(0, min(y1, h - 1))
    y2 = max(0, min(y2, h - 1))
    if x2 <= x1 or y2 <= y1:
        return

    if highlight:
        color = (0, 0, 255)
        if "overlay" in str(highlight_mode).lower() or "transparent" in str(highlight_mode).lower():
            overlay = frame.copy()
            cv2.rectangle(overlay, (x1, y1), (x2, y2), color, -1)
            cv2.addWeighted(overlay, 0.18, frame, 0.82, 0, frame)
        thickness = max(3, int(min(w, h) / 220))
        label = "PERSON - DETECTED" if "Person" in label else label
    else:
        thickness = 2

    cv2.rectangle(frame, (x1, y1), (x2, y2), color, thickness)
    label_w = min(300, max(110, len(label) * 9))
    cv2.rectangle(frame, (x1, max(0, y1 - 28)), (min(w - 1, x1 + label_w), y1), color, -1)
    cv2.putText(frame, label, (x1 + 5, max(17, y1 - 8)), cv2.FONT_HERSHEY_SIMPLEX, 0.48, (255, 255, 255), 1, cv2.LINE_AA)


def draw_pose_skeleton(frame, keypoints_xy, keypoints_conf=None, conf_th=0.25):
    # COCO-17 skeleton pairs
    pairs = [(5, 6), (5, 7), (7, 9), (6, 8), (8, 10), (5, 11), (6, 12), (11, 12), (11, 13), (13, 15), (12, 14), (14, 16)]
    for a, b in pairs:
        if a >= len(keypoints_xy) or b >= len(keypoints_xy):
            continue
        if keypoints_conf is not None and (keypoints_conf[a] < conf_th or keypoints_conf[b] < conf_th):
            continue
        ax, ay = keypoints_xy[a]
        bx, by = keypoints_xy[b]
        if ax <= 0 or ay <= 0 or bx <= 0 or by <= 0:
            continue
        cv2.line(frame, (int(ax), int(ay)), (int(bx), int(by)), (30, 144, 255), 2, cv2.LINE_AA)
    for i, p in enumerate(keypoints_xy):
        if keypoints_conf is not None and keypoints_conf[i] < conf_th:
            continue
        x, y = p
        if x > 0 and y > 0:
            cv2.circle(frame, (int(x), int(y)), 3, (255, 255, 255), -1, cv2.LINE_AA)
            cv2.circle(frame, (int(x), int(y)), 3, (30, 144, 255), 1, cv2.LINE_AA)


def valid_keypoint(keypoints_xy, keypoints_conf, idx, conf_th=0.25):
    """Return True when a COCO keypoint exists and has enough confidence."""
    if keypoints_xy is None or idx >= len(keypoints_xy):
        return False
    x, y = keypoints_xy[idx]
    if x <= 1 or y <= 1:
        return False
    if keypoints_conf is not None and idx < len(keypoints_conf) and keypoints_conf[idx] < conf_th:
        return False
    return True


def kp(keypoints_xy, idx):
    return np.array(keypoints_xy[idx], dtype=float)


def mean_kp(keypoints_xy, indexes):
    pts = [kp(keypoints_xy, i) for i in indexes]
    return np.mean(pts, axis=0)


def box_area(box):
    x1, y1, x2, y2 = box
    return max(1, x2 - x1) * max(1, y2 - y1)


def point_to_box_distance(point, box):
    """Normalized zero distance when point is inside box, pixel distance when outside."""
    px, py = float(point[0]), float(point[1])
    x1, y1, x2, y2 = box
    dx = max(x1 - px, 0, px - x2)
    dy = max(y1 - py, 0, py - y2)
    return float(np.hypot(dx, dy))


def match_previous_person(box, prev_persons, frame_shape):
    """Match current person box to nearest previous box for simple velocity estimation."""
    if not prev_persons:
        return None
    h, w = frame_shape[:2]
    cx, cy = bbox_center(box)
    best = None
    best_d = 10**9
    for old in prev_persons:
        ocx, ocy = bbox_center(old.get('box', box))
        d = np.hypot(cx - ocx, cy - ocy) / max(1, min(w, h))
        iou_bonus = bbox_iou(box, old.get('box', box))
        score = d - 0.25 * iou_bonus
        if score < best_d:
            best_d = score
            best = old
    if best_d > 0.35:
        return None
    return best


def pose_fall_score(box, keypoints_xy=None, keypoints_conf=None, prev_box=None, frame_shape=None):
    """Improved fall score using bounding box, pose orientation, body height, and motion history.

    This is still a heuristic demo, but it is much more stable than using motion only:
    - body becomes horizontal or near-horizontal;
    - width/height ratio increases;
    - body center is low in the frame;
    - shoulder/hip/ankle geometry is consistent with lying/falling;
    - sudden box-center movement increases confidence but is not enough alone.
    """
    x1, y1, x2, y2 = box
    bw = max(1, x2 - x1)
    bh = max(1, y2 - y1)
    aspect = bw / max(1, bh)
    aspect_score = np.clip((aspect - 0.85) / 1.05, 0.0, 1.0)

    # In classroom/school camera views, fallen people usually occupy lower area.
    center_y_norm = 0.5
    if frame_shape is not None:
        h, _ = frame_shape[:2]
        center_y_norm = ((y1 + y2) / 2.0) / max(1, h)
    low_position_score = np.clip((center_y_norm - 0.45) / 0.35, 0.0, 1.0)

    torso_horizontal = 0.0
    head_low_score = 0.0
    hip_knee_line_score = 0.0
    keypoint_quality = 0.0

    if keypoints_xy is not None and len(keypoints_xy) >= 17:
        shoulder_ok = valid_keypoint(keypoints_xy, keypoints_conf, 5) and valid_keypoint(keypoints_xy, keypoints_conf, 6)
        hip_ok = valid_keypoint(keypoints_xy, keypoints_conf, 11) and valid_keypoint(keypoints_xy, keypoints_conf, 12)
        knee_ok = valid_keypoint(keypoints_xy, keypoints_conf, 13) or valid_keypoint(keypoints_xy, keypoints_conf, 14)
        ankle_ok = valid_keypoint(keypoints_xy, keypoints_conf, 15) or valid_keypoint(keypoints_xy, keypoints_conf, 16)
        head_ok = valid_keypoint(keypoints_xy, keypoints_conf, 0) or valid_keypoint(keypoints_xy, keypoints_conf, 1) or valid_keypoint(keypoints_xy, keypoints_conf, 2)

        valid_count = 0
        for idx in [0, 5, 6, 11, 12, 13, 14, 15, 16]:
            valid_count += 1 if valid_keypoint(keypoints_xy, keypoints_conf, idx, 0.20) else 0
        keypoint_quality = min(1.0, valid_count / 7.0)

        if shoulder_ok and hip_ok:
            shoulder = mean_kp(keypoints_xy, [5, 6])
            hip = mean_kp(keypoints_xy, [11, 12])
            dx = abs(float(hip[0] - shoulder[0]))
            dy = abs(float(hip[1] - shoulder[1]))
            # Standing: dy dominates. Lying/falling: dx becomes comparable/larger.
            torso_horizontal = np.clip((dx / max(1.0, dx + dy) - 0.35) / 0.35, 0.0, 1.0)

            if head_ok:
                head_candidates = []
                for hi in [0, 1, 2]:
                    if valid_keypoint(keypoints_xy, keypoints_conf, hi, 0.20):
                        head_candidates.append(kp(keypoints_xy, hi))
                if head_candidates:
                    head = np.mean(head_candidates, axis=0)
                    # If head and hips are almost same height, the person is likely horizontal.
                    head_hip_dy = abs(float(head[1] - hip[1])) / max(1, bh)
                    head_low_score = np.clip((0.75 - head_hip_dy) / 0.55, 0.0, 1.0)

        if hip_ok and (knee_ok or ankle_ok):
            lower_pts = []
            for li in [13, 14, 15, 16]:
                if valid_keypoint(keypoints_xy, keypoints_conf, li, 0.20):
                    lower_pts.append(kp(keypoints_xy, li))
            if lower_pts:
                hip = mean_kp(keypoints_xy, [11, 12])
                lower = np.mean(lower_pts, axis=0)
                dx = abs(float(lower[0] - hip[0]))
                dy = abs(float(lower[1] - hip[1]))
                hip_knee_line_score = np.clip((dx / max(1.0, dx + dy) - 0.35) / 0.35, 0.0, 1.0)

    speed_score = 0.0
    if prev_box is not None and frame_shape is not None:
        h, w = frame_shape[:2]
        cx, cy = bbox_center(box)
        pcx, pcy = bbox_center(prev_box)
        speed = np.hypot(cx - pcx, cy - pcy) / max(1, min(w, h))
        speed_score = np.clip(speed / 0.10, 0.0, 1.0)

    # Weighted score: pose geometry is dominant; speed only supports.
    score = (
        0.25 * aspect_score +
        0.25 * torso_horizontal +
        0.18 * head_low_score +
        0.12 * hip_knee_line_score +
        0.12 * low_position_score +
        0.08 * speed_score
    )

    # If pose is poor, reduce confidence so the system does not over-trust bbox shape alone.
    if keypoints_xy is not None and keypoint_quality < 0.35:
        score *= 0.78

    return float(np.clip(score, 0.0, 1.0))


def pair_proximity_score(box_a, box_b, frame_shape):
    """Score how close/touching two people are."""
    h, w = frame_shape[:2]
    ca = bbox_center(box_a)
    cb = bbox_center(box_b)
    dist = np.hypot(ca[0] - cb[0], ca[1] - cb[1])
    norm_dist = dist / max(1, min(w, h))
    iou = bbox_iou(box_a, box_b)

    area_a = box_area(box_a)
    area_b = box_area(box_b)
    size_norm = np.sqrt(max(area_a, area_b)) / max(1, min(w, h))
    close_by_distance = np.clip(1.0 - norm_dist / max(0.18, 1.15 * size_norm), 0.0, 1.0)
    return float(max(iou * 1.25, close_by_distance))


def upper_body_motion_score(person, prev_person, frame_shape):
    """Estimate rapid arm/upper-body movement using matched pose keypoints."""
    if prev_person is None:
        return 0.0
    k1 = person.get("kpts")
    k0 = prev_person.get("kpts")
    c1 = person.get("kconf")
    c0 = prev_person.get("kconf")
    if k1 is None or k0 is None:
        # fallback: bounding-box center speed
        h, w = frame_shape[:2]
        cx, cy = bbox_center(person["box"])
        pcx, pcy = bbox_center(prev_person.get("box", person["box"]))
        return float(np.clip(np.hypot(cx - pcx, cy - pcy) / max(1, min(w, h)) / 0.09, 0.0, 1.0))

    h, w = frame_shape[:2]
    speeds = []
    for idx in [5, 6, 7, 8, 9, 10]:  # shoulders, elbows, wrists
        if idx < len(k1) and idx < len(k0):
            conf_ok = True
            if c1 is not None and idx < len(c1): conf_ok = conf_ok and c1[idx] > 0.20
            if c0 is not None and idx < len(c0): conf_ok = conf_ok and c0[idx] > 0.20
            if conf_ok and k1[idx][0] > 1 and k0[idx][0] > 1:
                speeds.append(np.hypot(k1[idx][0] - k0[idx][0], k1[idx][1] - k0[idx][1]) / max(1, min(w, h)))
    if not speeds:
        return 0.0
    return float(np.clip(max(speeds) / 0.10, 0.0, 1.0))


def wrist_contact_score(person_a, person_b, frame_shape):
    """Detect whether wrists/hands of one person are near another person's body/head area."""
    k = person_a.get("kpts")
    c = person_a.get("kconf")
    if k is None:
        return 0.0
    h, w = frame_shape[:2]
    norm = max(1, min(w, h))
    best = 0.0
    target_box = person_b["box"]
    tx1, ty1, tx2, ty2 = target_box
    # upper body target is more relevant for fighting than feet contact.
    upper_target = (tx1, ty1, tx2, int(ty1 + 0.65 * (ty2 - ty1)))
    for wi in [9, 10]:
        if valid_keypoint(k, c, wi, 0.20):
            d = point_to_box_distance(kp(k, wi), upper_target) / norm
            best = max(best, float(np.clip(1.0 - d / 0.12, 0.0, 1.0)))
    return best


def enrich_persons_with_history(persons, config, frame_shape):
    """Attach matched previous person to each current detection and store current detections for next frame."""
    prev_persons = config.get("_prev_persons", [])
    for p in persons:
        prev = match_previous_person(p["box"], prev_persons, frame_shape)
        p["prev"] = prev
        p["prev_box"] = prev.get("box") if prev else None
    # Store light copy to avoid keeping large model tensors.
    config["_prev_persons"] = [
        {"box": p["box"], "kpts": p.get("kpts"), "kconf": p.get("kconf"), "conf": p.get("conf", 0.0)}
        for p in persons
    ]


def decide_state_ai(persons, gray, prev_gray, shape, config, fall_streak, abnormal_streak):
    """Optimized decision logic for school violence and fall detection.

    Key improvement: violence requires at least two persons + close interaction + motion/upper-body action + confirmation frames.
    A single moving person is no longer immediately labeled as fighting.
    """
    if not persons:
        config["_prev_persons"] = []
        return "Normal Activity", 0, max(0, abnormal_streak - 1), {
            "people": 0, "fall_score": 0.0, "fight_score": 0.0, "motion": 0.0,
            "violence_reason": "No person detected"
        }

    enrich_persons_with_history(persons, config, shape)

    fall_scores = []
    motion_scores = []
    upper_motion_scores = []
    for p in persons:
        fs = pose_fall_score(p["box"], p.get("kpts"), p.get("kconf"), p.get("prev_box"), shape)
        ms = motion_score_in_bbox(prev_gray, gray, p["box"])
        ums = upper_body_motion_score(p, p.get("prev"), shape)
        fall_scores.append(fs)
        motion_scores.append(ms)
        upper_motion_scores.append(ums)
        p["fall_score"] = fs
        p["motion_score"] = ms
        p["upper_motion_score"] = ums

    max_fall = max(fall_scores) if fall_scores else 0.0
    max_motion = max(motion_scores) if motion_scores else 0.0
    max_upper_motion = max(upper_motion_scores) if upper_motion_scores else 0.0

    fight_score = 0.0
    violence_reason = "No close aggressive interaction"
    if len(persons) >= 2:
        for i in range(len(persons)):
            for j in range(i + 1, len(persons)):
                pa, pb = persons[i], persons[j]
                prox = pair_proximity_score(pa["box"], pb["box"], shape)
                overlap = bbox_iou(pa["box"], pb["box"])
                local_motion = max(pa.get("motion_score", 0.0), pb.get("motion_score", 0.0))
                upper_motion = max(pa.get("upper_motion_score", 0.0), pb.get("upper_motion_score", 0.0))
                contact = max(wrist_contact_score(pa, pb, shape), wrist_contact_score(pb, pa, shape))

                # More precise violence score: close people alone are not enough.
                motion_component = np.clip(local_motion / max(0.01, config["ai_motion_threshold"]), 0.0, 1.0)
                interaction_component = max(prox, min(1.0, overlap * 2.0), contact)
                action_component = max(upper_motion, motion_component * 0.75)
                pair_score = 0.42 * interaction_component + 0.38 * action_component + 0.20 * contact

                if pair_score > fight_score:
                    fight_score = float(np.clip(pair_score, 0.0, 1.0))
                    violence_reason = f"close={prox:.2f}, contact={contact:.2f}, upper_motion={upper_motion:.2f}, local_motion={local_motion:.3f}"

    fall_like = max_fall >= config["fall_score_threshold"]
    fighting_like = (
        len(persons) >= 2 and
        fight_score >= config["fight_score_threshold"] and
        (max_motion >= config["ai_motion_threshold"] * 0.40 or max_upper_motion >= 0.38)
    )

    # Teacher-check is for suspicious movement, but not enough evidence for violence.
    suspicious_single_motion = max_motion >= config["ai_motion_threshold"] * 1.45 and len(persons) == 1

    fall_streak = fall_streak + 1 if fall_like else max(0, fall_streak - 1)
    abnormal_streak = abnormal_streak + 1 if fighting_like else max(0, abnormal_streak - 1)

    if fall_streak >= config["immediate_hold_frames"]:
        state = "Immediate Check Required"
    elif fall_streak >= config["fall_hold_frames"]:
        state = "Fall Detected"
    elif abnormal_streak >= config.get("teacher_hold_frames", 12):
        state = "Teacher Check Required"
    elif abnormal_streak >= config.get("fight_hold_frames", 4):
        state = "Abnormal Behavior Warning"
    elif suspicious_single_motion:
        state = "Teacher Check Required"
    else:
        state = "Normal Activity"

    info = {
        "people": len(persons),
        "fall_score": max_fall,
        "fight_score": fight_score,
        "motion": max_motion,
        "upper_motion": max_upper_motion,
        "violence_reason": violence_reason,
    }
    return state, fall_streak, abnormal_streak, info


def analyze_and_draw_frame_ai(frame, prev_gray, idx, counts, config, fall_streak, abnormal_streak, event_source="Video"):
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    object_model, pose_model = get_ai_models(config["engine"])
    persons = []

    if pose_model is not None:
        results = pose_model.predict(frame, imgsz=config["imgsz"], conf=config["conf"], verbose=False)
        res = results[0]
        boxes = res.boxes if res.boxes is not None else []
        keypoints = res.keypoints if res.keypoints is not None else None
        for i, box in enumerate(boxes):
            cls_id = int(box.cls[0].item()) if box.cls is not None else -1
            if cls_id != 0:
                continue
            xyxy = safe_xyxy(box)
            score = float(box.conf[0].item()) if box.conf is not None else 0.0
            kpts_xy, kpts_conf = None, None
            if keypoints is not None:
                try:
                    kpts_xy = keypoints.xy[i].detach().cpu().numpy()
                    kpts_conf = keypoints.conf[i].detach().cpu().numpy() if keypoints.conf is not None else None
                except Exception:
                    kpts_xy, kpts_conf = None, None
            persons.append({"box": xyxy, "conf": score, "kpts": kpts_xy, "kconf": kpts_conf})
    elif object_model is not None:
        results = object_model.predict(frame, imgsz=config["imgsz"], conf=config["conf"], classes=[0], verbose=False)
        res = results[0]
        boxes = res.boxes if res.boxes is not None else []
        for box in boxes:
            xyxy = safe_xyxy(box)
            score = float(box.conf[0].item()) if box.conf is not None else 0.0
            persons.append({"box": xyxy, "conf": score})

    state, fall_streak, abnormal_streak, info = decide_state_ai(persons, gray, prev_gray, frame.shape, config, fall_streak, abnormal_streak)
    counts[state] += 1
    counts["total"] = idx

    for person_idx, p in enumerate(persons, start=1):
        color = STATES[state]["color"] if state != "Normal Activity" else (37, 99, 235)
        label = f"PERSON #{person_idx} {p['conf']:.2f}" if config.get("person_highlight", True) else f"Person {p['conf']:.2f}"
        fs = p.get("fall_score", pose_fall_score(p["box"], p.get("kpts"), p.get("kconf"), p.get("prev_box"), frame.shape))
        if fs >= config["fall_score_threshold"]:
            label += f" | Fall score {fs:.2f}"
        draw_person_box(
            frame,
            p["box"],
            label,
            color,
            highlight=config.get("person_highlight", True),
            highlight_mode=config.get("person_highlight_mode", "Red box + transparent overlay"),
        )
        if p.get("kpts") is not None:
            draw_pose_skeleton(frame, p["kpts"], p.get("kconf"))

    event = None
    if state != "Normal Activity":
        event = {
            "Thời gian": time.strftime("%H:%M:%S"),
            "Nguồn": event_source,
            "Bối cảnh": config.get("application_context", current_context_name()),
            "Frame": idx,
            "Trạng thái": state,
            "Mô tả": get_state_vi(state, config.get("application_context", current_context_name())),
            "Số người": info["people"],
            "Fall score": round(float(info["fall_score"]), 3),
            "Fight score": round(float(info["fight_score"]), 3),
            "Motion score": round(float(info["motion"]), 4),
            "Upper motion": round(float(info.get("upper_motion", 0.0)), 3),
            "Lý do AI": info.get("violence_reason", ""),
            "Số vùng chuyển động": "AI",
        }

    draw_red_banner(frame, state)
    draw_dashboard(frame, state, counts, idx)
    cv2.putText(
        frame,
        f"AI: {config['engine']} | People: {info['people']} | Fall: {info['fall_score']:.2f} | Violence: {info['fight_score']:.2f} | Motion: {info['motion']:.3f}",
        (18, frame.shape[0] - 22),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.43,
        (40, 40, 40),
        1,
        cv2.LINE_AA,
    )
    return frame, gray, state, event, fall_streak, abnormal_streak


def analyze_and_draw_frame(frame, prev_gray, idx, counts, config, fall_streak, abnormal_streak, event_source="Video"):
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    bbox, ratio, regions = motion_region(prev_gray, gray, config["sensitivity"])
    state, fall_streak, abnormal_streak = decide_state(
        bbox,
        ratio,
        regions,
        frame.shape,
        config["abnormal_threshold"],
        config["fighting_threshold"],
        config["fall_hold_frames"],
        config["immediate_hold_frames"],
        fall_streak,
        abnormal_streak,
    )

    counts[state] += 1
    counts["total"] = idx

    event = None
    if state != "Normal Activity":
        event = {
            "Thời gian": time.strftime("%H:%M:%S"),
            "Nguồn": event_source,
            "Bối cảnh": config.get("application_context", current_context_name()),
            "Frame": idx,
            "Trạng thái": state,
            "Mô tả": get_state_vi(state, config.get("application_context", current_context_name())),
            "Motion score": round(float(ratio), 4),
            "Số vùng chuyển động": regions,
        }

    if bbox is not None:
        x1, y1, x2, y2 = bbox
        cv2.rectangle(frame, (x1, y1), (x2, y2), STATES[state]["color"], 3 if state != "Normal Activity" else 2)
        draw_label(frame, state, x1, y1 - 8)

    draw_red_banner(frame, state)
    draw_dashboard(frame, state, counts, idx)
    cv2.putText(
        frame,
        f"Motion: {ratio:.3f} | Regions: {regions}",
        (18, frame.shape[0] - 22),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.45,
        (40, 40, 40),
        1,
        cv2.LINE_AA,
    )
    return frame, gray, state, event, fall_streak, abnormal_streak


def process_video(input_path, output_path, config):
    cap, first, fps, width, height, total = open_video_safely(input_path)

    writer = cv2.VideoWriter(output_path, cv2.VideoWriter_fourcc(*"mp4v"), fps, (width, height))
    if not writer.isOpened():
        cap.release()
        raise RuntimeError("Không tạo được video kết quả.")

    first = cv2.resize(first, (width, height))
    prev_gray = cv2.cvtColor(first, cv2.COLOR_BGR2GRAY)

    config["_prev_persons"] = []
    counts = {s: 0 for s in STATES}
    counts["total"] = 0
    events = []
    fall_streak = 0
    abnormal_streak = 0
    idx = 0

    bar = st.progress(0)
    status = st.empty()

    draw_dashboard(first, "Normal Activity", counts, idx)
    writer.write(first)

    while True:
        ok, frame = cap.read()
        if not ok or frame is None or frame.size == 0:
            break

        if frame.shape[1] != width or frame.shape[0] != height:
            frame = cv2.resize(frame, (width, height))

        idx += 1
        if config.get("engine", "Motion demo") == "Motion demo":
            frame, prev_gray, state, event, fall_streak, abnormal_streak = analyze_and_draw_frame(
                frame, prev_gray, idx, counts, config, fall_streak, abnormal_streak, event_source="Video upload"
            )
        else:
            frame, prev_gray, state, event, fall_streak, abnormal_streak = analyze_and_draw_frame_ai(
                frame, prev_gray, idx, counts, config, fall_streak, abnormal_streak, event_source="Video upload"
            )
        if event:
            events.append(event)

        writer.write(frame)

        if total:
            bar.progress(min(idx / max(1, total), 1.0))
        if idx % 25 == 0:
            status.info(f"Đang xử lý frame {idx}/{total if total else '?'}")

    cap.release()
    writer.release()

    if idx == 0:
        raise RuntimeError("Video quá ngắn hoặc không đủ dữ liệu để xử lý. Hãy dùng video dài hơn 3–5 giây.")

    bar.progress(1.0)
    status.success("Xử lý video hoàn tất.")
    return counts, events


def run_camera_realtime(source, config, duration_seconds, resize_width, max_fps):
    cap, first = open_camera_safely(source)

    if resize_width and resize_width > 0:
        h, w = first.shape[:2]
        new_h = int(h * resize_width / max(1, w))
        first = cv2.resize(first, (resize_width, new_h))

    prev_gray = cv2.cvtColor(first, cv2.COLOR_BGR2GRAY)
    config["_prev_persons"] = []
    counts = {s: 0 for s in STATES}
    counts["total"] = 0
    events = []
    fall_streak = 0
    abnormal_streak = 0
    idx = 0

    frame_area = st.empty()
    status_area = st.empty()
    metric_area = st.empty()
    bar = st.progress(0)

    start = time.time()
    delay = 1.0 / max(1, max_fps)

    while time.time() - start < duration_seconds:
        ok, frame = cap.read()
        if not ok or frame is None or frame.size == 0:
            status_area.warning("Mất tín hiệu camera, đang thử đọc lại...")
            time.sleep(0.2)
            continue

        if resize_width and resize_width > 0:
            h, w = frame.shape[:2]
            new_h = int(h * resize_width / max(1, w))
            frame = cv2.resize(frame, (resize_width, new_h))

        idx += 1
        if config.get("engine", "Motion demo") == "Motion demo":
            frame, prev_gray, state, event, fall_streak, abnormal_streak = analyze_and_draw_frame(
                frame, prev_gray, idx, counts, config, fall_streak, abnormal_streak, event_source="Camera realtime"
            )
        else:
            frame, prev_gray, state, event, fall_streak, abnormal_streak = analyze_and_draw_frame_ai(
                frame, prev_gray, idx, counts, config, fall_streak, abnormal_streak, event_source="Camera realtime"
            )
        if event:
            events.append(event)

        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        frame_area.image(rgb, channels="RGB", use_container_width=True)
        st.session_state.camera_last_frame = rgb

        metric_area.markdown(
            f"**Trạng thái hiện tại:** {STATES[state]['icon']} {state}  |  "
            f"**Frame:** {idx}  |  **Cảnh báo:** {counts.get('Abnormal Behavior Warning', 0) + counts.get('Fall Detected', 0) + counts.get('Immediate Check Required', 0)}"
        )
        bar.progress(min((time.time() - start) / duration_seconds, 1.0))
        time.sleep(delay)

    cap.release()
    bar.progress(1.0)
    status_area.success("Đã kết thúc phiên camera realtime.")
    return counts, events


def state_html(counts):
    html = ""
    for state, info in STATES.items():
        html += f"""
        <div class="state-card" style="border-left:6px solid {info['hex']}">
            <div style="font-size:24px">{info['icon']}</div>
            <div>
                <div class="state-name">{get_state_short(state, current_context_name())}</div>
                <div class="state-vi">{get_state_vi(state, current_context_name())}</div>
            </div>
            <div class="state-count" style="color:{info['hex']}">{counts.get(state,0):02d}</div>
        </div>
        """
    return html



def detection_config_ui(key_prefix="video"):
    st.markdown("**Chọn chế độ phát hiện**")
    engine_options = ["Motion demo", "YOLO person detection", "YOLO + Pose estimation"]
    engine = st.selectbox(
        "Detection engine",
        engine_options,
        index=2,
        key=f"{key_prefix}_engine",
        help="Motion demo chạy nhẹ nhất. YOLO phát hiện người. YOLO + Pose estimation chính xác hơn cho té ngã nhưng cần máy mạnh hơn.",
    )

    context_name = current_context_name()
    context = current_context()
    st.info(f"Bối cảnh: {context['icon']} {context_name} — {context['subtitle']} | Bắt buộc: phát hiện té ngã | Cảnh báo kiểm tra: Teacher Check trong trường học, Need Check ở bối cảnh khác")
    config = {"engine": engine, "application_context": context_name, "context_priority": context["priority"]}

    if engine == "Motion demo":
        sensitivity_default = int(clamp_value(28 - context.get("motion_delta", 0) * 120, 10, 60))
        abnormal_default = float(clamp_value(0.025 + context.get("motion_delta", 0) * 0.35, 0.005, 0.120))
        fighting_default = float(clamp_value(0.050 + context.get("fight_delta", 0) * 0.12, 0.010, 0.200))
        sensitivity = st.slider("Độ nhạy chuyển động", 10, 60, sensitivity_default, 1, key=f"{key_prefix}_sensitivity")
        abnormal_threshold = st.slider("Ngưỡng hành vi bất thường", 0.005, 0.120, abnormal_default, 0.005, key=f"{key_prefix}_abnormal")
        fighting_threshold = st.slider("Ngưỡng đánh nhau / chuyển động mạnh", 0.010, 0.200, fighting_default, 0.005, key=f"{key_prefix}_fight")
        fall_hold_frames = st.slider("Số frame xác nhận té ngã", 1, 15, 3, 1, key=f"{key_prefix}_fall")
        immediate_hold_frames = st.slider("Số frame cảnh báo kiểm tra ngay", 5, 60, 15, 1, key=f"{key_prefix}_immediate")
        config.update({
            "sensitivity": sensitivity,
            "abnormal_threshold": abnormal_threshold,
            "fighting_threshold": fighting_threshold,
            "fall_hold_frames": fall_hold_frames,
            "immediate_hold_frames": immediate_hold_frames,
        })
    else:
        if not ULTRALYTICS_AVAILABLE:
            st.error("Máy chưa cài ultralytics. Hãy chạy INSTALL_FIRST.bat rồi mở lại phần mềm.")
        preset = st.selectbox(
            "Preset độ chính xác",
            ["Balanced - khuyến nghị", "High precision - ít báo động giả", "High sensitivity - dễ cảnh báo hơn"],
            index=0,
            key=f"{key_prefix}_preset",
            help="High precision phù hợp camera lớp học/sân trường để giảm báo động giả. High sensitivity phù hợp demo cần bắt cảnh báo nhanh.",
        )
        if preset == "High precision - ít báo động giả":
            default_conf, default_fall, default_fight, default_motion, default_fight_hold = 0.45, 0.70, 0.76, 0.070, 6
        elif preset == "High sensitivity - dễ cảnh báo hơn":
            default_conf, default_fall, default_fight, default_motion, default_fight_hold = 0.30, 0.58, 0.64, 0.050, 3
        else:
            default_conf, default_fall, default_fight, default_motion, default_fight_hold = 0.38, 0.64, 0.70, 0.060, 4

        default_conf = float(clamp_value(default_conf + context.get("conf_delta", 0), 0.10, 0.90))
        default_fall = float(clamp_value(default_fall + context.get("fall_delta", 0), 0.30, 0.95))
        default_fight = float(clamp_value(default_fight + context.get("fight_delta", 0), 0.30, 0.95))
        default_motion = float(clamp_value(default_motion + context.get("motion_delta", 0), 0.01, 0.30))
        default_fight_hold = int(clamp_value(default_fight_hold + context.get("fight_hold_delta", 0), 1, 20))
        default_teacher_hold = int(clamp_value(12 + context.get("teacher_hold_delta", 0), 5, 40))

        conf = st.slider("Ngưỡng tin cậy YOLO", 0.10, 0.90, default_conf, 0.05, key=f"{key_prefix}_conf")
        imgsz = st.selectbox("Kích thước AI input", [320, 416, 512, 640, 768], index=3, key=f"{key_prefix}_imgsz")
        fall_score_threshold = st.slider("Ngưỡng fall score", 0.30, 0.95, default_fall, 0.05, key=f"{key_prefix}_fallscore")
        fight_score_threshold = st.slider("Ngưỡng violence/fighting score", 0.30, 0.95, default_fight, 0.05, key=f"{key_prefix}_fightscore")
        ai_motion_threshold = st.slider("Ngưỡng chuyển động trong vùng người", 0.01, 0.30, default_motion, 0.005, key=f"{key_prefix}_aimotion")
        fight_hold_frames = st.slider("Số frame xác nhận bạo lực/xô xát", 1, 20, default_fight_hold, 1, key=f"{key_prefix}_fighthold")
        fall_hold_frames = st.slider("Số frame xác nhận té ngã", 1, 30, 6, 1, key=f"{key_prefix}_fall")
        immediate_hold_frames = st.slider("Số frame cảnh báo kiểm tra ngay", 3, 60, 15, 1, key=f"{key_prefix}_immediate")
        teacher_hold_frames = st.slider("Số frame chuyển sang người giám sát kiểm tra", 5, 40, default_teacher_hold, 1, key=f"{key_prefix}_teacherhold")
        person_highlight = st.checkbox(
            "🔴 Highlight / tô đỏ người khi phát hiện",
            value=True,
            key=f"{key_prefix}_person_highlight",
            help="Khi YOLO phát hiện người, phần mềm sẽ tô đỏ/viền đỏ vùng người để dễ quan sát khi demo.",
        )
        person_highlight_mode = st.selectbox(
            "Kiểu highlight người",
            ["Red box + transparent overlay", "Red box only"],
            index=0,
            key=f"{key_prefix}_person_highlight_mode",
        )
        config.update({
            "conf": conf,
            "imgsz": imgsz,
            "fall_score_threshold": fall_score_threshold,
            "fight_score_threshold": fight_score_threshold,
            "ai_motion_threshold": ai_motion_threshold,
            "fight_hold_frames": fight_hold_frames,
            "fall_hold_frames": fall_hold_frames,
            "immediate_hold_frames": immediate_hold_frames,
            "teacher_hold_frames": teacher_hold_frames,
            "preset": preset,
            "person_highlight": person_highlight,
            "person_highlight_mode": person_highlight_mode,
        })
        st.caption("Tối ưu mới: hệ thống tự điều chỉnh theo bối cảnh đã chọn. Bạo lực/xô xát cần ít nhất 2 người, khoảng cách gần/tiếp xúc, chuyển động tay/thân mạnh và lặp lại nhiều frame. Té ngã dùng pose + dáng nằm + vị trí thấp + chuyển động trước đó.")

    return config




def author_table_html():
    return """
    <table style="width:100%; border-collapse:collapse; margin-top:12px; background:white; border-radius:14px; overflow:hidden;">
        <thead>
            <tr style="background:#EFF6FF; color:#0B2E6B;">
                <th style="border:1px solid #DDE7F5; padding:10px; text-align:center;">STT</th>
                <th style="border:1px solid #DDE7F5; padding:10px; text-align:left;">Họ và tên</th>
                <th style="border:1px solid #DDE7F5; padding:10px; text-align:center;">Ngày, tháng, năm sinh</th>
                <th style="border:1px solid #DDE7F5; padding:10px; text-align:left;">Lớp, trường</th>
            </tr>
        </thead>
        <tbody>
            <tr>
                <td style="border:1px solid #DDE7F5; padding:10px; text-align:center;">1</td>
                <td style="border:1px solid #DDE7F5; padding:10px;">Nguyễn Vũ Trâm Anh</td>
                <td style="border:1px solid #DDE7F5; padding:10px; text-align:center;">09/09/2009</td>
                <td style="border:1px solid #DDE7F5; padding:10px;">Lớp 11D3, Trường THPT Đoàn Kết</td>
            </tr>
            <tr>
                <td style="border:1px solid #DDE7F5; padding:10px; text-align:center;">2</td>
                <td style="border:1px solid #DDE7F5; padding:10px;">Phương Minh Hoàng</td>
                <td style="border:1px solid #DDE7F5; padding:10px; text-align:center;">16/02/2012</td>
                <td style="border:1px solid #DDE7F5; padding:10px;">Lớp 8A2, Trường THCS Quang Trung</td>
            </tr>
            <tr>
                <td style="border:1px solid #DDE7F5; padding:10px; text-align:center;">3</td>
                <td style="border:1px solid #DDE7F5; padding:10px;">Phạm Mỹ Tâm</td>
                <td style="border:1px solid #DDE7F5; padding:10px; text-align:center;">03/01/2012</td>
                <td style="border:1px solid #DDE7F5; padding:10px;">Trường THCS Quang Trung</td>
            </tr>
        </tbody>
    </table>
    """


def page_dashboard():
    ctx = current_context()
    counts = st.session_state.counts
    total = counts.get("total", 0)
    abnormal_total = (
        counts.get("Abnormal Behavior Warning", 0)
        + counts.get("Teacher Check Required", 0)
        + counts.get("Fall Detected", 0)
        + counts.get("Immediate Check Required", 0)
    )

    st.markdown(f"""
    <div class="hero-panel">
        <div class="hero-title">AI-Safety Monitor</div>
        <div class="hero-subtitle">
            <b>Tên chính thức của dự án:</b> HỆ THỐNG AI-SAFETY MONITOR CẢNH BÁO SỚM HÀNH VI BẤT THƯỜNG NHẰM HỖ TRỢ GIÁM SÁT AN TOÀN ĐA BỐI CẢNH<br>
            Hệ thống AI hỗ trợ giám sát an toàn từ video và camera realtime, tập trung vào phát hiện
            hành vi bất thường, xô xát và tình huống cần kiểm tra trong nhiều bối cảnh triển khai.
        </div>
        <div class="hero-tags">
            <div class="hero-tag">Commercial UI V20</div>
            <div class="hero-tag">YOLO Person Detection</div>
            <div class="hero-tag">Person Highlight</div>
            <div class="hero-tag">Fall Detection in All Contexts</div>
            <div class="hero-tag">Pose Estimation</div>
            <div class="hero-tag">Realtime Camera</div>
            <div class="hero-tag">YouTube Input</div>
            <div class="hero-tag">Video URL Input</div>
            <div class="hero-tag">Context-aware Check Label</div>
            <div class="hero-tag">Multi-context Safety</div>
            <div class="hero-tag">V2 CHECKED</div>
            <div class="hero-tag">{ctx['icon']} {current_context_name()}</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown(f"""
    <div class="dashboard-grid">
        <div class="dash-card">
            <div class="dash-icon">🎯</div>
            <div class="dash-label">Bối cảnh hiện tại</div>
            <div class="dash-value">{ctx['icon']} {current_context_name()}</div>
            <div class="dash-note">{ctx['priority']}</div>
        </div>
        <div class="dash-card">
            <div class="dash-icon">🎞️</div>
            <div class="dash-label">Tổng frame đã xử lý</div>
            <div class="dash-value">{total}</div>
            <div class="dash-note">Từ video hoặc camera realtime</div>
        </div>
        <div class="dash-card">
            <div class="dash-icon">⚠️</div>
            <div class="dash-label">Cảnh báo bất thường</div>
            <div class="dash-value">{abnormal_total}</div>
            <div class="dash-note">Bao gồm bạo lực/xô xát, té ngã, kiểm tra ngay</div>
        </div>
        <div class="dash-card">
            <div class="dash-icon">🤖</div>
            <div class="dash-label">AI Engine</div>
            <div class="dash-value">YOLO + Pose</div>
            <div class="dash-note">Có chế độ Motion demo dự phòng</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown('<div class="main-card">', unsafe_allow_html=True)
    st.markdown('<div class="page-title">✨ Điểm nổi bật của sản phẩm</div>', unsafe_allow_html=True)
    st.markdown("""
    <div class="feature-grid">
        <div class="feature-card">
            <div class="feature-title">1. Phát hiện bạo lực / xô xát</div>
            <div class="feature-text">Kết hợp phát hiện người, khoảng cách giữa nhiều người, chuyển động mạnh và xác nhận theo chuỗi frame để giảm báo động giả.</div>
        </div>
        <div class="feature-card">
            <div class="feature-title">2. Phát hiện té ngã bằng pose</div>
            <div class="feature-text">Phân tích tư thế cơ thể, trạng thái nằm ngang, vị trí thấp và chuyển động trước đó để cảnh báo té ngã trong tất cả bối cảnh.</div>
        </div>
        <div class="feature-card">
            <div class="feature-title">3. Camera realtime</div>
            <div class="feature-text">Hỗ trợ webcam, IP camera, RTSP/HTTP camera; phù hợp demo trực tiếp và mở rộng sang hệ thống camera thực tế.</div>
        </div>
        <div class="feature-card">
            <div class="feature-title">4. Đa bối cảnh ứng dụng</div>
            <div class="feature-text">Có thể chọn trường học, nhà dân, công viên, bến xe, bệnh viện, nhà máy, trung tâm thương mại, khu dân cư.</div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    st.markdown(context_badge_html(), unsafe_allow_html=True)
    
    st.markdown('<div class="main-card">', unsafe_allow_html=True)
    st.markdown('<div class="page-title">🚀 Tổng quan sản phẩm trình diễn</div>', unsafe_allow_html=True)
    st.markdown("""
    <div class="feature-grid">
        <div class="feature-card">
            <div class="feature-title">Giao diện theo chuẩn sản phẩm thương mại</div>
            <div class="feature-text">Dashboard, thẻ KPI, sidebar điều hướng, báo cáo và hiển thị realtime được thiết kế rõ ràng, tạo ấn tượng khi demo trước giám khảo.</div>
        </div>
        <div class="feature-card">
            <div class="feature-title">Sẵn sàng kết nối camera thực tế</div>
            <div class="feature-text">Hỗ trợ webcam, RTSP, HTTP và 4 camera từ đầu ghi DVR/NVR, phù hợp trình diễn mô hình ứng dụng thực tế.</div>
        </div>
        <div class="feature-card">
            <div class="feature-title">AI đa tầng</div>
            <div class="feature-text">Kết hợp YOLO phát hiện người, Pose Estimation phân tích tư thế, highlight person và cơ chế xác nhận nhiều frame để giảm cảnh báo nhầm.</div>
        </div>
        <div class="feature-card">
            <div class="feature-title">Đa bối cảnh triển khai</div>
            <div class="feature-text">Trường học, nhà dân, công viên, bến xe, bệnh viện, nhà máy, trung tâm thương mại và khu dân cư.</div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)



def page_authors():
    st.markdown('<div class="main-card">', unsafe_allow_html=True)
    st.markdown('<div class="page-title">👥 Nhóm tác giả và đơn vị</div>', unsafe_allow_html=True)

    info = st.session_state.author_info
    left, right = st.columns([1, 2], gap="large")
    with left:
        logo_path = get_logo_path()
        if logo_path:
            st.image(logo_path, width=230)
        st.markdown("""
        <div class="helpbox">
        <b>Gợi ý:</b> Có thể cập nhật thông tin nhóm tác giả ngay trên giao diện trước khi xuất báo cáo.
        </div>
        """, unsafe_allow_html=True)

    with right:
        st.markdown(f"""
        <div class="author-card">
            <div class="author-title">{info.get('project_title','AI-Safety Monitor')}</div>
            <div class="author-line"><b>Tên tiếng Anh:</b> {info.get('project_title_en', '')}</div>
            <div class="author-line"><b>Cuộc thi:</b> {CONTEST_NAME}</div>
            <div class="author-line"><b>Đơn vị:</b> {info.get('school_unit','')}</div>
            <div class="author-line"><b>Nhóm:</b> {info.get('team_name','')}</div>
            <div class="author-line"><b>Thành viên:</b><br>{'<br>'.join(info.get('authors',[]))}</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<h4 style='color:#0B2E6B; margin-top:10px;'>Danh sách nhóm tác giả</h4>", unsafe_allow_html=True)
    st.markdown(author_table_html(), unsafe_allow_html=True)

    with st.expander("✏️ Cập nhật thông tin nhóm tác giả / đơn vị", expanded=False):
        project_title = st.text_input("Tên đề tài / sản phẩm", value=info.get("project_title", ""))
        project_title_en = st.text_input("Tên tiếng Anh", value=info.get("project_title_en", ""))
        school_unit = st.text_input("Đơn vị", value=info.get("school_unit", ""))
        team_name = st.text_input("Tên nhóm", value=info.get("team_name", ""))
        authors_text = st.text_area("Danh sách tác giả / giáo viên hướng dẫn / cố vấn", value="\n".join(info.get("authors", [])), height=140)
        if st.button("💾 Lưu thông tin nhóm tác giả"):
            st.session_state.author_info = {
                "project_title": project_title,
                "project_title_en": project_title_en,
                "school_unit": school_unit,
                "team_name": team_name,
                "authors": [x.strip() for x in authors_text.splitlines() if x.strip()],
            }
            st.success("Đã cập nhật thông tin nhóm tác giả.")

    st.markdown("</div>", unsafe_allow_html=True)


def build_report_text():
    counts = st.session_state.counts
    ctx = current_context()
    info = st.session_state.get("author_info", AUTHOR_INFO)
    return f"""BÁO CÁO KẾT QUẢ DEMO
PHẦN MỀM AI-SAFETY MONITOR

{CONTEST_NAME}

1. THÔNG TIN CHUNG
- Tên đề tài / sản phẩm: {info.get('project_title','HỆ THỐNG AI-SAFETY MONITOR CẢNH BÁO SỚM HÀNH VI BẤT THƯỜNG NHẰM HỖ TRỢ GIÁM SÁT AN TOÀN ĐA BỐI CẢNH')}
- Đơn vị: {info.get('school_unit','')}
- Nhóm thực hiện: {info.get('team_name','')}
- Thành viên / hướng dẫn:
{chr(10).join(['  + ' + a for a in info.get('authors', [])])}

2. BỐI CẢNH ỨNG DỤNG
- Bối cảnh đang chọn: {current_context_name()}
- Mục tiêu: {ctx['goal']}
- Ưu tiên phát hiện: {ctx['priority']}
- Phát hiện té ngã: Bắt buộc trong mọi bối cảnh
- Vị trí camera khuyến nghị: {ctx['recommended_camera']}

3. KẾT QUẢ XỬ LÝ
- Tổng số frame đã xử lý: {counts.get('total',0)}
- Normal Activity: {counts.get('Normal Activity',0)}
- Abnormal Behavior Warning: {counts.get('Abnormal Behavior Warning',0)}
- {"Teacher Check" if is_school_context() else "Need Check"}: {counts.get('Teacher Check Required',0)}
- Fall Detected: {counts.get('Fall Detected',0)}
- Immediate Check Required: {counts.get('Immediate Check Required',0)}

4. NHẬN XÉT
Phần mềm đã xử lý dữ liệu đầu vào từ video hoặc camera realtime, hỗ trợ phát hiện người,
phân tích tư thế bằng pose estimation, cảnh báo tình huống té ngã, bạo lực/xô xát hoặc hành vi bất thường.
Khi phát hiện nguy cơ, hệ thống hiển thị cảnh báo trực tiếp trên khung hình và ghi nhận sự kiện để xuất báo cáo.
"""


def build_report_html():
    counts = st.session_state.counts
    ctx = current_context()
    info = st.session_state.get("author_info", AUTHOR_INFO)
    logo_html = get_logo_html(115)
    event_rows = ""
    for e in st.session_state.events[:80]:
        event_rows += f"<tr><td>{e.get('Thời gian','')}</td><td>{e.get('Frame','')}</td><td>{e.get('Trạng thái','')}</td><td>{e.get('Mô tả','')}</td></tr>"
    if not event_rows:
        event_rows = "<tr><td colspan='4'>Chưa có sự kiện được ghi nhận.</td></tr>"

    authors = "".join([f"<li>{a}</li>" for a in info.get("authors", [])])
    author_rows_html = """
    <tr><td>1</td><td>Nguyễn Vũ Trâm Anh</td><td>09/09/2009</td><td>Lớp 11D3, Trường THPT Đoàn Kết</td></tr>
    <tr><td>2</td><td>Phương Minh Hoàng</td><td>16/02/2012</td><td>Lớp 8A2, Trường THCS Quang Trung</td></tr>
    <tr><td>3</td><td>Phạm Mỹ Tâm</td><td>03/01/2012</td><td>Trường THCS Quang Trung</td></tr>
    """
    return f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8">
<title>Báo cáo AI-Safety Monitor</title>
<style>
body {{font-family: Arial, sans-serif; background:#F4F7FB; color:#0F172A; margin:0; padding:28px;}}
.report {{max-width:980px; margin:auto; background:white; border-radius:22px; padding:30px; box-shadow:0 12px 32px rgba(15,23,42,.10);}}
.header {{display:flex; gap:18px; align-items:center; border-bottom:3px solid #0B2E6B; padding-bottom:18px; margin-bottom:20px;}}
h1 {{color:#0B2E6B; margin:0; font-size:30px;}}
h2 {{color:#0B2E6B; border-left:6px solid #1D4ED8; padding-left:10px; margin-top:26px;}}
.subtitle {{color:#475569; margin-top:6px; line-height:1.45;}}
.badge {{display:inline-block; background:#EFF6FF; color:#0B2E6B; border:1px solid #BFDBFE; padding:7px 12px; border-radius:999px; font-weight:bold; margin-top:8px;}}
.grid {{display:grid; grid-template-columns:repeat(3,1fr); gap:12px;}}
.card {{background:#F8FBFF; border:1px solid #DDE8F6; border-radius:16px; padding:14px;}}
.label {{font-size:12px; color:#64748B; font-weight:bold;}}
.value {{font-size:26px; color:#0B2E6B; font-weight:900; margin-top:4px;}}
table {{border-collapse:collapse; width:100%; margin-top:10px;}}
th, td {{border:1px solid #DDE8F6; padding:9px; text-align:left; font-size:13px;}}
th {{background:#EFF6FF; color:#0B2E6B;}}
.footer {{margin-top:28px; color:#64748B; font-size:12px; text-align:center;}}
</style>
</head>
<body>
<div class="report">
    <div class="header">
        <div>{logo_html}</div>
        <div>
            <h1>AI-Safety Monitor</h1>
            <div class="subtitle">{info.get('project_title','AI-Safety Monitor')}</div>
            <div class="badge">{CONTEST_NAME}</div>
        </div>
    </div>

    <h2>1. Thông tin nhóm tác giả và đơn vị</h2>
    <p><b>Tên tiếng Anh:</b> {info.get('project_title_en','')}</p>
    <p><b>Đơn vị:</b> {info.get('school_unit','')}</p>
    <p><b>Nhóm thực hiện:</b> {info.get('team_name','')}</p>
    <ul>{authors}</ul>
    <table>
        <thead><tr><th>STT</th><th>Họ và tên</th><th>Ngày, tháng, năm sinh</th><th>Lớp, trường</th></tr></thead>
        <tbody>{author_rows_html}</tbody>
    </table>

    <h2>2. Bối cảnh ứng dụng</h2>
    <p><b>Bối cảnh:</b> {ctx['icon']} {current_context_name()}</p>
    <p><b>Mục tiêu:</b> {ctx['goal']}</p>
    <p><b>Ưu tiên phát hiện:</b> {ctx['priority']}</p>
    <p><b>Phát hiện té ngã:</b> Bắt buộc trong mọi bối cảnh</p>
    <p><b>Vị trí camera khuyến nghị:</b> {ctx['recommended_camera']}</p>

    <h2>3. Kết quả tổng quan</h2>
    <div class="grid">
        <div class="card"><div class="label">Tổng frame</div><div class="value">{counts.get('total',0)}</div></div>
        <div class="card"><div class="label">Bất thường</div><div class="value">{counts.get('Abnormal Behavior Warning',0)}</div></div>
        <div class="card"><div class="label">Té ngã</div><div class="value">{counts.get('Fall Detected',0)}</div></div>
        <div class="card"><div class="label">{"Teacher Check" if is_school_context() else "Need Check"}</div><div class="value">{counts.get('Teacher Check Required',0)}</div></div>
        <div class="card"><div class="label">Kiểm tra ngay</div><div class="value">{counts.get('Immediate Check Required',0)}</div></div>
        <div class="card"><div class="label">Hoạt động bình thường</div><div class="value">{counts.get('Normal Activity',0)}</div></div>
    </div>

    <h2>4. Danh sách sự kiện</h2>
    <table>
        <thead><tr><th>Thời gian</th><th>Frame</th><th>Trạng thái</th><th>Mô tả</th></tr></thead>
        <tbody>{event_rows}</tbody>
    </table>

    <h2>5. Nhận xét</h2>
    <p>Hệ thống hỗ trợ giám sát an toàn bằng thị giác máy tính, kết hợp YOLO, pose estimation,
    phân tích chuyển động và xác nhận theo chuỗi frame để cảnh báo bạo lực/xô xát, té ngã và tình huống cần kiểm tra.</p>

    <div class="footer">Báo cáo được xuất tự động từ phần mềm AI-Safety Monitor</div>
</div>
</body>
</html>"""




def process_video_dynamic(input_path, output_path, config, max_frames=0):
    """Process video using the selected detection engine."""
    cap, first, fps, width, height, total = open_video_safely(input_path)

    writer = cv2.VideoWriter(output_path, cv2.VideoWriter_fourcc(*"mp4v"), fps, (width, height))
    if not writer.isOpened():
        cap.release()
        raise RuntimeError("Không tạo được video kết quả.")

    prev_gray = cv2.cvtColor(first, cv2.COLOR_BGR2GRAY)
    counts = {s: 0 for s in STATES}
    counts["total"] = 0
    events = []
    fall_streak = 0
    abnormal_streak = 0
    idx = 0

    bar = st.progress(0)
    status = st.empty()

    first = cv2.resize(first, (width, height))
    draw_dashboard(first, "Normal Activity", counts, idx)
    writer.write(first)

    while True:
        ok, frame = cap.read()
        if not ok or frame is None or frame.size == 0:
            break

        if frame.shape[1] != width or frame.shape[0] != height:
            frame = cv2.resize(frame, (width, height))

        idx += 1
        if max_frames and idx > max_frames:
            break

        if config.get("engine") == "Motion demo":
            frame, new_gray, state, event, fall_streak, abnormal_streak = analyze_and_draw_frame(
                frame, prev_gray, idx, counts, config, fall_streak, abnormal_streak, event_source="Video"
            )
        else:
            frame, new_gray, state, event, fall_streak, abnormal_streak = analyze_and_draw_frame_ai(
                frame, prev_gray, idx, counts, config, fall_streak, abnormal_streak, event_source="Video"
            )

        if event:
            events.append(event)

        writer.write(frame)
        prev_gray = new_gray

        if total:
            bar.progress(min(idx / max(1, total), 1.0))
        if idx % 25 == 0:
            status.info(f"Đang xử lý frame {idx}/{total if total else '?'}")

    cap.release()
    writer.release()

    if idx == 0:
        raise RuntimeError("Video quá ngắn hoặc không đủ dữ liệu để xử lý.")

    bar.progress(1.0)
    status.success("Xử lý video hoàn tất.")
    return counts, events



def page_monitor():
    st.markdown('<div class="main-card">', unsafe_allow_html=True)
    st.markdown('<div class="page-title">📹 Giám sát video</div>', unsafe_allow_html=True)

    st.markdown("""
    <div class="helpbox">
    <b>Nguồn video đầu vào:</b> phần mềm hỗ trợ 3 lựa chọn: tải video từ máy tính, nhập link YouTube hoặc nhập link video trực tiếp.
    Với YouTube, máy cần có Internet; nếu thiếu yt-dlp, phần mềm sẽ tự cài hoặc yêu cầu chạy INSTALL_FIRST.bat. Với link video thường, nên dùng file MP4 hoặc stream RTSP/HTTP ổn định.
    </div>
    """, unsafe_allow_html=True)

    left, right = st.columns([2.2, 1], gap="large")

    with left:
        source_type = st.radio(
            "Chọn nguồn video đầu vào",
            ["Tải video từ máy tính", "Link YouTube", "Link video trực tiếp"],
            horizontal=True,
            key="video_source_type",
        )

        uploaded = None
        youtube_url = ""
        video_url = ""

        if source_type == "Tải video từ máy tính":
            uploaded = st.file_uploader(
                "Tải video demo lên",
                type=["mp4", "avi", "mov", "mkv", "webm"],
                help="Nên dùng video MP4 H.264, dài 10–60 giây để xử lý ổn định.",
            )
        elif source_type == "Link YouTube":
            youtube_url = st.text_input(
                "Nhập link YouTube",
                placeholder="https://www.youtube.com/watch?v=...",
                help="Phần mềm sẽ tải video bằng yt-dlp rồi xử lý. Lần đầu cần Internet.",
            )
            st.markdown(
                '<div class="small-note"><b>Lưu ý:</b> Chỉ sử dụng video có quyền sử dụng phù hợp cho mục đích demo/nghiên cứu. Nếu video quá dài, nên dùng video ngắn để xử lý nhanh.</div>',
                unsafe_allow_html=True,
            )
        else:
            video_url = st.text_input(
                "Nhập link video trực tiếp",
                placeholder="https://example.com/video.mp4 hoặc rtsp://...",
                help="Có thể dùng link file MP4/MOV/MKV hoặc stream RTSP/HTTP.",
            )
            st.code("Ví dụ: https://example.com/demo.mp4\nVí dụ RTSP: rtsp://admin:password@192.168.1.209:554/cam/realmonitor?channel=1&subtype=1")

        with st.expander("⚙️ Cấu hình phát hiện", expanded=False):
            config = detection_config_ui(key_prefix="video_input")

        if st.button("🚀 Chuẩn bị và xử lý video", type="primary"):
            try:
                with st.spinner("Đang chuẩn bị nguồn video..."):
                    input_path, input_name = prepare_video_input(
                        source_type,
                        uploaded_file=uploaded,
                        youtube_url=youtube_url,
                        video_url=video_url,
                    )

                st.session_state.last_video_name = input_name
                st.success(f"Đã chuẩn bị nguồn video: {input_name}")

                try:
                    st.write("**Video đầu vào**")
                    st.video(input_path)
                except Exception:
                    st.info("Nguồn video dạng stream có thể không xem trước được trong trình duyệt, nhưng vẫn có thể xử lý bằng OpenCV.")

                output_path = os.path.join(tempfile.gettempdir(), f"AI_Safety_Monitor_Result_{int(time.time())}.mp4")
                with st.spinner("Đang phân tích video bằng AI..."):
                    counts, events = process_video_dynamic(input_path, output_path, config)

                st.session_state.counts = counts
                st.session_state.events = events
                st.session_state.output_path = output_path
                st.session_state.history.append(
                    {
                        "Thời gian xử lý": time.strftime("%d/%m/%Y %H:%M:%S"),
                        "Tên video": input_name,
                        "Nguồn": source_type,
                        "Tổng frame": counts.get("total", 0),
                        "Bất thường": counts.get("Abnormal Behavior Warning", 0),
                        "Té ngã": counts.get("Fall Detected", 0),
                        "Kiểm tra ngay": counts.get("Immediate Check Required", 0),
                    }
                )
                st.success("Đã xử lý xong video.")
                with st.spinner("Đang tự động gửi báo cáo HTML qua email..."):
                    try:
                        auto_send_html_report_after_analysis()
                    except Exception as email_error:
                        st.error(f"Đã xử lý video xong nhưng lỗi gửi email tự động: {email_error}")
            except Exception as e:
                st.error(f"Lỗi: {e}")

        if st.session_state.output_path and os.path.exists(st.session_state.output_path):
            st.write("**Video sau xử lý**")
            st.video(st.session_state.output_path)
            with open(st.session_state.output_path, "rb") as f:
                st.download_button("⬇️ Tải video kết quả", f, "AI_Safety_Monitor_Result.mp4", "video/mp4")

    with right:
        st.markdown("### Trạng thái")
        st.markdown(state_html(st.session_state.counts), unsafe_allow_html=True)
        st.markdown(
            '<div class="small-note"><b>Gợi ý:</b> Với YouTube hoặc link video dài, nên dùng video ngắn để demo nhanh. Với camera/RTSP realtime, nên dùng menu Camera realtime hoặc 4 Camera realtime.</div>',
            unsafe_allow_html=True,
        )

    st.markdown("</div>", unsafe_allow_html=True)


def page_camera_realtime():
    st.markdown('<div class="main-card">', unsafe_allow_html=True)
    st.markdown('<div class="page-title">🎥 Camera realtime</div>', unsafe_allow_html=True)
    st.markdown(context_badge_html(), unsafe_allow_html=True)

    left, right = st.columns([2.2, 1], gap="large")

    with left:
        st.markdown("#### 1. Chọn nguồn camera")
        camera_mode = st.radio(
            "Nguồn hình ảnh",
            ["Webcam trên máy tính", "Camera IP / RTSP / HTTP"],
            horizontal=True,
        )

        if camera_mode == "Webcam trên máy tính":
            webcam_index = st.number_input("Chỉ số webcam", min_value=0, max_value=10, value=0, step=1)
            camera_source = int(webcam_index)
            st.caption("Thông thường webcam mặc định là 0. Camera USB thứ hai thường là 1.")
        else:
            rtsp_url = st.text_input(
                "Link camera",
                value="rtsp://username:password@192.168.1.10:554/stream1",
                help="Có thể dùng RTSP từ đầu ghi/camera IP hoặc link HTTP video stream.",
            )
            camera_source = rtsp_url.strip()
            st.caption("Ví dụ RTSP thường có dạng: rtsp://user:password@IP:554/stream1")

        st.markdown("#### 2. Cấu hình realtime")
        duration_seconds = st.slider("Thời lượng chạy demo realtime", 5, 300, 30, 5)
        resize_width = st.selectbox("Kích thước xử lý", [480, 640, 800, 960, 1280], index=1)
        max_fps = st.slider("FPS hiển thị tối đa", 1, 30, 10, 1)

        with st.expander("⚙️ Cấu hình phát hiện", expanded=False):
            config = detection_config_ui("camera")

        c1, c2 = st.columns(2)
        start_btn = c1.button("▶️ Bắt đầu camera realtime", type="primary")
        reset_btn = c2.button("🔄 Xóa kết quả phiên trước")

        if reset_btn:
            reset_detection_session()
            st.success("Đã xóa kết quả phiên trước.")

        if start_btn:
            try:
                counts, events = run_camera_realtime(camera_source, config, duration_seconds, resize_width, max_fps)
                st.session_state.counts = counts
                st.session_state.events = events
                st.session_state.history.append(
                    {
                        "Thời gian xử lý": time.strftime("%d/%m/%Y %H:%M:%S"),
                        "Nguồn": "Camera realtime",
                        "Bối cảnh": current_context_name(),
                        "Tên video": str(camera_source),
                        "Tổng frame": counts.get("total", 0),
                        "Bất thường": counts.get("Abnormal Behavior Warning", 0),
                        "Té ngã": counts.get("Fall Detected", 0),
                        "Kiểm tra ngay": counts.get("Immediate Check Required", 0),
                    }
                )
                st.success("Đã lưu kết quả camera realtime vào trang Sự kiện / Báo cáo.")
            except Exception as e:
                st.error(f"Lỗi camera: {e}")

        st.markdown(
            '<div class="small-note"><b>Ghi chú kỹ thuật:</b> Với Streamlit, chế độ realtime chạy theo thời lượng demo được chọn. Nếu dùng camera IP, máy tính cần cùng mạng LAN hoặc truy cập được tới link RTSP/HTTP.</div>',
            unsafe_allow_html=True,
        )

    with right:
        st.markdown("### Trạng thái")
        st.markdown(state_html(st.session_state.counts), unsafe_allow_html=True)
        st.markdown(
            '<div class="helpbox"><b>Gợi ý cấu hình RTSP:</b><br>• Kiểm tra IP camera/đầu ghi<br>• Kiểm tra port RTSP, thường là 554<br>• Kiểm tra username/password<br>• Thử bằng VLC trước khi chạy app</div>',
            unsafe_allow_html=True,
        )

    st.markdown("</div>", unsafe_allow_html=True)



def page_application_contexts():
    st.markdown('<div class="main-card">', unsafe_allow_html=True)
    st.markdown('<div class="page-title">🌐 Bối cảnh ứng dụng</div>', unsafe_allow_html=True)
    st.markdown("""
    <div class="helpbox">
    Phần mềm được phát triển theo hướng <b>nền tảng AI-Safety Monitor đa bối cảnh</b>.
    Tùy theo môi trường triển khai, hệ thống sẽ tự gợi ý ngưỡng phát hiện, ưu tiên cảnh báo và nội dung báo cáo để tăng tính thực tiễn. Trong mọi bối cảnh, chức năng phát hiện té ngã luôn được duy trì như một chức năng bắt buộc.
    </div>
    """, unsafe_allow_html=True)

    selected = st.selectbox(
        "Chọn bối cảnh triển khai",
        list(APPLICATION_CONTEXTS.keys()),
        index=list(APPLICATION_CONTEXTS.keys()).index(current_context_name()) if current_context_name() in APPLICATION_CONTEXTS else 0,
        key="context_page_selector",
    )
    st.session_state.application_context = selected
    ctx = current_context()

    st.markdown(f"""
    <div class="context-hero">
        <div class="mini-card">
            <div class="mini-title">Bối cảnh đang chọn</div>
            <div class="mini-value">{ctx['icon']} {selected}</div>
        </div>
        <div class="mini-card">
            <div class="mini-title">Ưu tiên cảnh báo</div>
            <div class="mini-value">{ctx['priority']}</div>
        </div>
        <div class="mini-card">
            <div class="mini-title">AI Engine khuyến nghị</div>
            <div class="mini-value">YOLO + Pose Estimation</div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown(f"""
    <div class="helpbox">
    <b>Mô tả:</b> {ctx['subtitle']}<br>
    <b>Mục tiêu ứng dụng:</b> {ctx['goal']}<br>
    <b>Lưu ý rủi ro:</b> {ctx['risk_note']}<br>
    <b>Vị trí camera khuyến nghị:</b> {ctx['recommended_camera']}
    </div>
    """, unsafe_allow_html=True)

    rows = []
    for name, item in APPLICATION_CONTEXTS.items():
        rows.append({
            "Bối cảnh": f"{item['icon']} {name}",
            "Ứng dụng chính": item["priority"],
            "Phát hiện té ngã": "Bắt buộc",
            "Mục tiêu": item["goal"],
            "Vị trí camera khuyến nghị": item["recommended_camera"],
        })
    st.dataframe(pd.DataFrame(rows), use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)



def page_events():
    st.markdown('<div class="main-card">', unsafe_allow_html=True)
    st.markdown('<div class="page-title">📋 Sự kiện</div>', unsafe_allow_html=True)

    if st.session_state.events:
        df = pd.DataFrame(st.session_state.events)
        st.dataframe(df, use_container_width=True)
        st.download_button("⬇️ Tải danh sách sự kiện CSV", df.to_csv(index=False).encode("utf-8-sig"), "AI_Safety_Monitor_Events.csv", "text/csv")
    else:
        st.info("Chưa có sự kiện. Vui lòng xử lý video hoặc chạy camera realtime.")

    st.markdown("</div>", unsafe_allow_html=True)


def page_alerts():
    st.markdown('<div class="main-card">', unsafe_allow_html=True)
    st.markdown('<div class="page-title">🔔 Cảnh báo</div>', unsafe_allow_html=True)

    c1, c2, c3 = st.columns(3)
    c1.metric("Hành vi bất thường", st.session_state.counts.get("Abnormal Behavior Warning", 0))
    c2.metric("Té ngã", st.session_state.counts.get("Fall Detected", 0))
    check_label = "Teacher Check" if is_school_context() else "Need Check"
    c3.metric(check_label, st.session_state.counts.get("Teacher Check Required", 0))

    st.markdown(state_html(st.session_state.counts), unsafe_allow_html=True)
    st.markdown("</div>", unsafe_allow_html=True)


def page_history():
    st.markdown('<div class="main-card">', unsafe_allow_html=True)
    st.markdown('<div class="page-title">🕘 Lịch sử video / camera</div>', unsafe_allow_html=True)

    if st.session_state.history:
        st.dataframe(pd.DataFrame(st.session_state.history), use_container_width=True)
    else:
        st.info("Chưa có video hoặc camera nào được xử lý trong phiên làm việc này.")

    st.markdown("</div>", unsafe_allow_html=True)




def send_report_email(recipient_email, subject, body_text, smtp_server, smtp_port, sender_email, sender_password):
    """Send report text by email through SMTP."""
    if not recipient_email:
        raise RuntimeError("Chưa nhập email người nhận.")
    if not sender_email or not sender_password:
        raise RuntimeError("Chưa nhập email gửi hoặc mật khẩu ứng dụng.")

    msg = MIMEMultipart()
    msg["From"] = sender_email
    msg["To"] = recipient_email
    msg["Subject"] = subject
    msg.attach(MIMEText(body_text, "plain", "utf-8"))

    try:
        with smtplib.SMTP(smtp_server, int(smtp_port), timeout=30) as server:
            server.starttls()
            server.login(sender_email, str(sender_password).replace(" ", ""))
            server.send_message(msg)
    except Exception as e:
        raise RuntimeError(
            "Không gửi được email. Hãy kiểm tra SMTP server, email gửi, mật khẩu ứng dụng và Internet. "
            f"Chi tiết lỗi: {e}"
        )


def send_report_email_with_attachment(recipient_email, subject, body_text, html_content, filename, smtp_server, smtp_port, sender_email, sender_password):
    """Send report email with HTML report attached."""
    if not recipient_email:
        raise RuntimeError("Chưa nhập email người nhận.")
    if not sender_email or not sender_password:
        raise RuntimeError("Chưa nhập email gửi hoặc mật khẩu ứng dụng.")

    msg = MIMEMultipart()
    msg["From"] = sender_email
    msg["To"] = recipient_email
    msg["Subject"] = subject

    msg.attach(MIMEText(body_text, "plain", "utf-8"))

    attachment = MIMEApplication(html_content.encode("utf-8-sig"), _subtype="html")
    attachment.add_header("Content-Disposition", "attachment", filename=filename)
    msg.attach(attachment)

    try:
        with smtplib.SMTP(smtp_server, int(smtp_port), timeout=30) as server:
            server.starttls()
            server.login(sender_email, str(sender_password).replace(" ", ""))
            server.send_message(msg)
    except Exception as e:
        raise RuntimeError(
            "Không gửi được email tự động. Hãy kiểm tra SMTP server, email gửi, App Password và Internet. "
            f"Chi tiết lỗi: {e}"
        )


def auto_send_html_report_after_analysis():
    """Automatically send HTML report after video analysis finishes."""
    auto_enabled = st.session_state.get("auto_email_enabled", True)
    if "auto_email_enabled_checkbox" in st.session_state:
        auto_enabled = st.session_state.get("auto_email_enabled_checkbox", True)
        st.session_state.auto_email_enabled = auto_enabled

    if not auto_enabled:
        st.info("Chức năng tự động gửi email đang tắt.")
        return

    recipient = st.session_state.get("report_recipient_email", get_secret_value("DEFAULT_REPORT_RECIPIENT", DEFAULT_REPORT_RECIPIENT))
    sender_email = st.session_state.get("sender_email", get_secret_value("DEFAULT_SENDER_EMAIL", DEFAULT_SENDER_EMAIL))
    sender_password = st.session_state.get("sender_password", get_secret_value("DEFAULT_SENDER_APP_PASSWORD", DEFAULT_SENDER_APP_PASSWORD))
    smtp_server = st.session_state.get("smtp_server", "smtp.gmail.com")
    smtp_port = st.session_state.get("smtp_port", 587)

    if not recipient:
        st.warning("Chưa gửi email tự động vì chưa có email người nhận.")
        return
    if not sender_email or not sender_password:
        st.warning("Chưa gửi email tự động vì chưa cấu hình email gửi/App Password.")
        return

    report_text = build_report_text()
    html_report = build_report_html()

    body = (
        "Kính gửi,\n\n"
        "Hệ thống AI-Safety Monitor đã hoàn tất phân tích video.\n"
        "File báo cáo HTML có logo được đính kèm trong email này.\n\n"
        "Trân trọng,\n"
        "AI-Safety Monitor"
    )

    send_report_email_with_attachment(
        recipient_email=recipient,
        subject="Báo cáo tự động AI-Safety Monitor",
        body_text=body,
        html_content=html_report,
        filename="Bao_cao_AI_Safety_Monitor_Co_Logo.html",
        smtp_server=smtp_server,
        smtp_port=smtp_port,
        sender_email=sender_email,
        sender_password=sender_password,
    )
    st.session_state.last_auto_email_status = f"Đã tự động gửi báo cáo HTML có logo đến email: {recipient}"
    st.success(st.session_state.last_auto_email_status)


def email_report_ui(report_text):
    st.markdown("### 📧 Gửi báo cáo qua email")
    st.markdown(
        """
        <div class="helpbox">
        Chức năng này gửi nội dung báo cáo đến email người dùng đã cung cấp trước.
        Nếu dùng Gmail để gửi, cần tạo <b>App Password</b>, không dùng mật khẩu đăng nhập Gmail thông thường.
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("#### Người nhận báo cáo")
    recipient_col, save_col = st.columns([4, 1])
    with recipient_col:
        recipient = st.text_input(
            "Email người nhận",
            value=st.session_state.get("report_recipient_email", get_secret_value("DEFAULT_REPORT_RECIPIENT", DEFAULT_REPORT_RECIPIENT)),
            help="Có thể nhập email mới. Bấm Lưu email để hệ thống dùng địa chỉ này cho lần gửi thủ công và tự động.",
            key="report_recipient_email_input",
        )
    with save_col:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("💾 Lưu email", key="save_recipient_email_btn"):
            st.session_state.report_recipient_email = recipient.strip()
            current_settings = load_email_settings()
            current_settings["recipient_email"] = st.session_state.report_recipient_email
            save_email_settings(current_settings)
            st.success("Đã lưu email người nhận.")

    if recipient.strip() != st.session_state.get("report_recipient_email", DEFAULT_REPORT_RECIPIENT):
        st.info("Email người nhận đã thay đổi. Bấm **Lưu email** để dùng địa chỉ mới cho gửi tự động.")
    else:
        st.caption(f"Email đang dùng cho gửi tự động: {st.session_state.get('report_recipient_email', DEFAULT_REPORT_RECIPIENT)}")

    if st.button("💾 Lưu cấu hình email gửi", key="save_smtp_settings_btn"):
        current_settings = load_email_settings()
        current_settings["recipient_email"] = recipient.strip()
        current_settings["smtp_server"] = smtp_server
        current_settings["smtp_port"] = int(smtp_port)
        current_settings["sender_email"] = sender_email
        current_settings["sender_password"] = sender_password
        save_email_settings(current_settings)
        st.session_state.report_recipient_email = recipient.strip()
        st.session_state.smtp_server = smtp_server
        st.session_state.smtp_port = int(smtp_port)
        st.session_state.sender_email = sender_email
        st.session_state.sender_password = sender_password
        st.success("Đã lưu cấu hình email gửi.")

    st.session_state.auto_email_enabled = st.checkbox(
        "Tự động gửi báo cáo HTML sau khi phân tích video xong",
        value=st.session_state.get("auto_email_enabled", True),
        help="Khi bật, sau khi xử lý video hoàn tất, hệ thống sẽ tự gửi file báo cáo HTML có logo đến email người nhận.",
        key="auto_email_enabled_checkbox",
    )

    with st.expander("Cấu hình email gửi SMTP", expanded=False):
        smtp_server = st.text_input("SMTP server", value=st.session_state.get("smtp_server", "smtp.gmail.com"), key="smtp_server")
        smtp_port = st.number_input("SMTP port", value=int(st.session_state.get("smtp_port", 587)), min_value=1, max_value=65535, key="smtp_port")
        sender_email = st.text_input("Email dùng để gửi", value=st.session_state.get("sender_email", get_secret_value("DEFAULT_SENDER_EMAIL", DEFAULT_SENDER_EMAIL)), key="sender_email")
        sender_password = st.text_input(
            "Mật khẩu ứng dụng / App Password",
            value=st.session_state.get("sender_password", get_secret_value("DEFAULT_SENDER_APP_PASSWORD", DEFAULT_SENDER_APP_PASSWORD)),
            type="password",
            key="sender_password",
            help="Với Gmail, hãy dùng App Password 16 ký tự.",
        )

    st.session_state.auto_email_enabled = st.session_state.get("auto_email_enabled_checkbox", st.session_state.get("auto_email_enabled", True))

    if st.button("📧 Gửi báo cáo qua email", type="primary"):
        try:
            st.session_state.report_recipient_email = recipient.strip()
            current_settings = load_email_settings()
            current_settings["recipient_email"] = st.session_state.report_recipient_email
            current_settings["smtp_server"] = smtp_server
            current_settings["smtp_port"] = int(smtp_port)
            current_settings["sender_email"] = sender_email
            current_settings["sender_password"] = sender_password
            save_email_settings(current_settings)
            html_report = build_report_html()
            send_report_email_with_attachment(
                recipient_email=recipient,
                subject="Báo cáo AI-Safety Monitor",
                body_text="Kính gửi,\n\nFile báo cáo HTML có logo được đính kèm trong email này.\n\nTrân trọng,\nAI-Safety Monitor",
                html_content=html_report,
                filename="Bao_cao_AI_Safety_Monitor_Co_Logo.html",
                smtp_server=smtp_server,
                smtp_port=smtp_port,
                sender_email=sender_email,
                sender_password=sender_password,
            )
            st.success(f"Đã gửi báo cáo HTML có logo đến email: {recipient}")
        except Exception as e:
            st.error(f"Lỗi gửi email: {e}")


def page_report():
    report = build_report_text()
    html_report = build_report_html()

    st.markdown('<div class="main-card">', unsafe_allow_html=True)
    st.markdown('<div class="page-title">📑 Báo cáo</div>', unsafe_allow_html=True)

    st.markdown("""
    <div class="report-preview">
    <b>Báo cáo xuất file đã được nâng cấp:</b><br>
    • Có tên cuộc thi<br>
    • Có logo trường<br>
    • Có thông tin nhóm tác giả / đơn vị<br>
    • Có bối cảnh ứng dụng và kết quả phát hiện<br>
    • Có bảng sự kiện cảnh báo
    </div>
    """, unsafe_allow_html=True)

    st.text_area("Nội dung báo cáo TXT", report, height=360)
    c1, c2 = st.columns(2)
    with c1:
        st.download_button(
            "⬇️ Tải báo cáo TXT",
            report.encode("utf-8-sig"),
            "Bao_cao_AI_Safety_Monitor.txt",
            "text/plain",
        )
    with c2:
        st.download_button(
            "⬇️ Tải báo cáo HTML có logo",
            html_report.encode("utf-8-sig"),
            "Bao_cao_AI_Safety_Monitor_Co_Logo.html",
            "text/html",
        )
    st.markdown("---")
    email_report_ui(report)
    if st.session_state.get("last_auto_email_status"):
        st.success(st.session_state.last_auto_email_status)
    st.markdown("</div>", unsafe_allow_html=True)


def main():
    st.set_page_config(page_title=APP_NAME, page_icon="🛡️", layout="wide")
    init_state()
    css()
    sidebar()
    header()

    if st.session_state.page == "Dashboard":
        page_dashboard()
    elif st.session_state.page == "Giám sát video":
        page_monitor()
    elif st.session_state.page == "Camera realtime":
        page_camera_realtime()
    elif st.session_state.page == "Bối cảnh ứng dụng":
        page_application_contexts()
    elif st.session_state.page == "Nhóm tác giả":
        page_authors()
    elif st.session_state.page == "Sự kiện":
        page_events()
    elif st.session_state.page == "Cảnh báo":
        page_alerts()
    elif st.session_state.page == "Lịch sử video":
        page_history()
    else:
        page_report()


if __name__ == "__main__":
    main()
