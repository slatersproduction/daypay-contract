import os
import io
import zipfile
import calendar
import random
import subprocess
from itertools import combinations, product
from xml.sax.saxutils import escape as xml_escape
import streamlit as st
import re
import html
import urllib.parse
from datetime import datetime, date, timezone, timedelta
import pandas as pd
import pdfplumber


def get_version_date(default_date="261227"):
    """깃허브 마지막 커밋(수정) 날짜를 한국 시간(KST) 기준 YYMMDD로 자동 추출"""
    try:
        repo_dir = os.path.dirname(os.path.abspath(__file__))
        ts = subprocess.check_output(
            ["git", "-c", "safe.directory=*", "log", "-1", "--format=%ct"],
            cwd=repo_dir,
            stderr=subprocess.DEVNULL,
            timeout=2
        ).decode("utf-8").strip()
        if ts.isdigit():
            kst = timezone(timedelta(hours=9))
            return datetime.fromtimestamp(int(ts), tz=kst).strftime("%y%m%d")
    except Exception:
        pass
    return default_date


APP_VERSION = f"V{get_version_date('261227')}"

st.set_page_config(
    page_title=f"데이페이 계약서 자동 변환기_{APP_VERSION}",
    page_icon="🎬",
    layout="wide"
)

if "gangnam_ledger" not in st.session_state:
    st.session_state["gangnam_ledger"] = []
if "sched_seed" not in st.session_state:
    st.session_state["sched_seed"] = random.randint(1, 999999)
if "sched_raw_base" not in st.session_state:
    st.session_state["sched_raw_base"] = None
if "sched_display" not in st.session_state:
    st.session_state["sched_display"] = None
if "sched_warnings" not in st.session_state:
    st.session_state["sched_warnings"] = []
if "sched_meta_key" not in st.session_state:
    st.session_state["sched_meta_key"] = None

# 렌탈샵 데스크 콘솔 통합 테마 CSS
st.markdown(
    """
<style>
header[data-testid="stHeader"] { background: transparent !important; }
.rental-header { background: linear-gradient(135deg, #141821 0%, #1E2433 100%); border: 1px solid #2E364A; border-left: 5px solid #FF6B2C; border-radius: 12px; padding: 22px 24px; margin: 6px 0 14px 0; box-shadow: 0 8px 24px rgba(0,0,0,0.22); }
.rental-badge-row { display: flex; align-items: center; gap: 8px; margin-bottom: 12px; flex-wrap: wrap; }
.badge-console { background: rgba(255,107,44,0.16); color: #FF8A57; border: 1px solid rgba(255,107,44,0.4); font-size: 11px; font-weight: 700; letter-spacing: 0.8px; padding: 4px 10px; border-radius: 999px; line-height: 1.2; }
.badge-branch { background: rgba(59,130,246,0.15); color: #7BB2FF; border: 1px solid rgba(59,130,246,0.35); font-size: 11px; font-weight: 600; padding: 4px 10px; border-radius: 999px; line-height: 1.2; }
.badge-ready { margin-left: auto; background: rgba(16,185,129,0.14); color: #34D399; border: 1px solid rgba(16,185,129,0.35); font-size: 11px; font-weight: 700; padding: 4px 10px; border-radius: 999px; line-height: 1.2; }
.rental-title { color: #F8FAFC; font-size: 22px; font-weight: 800; margin: 0; line-height: 1.4; letter-spacing: -0.3px; }
.rental-sub { color: #94A3B8; font-size: 13.5px; margin: 6px 0 0 0; line-height: 1.5; }
div[role="radiogroup"] { background: #141821; border: 1px solid #2A3244; border-radius: 10px; padding: 8px 14px; margin-bottom: 14px; gap: 12px; }
[data-testid="stFileUploader"] { border: 1.5px dashed rgba(255,107,44,0.45); border-radius: 12px; padding: 14px 18px; background: rgba(255,107,44,0.03); }
.hud-grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; margin: 14px 0 16px 0; }
@media (max-width: 560px) { .hud-grid { grid-template-columns: 1fr; } }
.hud-card { background: #161B26; border: 1px solid #2A3244; border-radius: 10px; padding: 13px 16px; }
.hud-label { color: #8A99AD; font-size: 11px; font-weight: 700; letter-spacing: 0.6px; text-transform: uppercase; margin-bottom: 5px; }
.hud-value { color: #F1F5F9; font-size: 14.5px; font-weight: 700; line-height: 1.5; word-break: keep-all; }
.pill-gangnam { display: inline-block; background: rgba(245,158,11,0.18); color: #FBBF24; border: 1px solid rgba(245,158,11,0.45); font-size: 11.5px; font-weight: 700; padding: 2px 8px; border-radius: 6px; margin-left: 6px; }
.pill-multi { display: inline-block; background: rgba(59,130,246,0.18); color: #60A5FA; border: 1px solid rgba(59,130,246,0.4); font-size: 11.5px; font-weight: 700; padding: 2px 8px; border-radius: 6px; margin-left: 6px; }
.pill-ok { display: inline-block; background: rgba(16,185,129,0.16); color: #34D399; border: 1px solid rgba(16,185,129,0.35); font-size: 11.5px; font-weight: 700; padding: 2px 8px; border-radius: 6px; margin-left: 6px; }
.cal-btn { display: block; width: 100%; background: linear-gradient(135deg, #2563EB 0%, #1D4ED8 100%); color: #FFFFFF !important; text-align: center; text-decoration: none !important; padding: 14px 20px; border-radius: 10px; font-size: 16px; font-weight: 800; border: 1px solid #3B82F6; box-shadow: 0 4px 14px rgba(37,99,235,0.35); transition: all 0.15s ease-in-out; margin-bottom: 6px; }
.cal-btn:hover { background: linear-gradient(135deg, #3B82F6 0%, #2563EB 100%); box-shadow: 0 6px 20px rgba(59,130,246,0.5); transform: translateY(-1px); }
.cal-caption { color: #8A99AD; font-size: 12px; text-align: center; margin-bottom: 18px; }
.gn-panel { background: linear-gradient(135deg, #1A1814 0%, #231F18 100%); border: 1px solid rgba(245,158,11,0.4); border-left: 5px solid #F59E0B; border-radius: 12px; padding: 18px 22px; margin: 26px 0 14px 0; }
.gn-panel-title { color: #FDE68A; font-size: 18px; font-weight: 800; margin: 0 0 4px 0; }
.gn-panel-sub { color: #D6CFC2; font-size: 13px; margin: 0; line-height: 1.45; }
.gn-summary-bar { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 10px; background: #161B26; border: 1px solid #2E364A; border-radius: 10px; padding: 13px 18px; margin: 8px 0 14px 0; }
.gn-sum-label { color: #94A3B8; font-size: 13px; font-weight: 600; }
.gn-sum-amount { color: #FBBF24; font-size: 20px; font-weight: 800; }
textarea { font-family: "Pretendard", "Apple SD Gothic Neo", "Malgun Gothic", monospace !important; line-height: 1.55 !important; }

/* 엑셀 원본 스타일 월간 근무표 테이블 */
.sched-rule-bar { background: #161B26; border: 1px solid #2A3244; border-radius: 10px; padding: 12px 16px; margin-bottom: 14px; display: flex; gap: 10px; flex-wrap: wrap; align-items: center; font-size: 13px; color: #CBD5E1; }
.rule-chip { background: rgba(59,130,246,0.14); color: #93C5FD; border: 1px solid rgba(59,130,246,0.35); padding: 3px 1
