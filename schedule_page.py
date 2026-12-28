import calendar
import html
import itertools
import json
import os
import random
from datetime import date
import pandas as pd
import streamlit as st

STAFF_ORDER = ["이민철", "고서연", "김태호", "이진영"]
WORK_STAFF = ["고서연", "김태호", "이진영"]
WEEKDAY_KR = ["월", "화", "수", "목", "금", "토", "일"]
SHIFT_OPTIONS = ["", "오픈", "마감", "휴무"]
YEAR_OPTIONS = list(range(2025, 2036))

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SAVE_FILE = os.path.join(BASE_DIR, "saved_schedules_v2.json")
META_FILE = os.path.join(BASE_DIR, "schedule_notes_rules.json")

DEFAULT_COMMON_NOTES = (
    "• 이민철: 기본 공란 (주 1타임 빈자리 또는 대타 시에만 근무)\n"
    "• 고서연: 주 5일 출근\n"
    "• 김태호: 주 4일 출근 (매주 토요일 고정 휴무)\n"
    "• 이진영: 주 4일 출근\n"
    "• 오픈 - 마감 비율 1:1 균형 유지 / 2주 단위로 희망 휴무 반영"
)

DEFAULT_STAFF_RULES = {
    "고서연": {"weekly_days": 5, "fixed_off_weekdays": []},
    "김태호": {"weekly_days": 4, "fixed_off_weekdays": [5]},  # 5 = 토요일 항상 휴무 고정
    "이진영": {"weekly_days": 4, "fixed_off_weekdays": []}
}


def load_meta_config():
    cfg = {"common_notes": DEFAULT_COMMON_NOTES, "monthly_notes": {}, "staff_rules": DEFAULT_STAFF_RULES}
    if not os.path.exists(META_FILE):
        return cfg
    try:
        with open(META_FILE, "r", encoding="utf-8") as f:
            raw = json.load(f)
        if isinstance(raw.get("common_notes"), str):
            cfg["common_notes"] = raw["common_notes"]
        if isinstance(raw.get("monthly_notes"), dict):
            cfg["monthly_notes"] = raw["monthly_notes"]
        if isinstance(raw.get("staff_rules"), dict):
            cfg["staff_rules"] = {
                s: {
                    "weekly_days": int(raw["staff_rules"].get(s, DEFAULT_STAFF_RULES[s]).get("weekly_days", DEFAULT_STAFF_RULES[s]["weekly_days"])),
                    "fixed_off_weekdays": [int(x) for x in raw["staff_rules"].get(s, DEFAULT_STAFF_RULES[s]).get("fixed_off_weekdays", DEFAULT_STAFF_RULES[s]["fixed_off_weekdays"])]
                }
                for s in WORK_STAFF
            }
    except Exception:
        pass
    return cfg


def save_meta_config(cfg: dict):
    try:
        with open(META_FILE, "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def get_month_weeks(year: int, month: int):
    _, last_day = calendar.monthrange(year, month)
    weeks, curr = [], []
    for d in range(1, last_day + 1):
        if date(year, month, d).weekday() == 6 and curr:
            weeks.append(curr)
            curr = []
        curr.append(d)
    if curr:
        weeks.append(curr)
    return weeks


def load_all_saved_keys():
    if not os.path.exists(SAVE_FILE):
        return set()
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as f:
            return set(json.load(f).keys())
    except Exception:
        return set()


def load_saved_month(ym_key: str, year: int, month: int):
    _, last_day = calendar.monthrange(year, month)
    if not os.path.exists(SAVE_FILE):
        return None
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as f:
            store = json.load(f)
        grid = store.get(ym_key, {}).get("grid", [])
        if len(grid) != len(STAFF_ORDER) or (grid and len(grid[0]) != last_day):
            return None
        return pd.DataFrame(grid, index=STAFF_ORDER, columns=[f"{month}/{d}" for d in range(1, last_day + 1)]).fillna("").astype(str)
    except Exception:
        return None


def save_month_data(ym_key: str, df: pd.DataFrame):
    try:
        store = {}
        if os.path.exists(SAVE_FILE):
            with open(SAVE_FILE, "r", encoding="utf-8") as f:
                store = json.load(f)
        store[ym_key] = {"grid": df.fillna("").astype(str).values.tolist()}
        with open(SAVE_FILE, "w", encoding="utf-8") as f:
            json.dump(store, f, ensure_ascii=False)
    except Exception:
        pass


def parse_pasted_tsv(tsv_text: str, year: int, month: int) -> pd.DataFrame:
    _, last_day = calendar.monthrange(year, month)
    df = pd.DataFrame("", index=STAFF_ORDER, columns=[f"{month}/{d}" for d in range(1, last_day + 1)])
    for raw_line in tsv_text.splitlines():
        if not raw_line.strip():
            continue
        cells = [c.strip() for c in raw_line.split("\t")]
        for idx, cell in enumerate(cells[:2]):
            if cell in STAFF_ORDER:
                for d_i, val in enumerate(cells[idx + 1:idx + 1 + last_day]):
                    v = val.strip()
                    if v in ("오픈", "마감", "휴무") or (cell == "이민철" and v not in ("", "1")):
                        df.loc[cell, f"{month}/{d_i + 1}"] = v
                break
    return df


def generate_range_schedule(
    existing_df: pd.DataFrame, year: int, month: int,
    start_day: int, end_day: int, off_requests: dict, staff_rules: dict, seed: int = 42
) -> pd.DataFrame:
    rng = random.Random(seed)
    _, last_day = calendar.monthrange(year, month)
    df = existing_df.fillna("").astype(str).copy()
    weeks = get_month_weeks(year, month)

    merged_offs = {s: set(off_requests.get(s, [])) for s in WORK_STAFF}
    for d in range(1, last_day + 1):
        wd = date(year, month, d).weekday()
        for s in WORK_STAFF:
            if wd in staff_rules[s]["fixed_off_weekdays"]:
                merged_offs[s].add(d)

    for d in range(start_day, end_day + 1):
        col = f"{month}/{d}"
        col_vals = [df.loc[s, col].strip() for s in WORK_STAFF]
        if "오픈" not in col_vals and "마감" not in col_vals:
            for s in WORK_STAFF:
                if df.loc[s, col].strip() == "휴무":
                    merged_offs[s].add(d)

    open_cnt, close_cnt = {s: 0 for s in WORK_STAFF}, {s: 0 for s in WORK_STAFF}
    for d in range(1, last_day + 1):
        if start_day <= d <= end_day:
            continue
        col = f"{month}/{d}"
        for s in WORK_STAFF:
            v = df.loc[s, col].strip()
            if v == "오픈":
                open_cnt[s] += 1
            elif v == "마감":
                close_cnt[s] += 1

    streak = {s: 0 for s in WORK_STAFF}
    for d in range(1, start_day):
        col = f"{month}/{d}"
        for s in WORK_STAFF:
            streak[s] = streak[s] + 1 if df.loc[s, col].strip() in ("오픈", "마감") else 0

    for wk in weeks:
        target_days = [d for d in wk if start_day <= d <= end_day]
        if not target_days:
            continue

        locked_in_wk = [d for d in wk if d not in target_days and any(df.loc[s, f"{month}/{d}"].strip() in ("오픈", "마감") for s in WORK_STAFF)]
        already_worked = {s: sum(1 for d in locked_in_wk if df.loc[s, f"{month}/{d}"].strip() in ("오픈", "마감")) for s in WORK_STAFF}
        eff_L = len(target_days) + len(locked_in_wk)

        avail_map, k_map = {}, {}
        for s in WORK_STAFF:
            w_max = int(staff_rules[s]["weekly_days"])
            avail = [d for d in target_days if d not in merged_offs[s]]
            avail_map[s] = avail
            desired_total = w_max if eff_L == 7 else min(w_max, round(w_max * eff_L / 7.0))
            k_map[s] = min(len(avail), max(0, desired_total - already_worked[s]))

        if eff_L < 7:
            while sum(k_map.values()) > 2 * len(target_days):
                cand = sorted(WORK_STAFF, key=lambda s: (k_map[s], -staff_rules[s]["weekly_days"]), reverse=True)[0]
                if k_map[cand] > 0:
                    k_map[cand] -= 1
                else:
                    break
            while sum(k_map.values()) < len(target_days):
                bumped = False
                for s in sorted(WORK_STAFF, key=lambda s: staff_rules[s]["weekly_days"], reverse=True):
                    if k_map[s] < len(avail_map[s]) and (already_worked[s] + k_map[s]) < staff_rules[s]["weekly_days"]:
                        k_map[s] += 1
                        bumped = True
                        break
                if not bumped:
                    break

        wk_choices = {}
        for s in WORK_STAFF:
            combos = list(itertools.combinations(avail_map[s], k_map[s]))
            rng.shuffle(combos)
            wk_choices[s] = combos or [()]

        best_score, best_combo = None, None
        for c_ko in wk_choices["고서연"]:
            s_ko = set(c_ko)
            for c_kim in wk_choices["김태호"]:
                s_kim = set(c_kim)
                for c_lee in wk_choices["이진영"]:
                    s_lee = set(c_lee)
                    pen = 0
                    for d in target_days:
                        cnt = (d in s_ko) + (d in s_kim) + (d in s_lee)
                        if cnt == 0:
                            pen += 5000
                        elif cnt == 3:
                            pen += 1000
                        elif cnt == 1:
                            pen += 10
                    for s_nm, c_set in (("고서연", s_ko), ("김태호", s_kim), ("이진영", s_lee)):
                        st_len = streak[s_nm]
                        max_st = st_len
                        for d in target_days:
                            st_len = st_len + 1 if d in c_set else 0
                            if st_len > max_st:
                                max_st = st_len
                        if max_st > 5:
                            pen += (max_st - 5) * 30
                    if best_score is None or pen < best_score:
                        best_score = pen
                        best_combo = {"고서연": s_ko, "김태호": s_kim, "이진영": s_lee}
                        if pen == 0 or (eff_L == 7 and pen <= 10):
                            break
                if best_score is not None and (best_score == 0 or (eff_L == 7 and best_score <= 10)):
                    break
            if best_score is not None and (best_score == 0 or (eff_L == 7 and best_score <= 10)):
                break

        for d in target_days:
            col = f"{month}/{d}"
            if df.loc["이민철", col].strip() == "nan":
                df.loc["이민철", col] = ""
            workers = [s for s in WORK_STAFF if d in best_combo[s]]
            for s in WORK_STAFF:
                if s not in workers:
                    df.loc[s, col] = "휴무"
                    streak[s] = 0
                else:
                    streak[s] += 1

            if len(workers) == 2:
                s1, s2 = workers[0], workers[1]
                prev_c = f"{month}/{d - 1}" if d > 1 else None
                p1, p2 = (df.loc[s1, prev_c].strip() if prev_c else ""), (df.loc[s2, prev_c].strip() if prev_c else "")
                diff_a = abs((open_cnt[s1] + 1) - close_cnt[s1]) + abs(open_cnt[s2] - (close_cnt[s2] + 1)) + (0.35 if p1 == "마감" else 0)
                diff_b = abs(open_cnt[s1] - (close_cnt[s1] + 1)) + abs((open_cnt[s2] + 1) - close_cnt[s2]) + (0.35 if p2 == "마감" else 0)
                if diff_a < diff_b or (diff_a == diff_b and rng.random() < 0.5):
                    df.loc[s1, col], df.loc[s2, col] = "오픈", "마감"
                    open_cnt[s1] += 1
                    close_cnt[s2] += 1
                else:
                    df.loc[s1, col], df.loc[s2, col] = "마감", "오픈"
                    close_cnt[s1] += 1
                    open_cnt[s2] += 1
            elif len(workers) == 1:
                s1 = workers[0]
                if open_cnt[s1] <= close_cnt[s1]:
                    df.loc[s1, col] = "오픈"
                    open_cnt[s1] += 1
                else:
                    df.loc[s1, col] = "마감"
                    close_cnt[s1] += 1
            elif len(workers) == 3:
                ws = sorted(workers, key=lambda s: open_cnt[s] - close_cnt[s])
                df.loc[ws[0], col], df.loc[ws[1], col], df.loc[ws[2], col] = "오픈", "오픈", "마감"
                open_cnt[ws[0]] += 1
                open_cnt[ws[1]] += 1
                close_cnt[ws[2]] += 1

    for d in range(1, last_day + 1):
        wd = date(year, month, d).weekday()
        col = f"{month}/{d}"
        for s in WORK_STAFF:
            if (wd in staff_rules[s]["fixed_off_weekdays"] or d in set(off_requests.get(s, []))) and df.loc[s, col].strip() == "":
                df.loc[s, col] = "휴무"
    return df


def build_schedule_table_html(df: pd.DataFrame, year: int, month: int, hl_start: int = 0, hl_end: int = 0, notes_text: str = "") -> str:
    _, last_day = calendar.monthrange(year, month)
    bg_map = {"오픈": "#CFE2F3", "마감": "#D9EAD3", "휴무": "#F4CCCC"}
    parts = [
        '<table style="border-collapse:collapse; width:100%; min-width:1050px; font-family:Pretendard,Malgun Gothic,sans-serif; font-size:12.5px; text-align:center; color:#111827; background:#FFFFFF;">',
        f'<tr><td rowspan="2" style="border:2px solid #000; font-weight:800; font-size:13.5px; width:72px; background:#FFFFFF; color:#111827; line-height:1.25;">{str(year)[2:]}년<br>{month}월</td>'
    ]
    for d in range(1, last_day + 1):
        wd = date(year, month, d).weekday()
        lb, rb = ("2.5px solid #000" if (d == 1 or wd == 6) else "1px solid #333"), ("2.5px solid #000" if d == last_day else "1px solid #333")
        hdr_bg = "#BAE6FD" if (hl_start <= d <= hl_end) else "#E2E8F0"
        parts.append(f'<td style="border-top:2px solid #000; border-bottom:1px solid #333; border-left:{lb}; border-right:{rb}; background:{hdr_bg}; font-weight:700; padding:4px 3px;">{month}/{d}</td>')
    parts.append("</tr><tr>")

    for d in range(1, last_day + 1):
        wd = date(year, month, d).weekday()
        lb, rb = ("2.5px solid #000" if (d == 1 or wd == 6) else "1px solid #333"), ("2.5px solid #000" if d == last_day else "1px solid #333")
        wc = "#DC2626" if wd == 6 else ("#2563EB" if wd == 5 else "#111827")
        parts.append(f'<td style="border-top:1px solid #333; border-bottom:2px solid #000; border-left:{lb}; border-right:{rb}; background:#FFFFFF; color:{wc}; font-weight:700; padding:4px 3px;">{WEEKDAY_KR[wd]}</td>')
    parts.append("</tr>")

    for r_idx, staff in enumerate(df.index):
        bb = "2px solid #000" if r_idx == len(df.index) - 1 else "1px solid #333"
        parts.append(f'<tr><td style="border-left:2px solid #000; border-right:2.5px solid #000; border-top:1px solid #333; border-bottom:{bb}; font-weight:800; background:#FFFFFF; padding:6px 4px; white-space:nowrap;">{staff}</td>')
        for d in range(1, last_day + 1):
            wd = date(year, month, d).weekday()
            raw_v = df.loc[staff, f"{month}/{d}"] if f"{month}/{d}" in df.columns else ""
            val = "" if pd.isna(raw_v) or str(raw_v).strip() == "nan" else str(raw_v).strip()
            bg, fw = bg_map.get(val, "#FFFFFF"), ("700" if val in ("오픈", "마감") else "500")
            lb, rb = ("2.5px solid #000" if (d == 1 or wd == 6) else "1px solid #333"), ("2.5px solid #000" if d == last_day else "1px solid #333")
            parts.append(f'<td style="border-top:1px solid #333; border-bottom:{bb}; border-left:{lb}; border-right:{rb}; background:{bg}; font-weight:{fw}; padding:6px 2px; white-space:nowrap;">{val}</td>')
        parts.append("</tr>")
    parts.append("</table>")

    if notes_text.strip():
        safe_notes = html.escape(notes_text.strip()).replace("\n", "<br>")
        parts.append(f'<div style="margin-top:10px; padding:10px 14px; border:1px solid #CBD5E1; border-radius:6px; background:#F8FAFC; color:#1E293B; font-family:Pretendard,Malgun Gothic,sans-serif; font-size:12.5px; text-align:left; line-height:1.6;"><b>📌 참고사항</b><br>{safe_notes}</div>')
    return "".join(parts)


def build_tsv_text(df: pd.DataFrame, year: int, month: int) -> str:
    _, last_day = calendar.monthrange(year, month)
    lines = [
        "\t".join([f"{month}월"] + [f"{month}/{d}" for d in range(1, last_day + 1)]),
        "\t".join([""] + [WEEKDAY_KR[date(year, month, d).weekday()] for d in range(1, last_day + 1)])
    ]
    for staff in df.index:
        vals = [("" if pd.isna(df.loc[staff, f"{month}/{d}"]) or str(df.loc[staff, f"{month}/{d}"]).strip() == "nan" else str(df.loc[staff, f"{month}/{d}"]).strip()) for d in range(1, last_day + 1)]
        lines.append("\t".join([staff] + vals))
    return "\n".join(lines)


def _go_prev_month():
    y, m = st.session_state["sched_nav_year"], st.session_state["sched_nav_month"]
    if m == 1 and y > YEAR_OPTIONS[0]:
        st.session_state["sched_nav_year"], st.session_state["sched_nav_month"] = y - 1, 12
    elif m > 1:
        st.session_state["sched_nav_month"] = m - 1


def _go_next_month():
    y, m = st.session_state["sched_nav_year"], st.session_state["sched_nav_month"]
    if m == 12 and y < YEAR_OPTIONS[-1]:
        st.session_state["sched_nav_year"], st.session_state["sched_nav_month"] = y + 1, 1
    elif m < 12:
        st.session_state["sched_nav_month"] = m + 1


def render_schedule_page():
    st.markdown(
        """<style>
        .block-container, [data-testid='stMainBlockContainer'] { max-width: 1360px !important; }
        .ym-banner { background: linear-gradient(135deg, #172033 0%, #1E293B 100%); border: 1px solid #334155; border-left: 5px solid #3B82F6; border-radius: 10px; padding: 14px 18px; margin-bottom: 12px; display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 8px; }
        .ym-title { color: #F8FAFC; font-size: 20px; font-weight: 800; margin: 0; }
        .ym-meta { color: #93C5FD; font-size: 13px; font-weight: 600; }
        .notes-card { background: #161B26; border: 1px solid #2E364A; border-left: 4px solid #10B981; border-radius: 10px; padding: 13px 18px; margin-bottom: 10px; }
        .notes-hdr { color: #ECFDF5; font-size: 15.5px; font-weight: 800; margin: 0 0 3px 0; }
        .notes-sub { color: #94A3B8; font-size: 12.5px; margin: 0; }
        </style>""",
        unsafe_allow_html=True
    )

    meta_cfg = load_meta_config()
    staff_rules = meta_cfg["staff_rules"]

    today = date.today()
    if "sched_nav_year" not in st.session_state:
        st.session_state["sched_nav_year"] = today.year + 1 if today.month == 12 else today.year
    if "sched_nav_month" not in st.session_state:
        st.session_state["sched_nav_month"] = 1 if today.month == 12 else today.month + 1

    saved_keys = load_all_saved_keys()

    # 1. 연도 · 1월~12월 선택 컨트롤 바
    st.markdown("##### 🗓️ 근무표 연도 · 월 선택 (월별 스케줄과 참고 메모가 각각 자동 저장됩니다)")
    nav1, nav2, nav3, nav4 = st.columns([0.9, 1.2, 4.8, 0.9])
    with nav1:
        st.button("◀ 이전 달", on_click=_go_prev_month, use_container_width=True)
    with nav2:
        sel_year = int(st.selectbox("연도 선택", options=YEAR_OPTIONS, format_func=lambda y: f"📅 {y}년", key="sched_nav_year", label_visibility="collapsed"))
    with nav4:
        st.button("다음 달 ▶", on_click=_go_next_month, use_container_width=True)
    with nav3:
        sel_month = int(st.radio("월 선택", options=list(range(1, 13)), format_func=lambda m: f"{m}월✓" if f"{st.session_state['sched_nav_year']}_{m}" in saved_keys else f"{m}월", key="sched_nav_month", horizontal=True, label_visibility="collapsed"))

    _, last_day = calendar.monthrange(sel_year, sel_month)
    first_wd, last_wd = WEEKDAY_KR[date(sel_year, sel_month, 1).weekday()], WEEKDAY_KR[date(sel_year, sel_month, last_day).weekday()]
    ym_key = f"{sel_year}_{sel_month}"

    st.markdown(f'<div class="ym-banner"><p class="ym-title">📌 {sel_year}년 {sel_month}월 근무 스케줄표</p><span class="ym-meta">{sel_month}/1({first_wd}) ~ {sel_month}/{last_day}({last_wd}) · 총 {last_day}일 (✓ 표시는 저장된 달)</span></div>', unsafe_allow_html=True)

    # 2. 편하게 수정할 수 있는 참고사항 & 인원별 고정 휴무 규칙 보드
    st.markdown('<div class="notes-card"><p class="notes-hdr">📝 근무표 참고사항 &amp; 고정 근무 규칙 메모장</p><p class="notes-sub">내용을 수정하고 저장 버튼을 누르면 계속 유지되며, 하단 스케줄표 및 엑셀 다운로드 파일에 함께 첨부됩니다.</p></div>', unsafe_allow_html=True)

    nc1, nc2 = st.columns(2)
    with nc1:
        edited_common_notes = st.text_area("📌 상시 참고사항 (모든 달 공통 유지)", value=meta_cfg["common_notes"], height=130, key="common_notes_editor")
    with nc2:
        cur_month_note = meta_cfg["monthly_notes"].get(ym_key, "")
        edited_month_notes = st.text_area(f"🗓️ {sel_year}년 {sel_month}월 특이사항 / 전달 메모 (이 달에만 저장)", value=cur_month_note, placeholder=f"예: {sel_month}월 휴가 일정, 대타 메모, 공휴일 근무 등 자유롭게 작성", height=130, key=f"month_note_editor_{ym_key}")

    nb1, nb2 = st.columns([1.3, 3.7])
    with nb1:
        save_notes_clicked = st.button("💾 참고사항 저장", use_container_width=True)
    with nb2:
        include_notes_excel = st.checkbox("하단 스케줄표 및 엑셀 다운로드 파일에 참고사항 함께 표시", value=True)

    if (edited_common_notes != meta_cfg["common_notes"]) or (edited_month_notes != cur_month_note) or save_notes_clicked:
        meta_cfg["common_notes"] = edited_common_notes
        meta_cfg["monthly_notes"][ym_key] = edited_month_notes
        save_meta_config(meta_cfg)
        if save_notes_clicked:
            st.toast("참고사항이 저장되었습니다!", icon="✅")

    with st.expander("⚙️ 인원별 주간 출근일수 · 매주 고정 휴무 요일 설정 변경 (현재 기본값: 김태호 토요일 고정 휴무 · 주 5/4/4일 고정)"):
        rc1, rc2, rc3 = st.columns(3)
        new_rules = {}
        for col_ui, s_name in zip((rc1, rc2, rc3), WORK_STAFF):
            with col_ui:
                w_d = st.number_input(f"{s_name} 주간 출근일수", min_value=1, max_value=7, value=int(staff_rules[s_name]["weekly_days"]), key=f"rule_wd_{s_name}")
                f_off = st.multiselect(f"{s_name} 매주 고정 휴무 요일", options=list(range(7)), default=staff_rules[s_name]["fixed_off_weekdays"], format_func=lambda w: f"{WEEKDAY_KR[w]}요일", key=f"rule_fo_{s_name}")
                new_rules[s_name] = {"weekly_days": int(w_d), "fixed_off_weekdays": f_off}
        if new_rules != staff_rules:
            meta_cfg["staff_rules"] = new_rules
            staff_rules = new_rules
            save_meta_config(meta_cfg)
            st.success("고정 근무 규칙이 저장되었습니다! 아래 '스케줄 생성' 버튼을 누르면 바로 반영됩니다.")

    st.markdown("---")

    # 3. 2주 단위 구간 선택 및 추가 희망 휴무일 지정
    weeks = get_month_weeks(sel_year, sel_month)
    sat_days = [w[-1] for w in weeks if date(sel_year, sel_month, w[-1]).weekday() == 5]
    mid_sat = min(sat_days, key=lambda d: abs(d - 15)) if sat_days else 14
    day_labels = {d: f"{sel_month}/{d}({WEEKDAY_KR[date(sel_year, sel_month, d).weekday()]})" for d in range(1, last_day + 1)}

    opt_first = f"1️⃣ 앞 2주 ({sel_month}/1 ~ {sel_month}/{mid_sat})"
    opt_second = f"2️⃣ 뒤 2주 ({sel_month}/{mid_sat + 1} ~ {sel_month}/{last_day})"
    opt_full = f"📅 {sel_month}월 한 달 전체 ({sel_month}/1 ~ {sel_month}/{last_day})"
    opt_custom = "🎯 날짜 직접 지정"

    period_choice = st.radio("생성·변경할 기간 선택 (선택한 기간 바깥의 기존 근무는 바뀌지 않고 잠금 유지됩니다)", options=[opt_first, opt_second, opt_full, opt_custom], horizontal=True)
    if period_choice == opt_first:
        start_day, end_day = 1, mid_sat
    elif period_choice == opt_second:
        start_day, end_day = mid_sat + 1, last_day
    elif period_choice == opt_full:
        start_day, end_day = 1, last_day
    else:
        cs1, cs2 = st.columns(2)
        with cs1:
            start_day = int(st.selectbox("시작일", options=list(range(1, last_day + 1)), index=0, format_func=lambda d: day_labels[d]))
        with cs2:
            end_day = int(st.selectbox("종료일", options=list(range(start_day, last_day + 1)), index=last_day - start_day, format_func=lambda d: day_labels[d]))

    st.markdown(f"##### 📌 추가 희망 휴무일 지정 — 선택 구간: `{sel_month}/{start_day} ~ {sel_month}/{end_day}` (김태호 토요일 휴무는 모든 주 자동 고정)")
    range_days = list(range(start_day, end_day + 1))
    oc1, oc2, oc3 = st.columns(3)
    with oc1:
        off_ko = st.multiselect(f"고서연 희망 휴무 (주 {staff_rules['고서연']['weekly_days']}일 출근)", options=range_days, format_func=lambda d: day_labels[d], key=f"off_ko_{ym_key}_{start_day}_{end_day}")
    with oc2:
        off_kim = st.multiselect(f"김태호 추가 희망 휴무 (주 {staff_rules['김태호']['weekly_days']}일 · 토요일 자동휴무)", options=[d for d in range_days if date(sel_year, sel_month, d).weekday() not in staff_rules["김태호"]["fixed_off_weekdays"]], format_func=lambda d: day_labels[d], key=f"off_kim_{ym_key}_{start_day}_{end_day}")
    with oc3:
        off_lee = st.multiselect(f"이진영 희망 휴무 (주 {staff_rules['이진영']['weekly_days']}일 출근)", options=range_days, format_func=lambda d: day_labels[d], key=f"off_lee_{ym_key}_{start_day}_{end_day}")

    off_req = {"고서연": off_ko, "김태호": off_kim, "이진영": off_lee}
    state_key, latest_key, seed_key, ver_key = f"sched_df_v2_{ym_key}", f"latest_df_v2_{ym_key}", f"sched_seed_v2_{ym_key}", f"sched_ver_v2_{ym_key}"

    if seed_key not in st.session_state:
        st.session_state[seed_key] = 42
    if ver_key not in st.session_state:
        st.session_state[ver_key] = 0

    if state_key not in st.session_state:
        saved_df = load_saved_month(ym_key, sel_year, sel_month)
        if saved_df is not None:
            st.session_state[state_key], st.session_state[latest_key] = saved_df, saved_df.copy()
        else:
            empty_df = pd.DataFrame("", index=STAFF_ORDER, columns=[f"{sel_month}/{d}" for d in range(1, last_day + 1)])
            init_df = generate_range_schedule(empty_df, sel_year, sel_month, 1, mid_sat, {}, staff_rules, st.session_state[seed_key])
            st.session_state[state_key], st.session_state[latest_key] = init_df, init_df.copy()
            save_month_data(ym_key, init_df)

    b1, b2, b3 = st.columns([1.8, 1.6, 1.1])
    with b1:
        if st.button(f"✨ 선택한 기간({sel_month}/{start_day}~{sel_month}/{end_day})만 스케줄 생성", use_container_width=True, type="primary"):
            base_df = st.session_state.get(latest_key, st.session_state[state_key]).copy()
            new_df = generate_range_schedule(base_df, sel_year, sel_month, start_day, end_day, off_req, staff_rules, st.session_state[seed_key])
            st.session_state[state_key], st.session_state[latest_key] = new_df, new_df.copy()
            st.session_state[ver_key] += 1
            save_month_data(ym_key, new_df)
    with b2:
        if st.button(f"🔄 선택한 기간({sel_month}/{start_day}~{sel_month}/{end_day})만 다른 조합 재배치", use_container_width=True):
            st.session_state[seed_key] += 7
            base_df = st.session_state.get(latest_key, st.session_state[state_key]).copy()
            new_df = generate_range_schedule(base_df, sel_year, sel_month, start_day, end_day, off_req, staff_rules, st.session_state[seed_key])
            st.session_state[state_key], st.session_state[latest_key] = new_df, new_df.copy()
            st.session_state[ver_key] += 1
            save_month_data(ym_key, new_df)
    with b3:
        if st.button(f"🧹 선택 기간({sel_month}/{start_day}~{sel_month}/{end_day}) 비우기", use_container_width=True):
            base_df = st.session_state.get(latest_key, st.session_state[state_key]).copy()
            for d in range(start_day, end_day + 1):
                base_df[f"{sel_month}/{d}"] = ""
            st.session_state[state_key], st.session_state[latest_key] = base_df, base_df.copy()
            st.session_state[ver_key] += 1
            save_month_data(ym_key, base_df)

    with st.expander("📂 이전 근무표 불러오기 (엑셀·구글시트 복사 붙여넣기 또는 백업 CSV 업로드)"):
        rc_a, rc_b = st.columns(2)
        with rc_a:
            pasted_tsv = st.text_area("엑셀·구글 시트에서 기존 표(이민철~이진영 행)를 복사(Ctrl+C) 후 붙여넣기(Ctrl+V)", height=100, key=f"paste_{ym_key}")
            if st.button("📋 붙여넣은 표로 복원하기", use_container_width=True) and pasted_tsv.strip():
                restored = parse_pasted_tsv(pasted_tsv, sel_year, sel_month)
                st.session_state[state_key], st.session_state[latest_key] = restored, restored.copy()
                st.session_state[ver_key] += 1
                save_month_data(ym_key, restored)
                st.rerun()
        with rc_b:
            up_csv = st.file_uploader("또는 저장해 둔 백업 CSV 파일 업로드", type=["csv"], key=f"up_sched_{ym_key}")
            if up_csv is not None and st.button("📂 CSV 백업 파일 적용하기", use_container_width=True):
                loaded = pd.read_csv(up_csv, index_col=0).fillna("").astype(str)
                st.session_state[state_key], st.session_state[latest_key] = loaded, loaded.copy()
                st.session_state[ver_key] += 1
                save_month_data(ym_key, loaded)
                st.rerun()

    editor_key = f"editor_v2_{ym_key}_{st.session_state[ver_key]}"
    if editor_key not in st.session_state and latest_key in st.session_state:
        st.session_state[state_key] = st.session_state[latest_key].copy()

    st.markdown(f"##### ✏️ {sel_year}년 {sel_month}월 스케줄 직접 수정 (칸 클릭으로 오픈 · 마감 · 휴무 · 공란 변경 / 이민철 대타 입력)")
    col_cfg = {f"{sel_month}/{d}": st.column_config.SelectboxColumn(day_labels[d], options=SHIFT_OPTIONS, width="small") for d in range(1, last_day + 1)}
    edited_df = st.data_editor(st.session_state[state_key], key=editor_key, column_config=col_cfg, use_container_width=True)
    if not edited_df.equals(st.session_state.get(latest_key)):
        st.session_state[latest_key] = edited_df.copy()
        save_month_data(ym_key, edited_df)

    combined_notes = "\n\n".join([x.strip() for x in (edited_common_notes, edited_month_notes) if x.strip()]) if include_notes_excel else ""

    st.markdown(f"##### 🖼️ {sel_year}년 {sel_month}월 최종 스케줄표 (하늘색 헤더 = 현재 선택 구간 / 회색 헤더 = 잠금 보호 구간)")
    table_html = build_schedule_table_html(edited_df, sel_year, sel_month, start_day, end_day, combined_notes)
    st.markdown(f'<div style="overflow-x:auto; background:#FFFFFF; padding:10px; border-radius:8px; border:1px solid #CBD5E1; margin-bottom:16px;">{table_html}</div>', unsafe_allow_html=True)

    stat_rows = []
    for s in STAFF_ORDER:
        rv = [("" if pd.isna(v) else str(v).strip()) for v in edited_df.loc[s].values]
        o_c, c_c, h_c = rv.count("오픈"), rv.count("마감"), rv.count("휴무")
        tot_w = o_c + c_c
        wk_breakdown = []
        for wk in weeks:
            if len(wk) == 7 and any(str(edited_df.loc[ws, f"{sel_month}/{d}"] or "").strip() in ("오픈", "마감") for ws in WORK_STAFF for d in wk):
                cnt_w = sum(1 for d in wk if str(edited_df.loc[s, f"{sel_month}/{d}"] or "").strip() in ("오픈", "마감"))
                wk_breakdown.append(f"{cnt_w}일")
        stat_rows.append({"이름": s, "총 출근": f"{tot_w}일", "주간별 출근(7일 주)": " / ".join(wk_breakdown) if wk_breakdown else "-", "오픈": f"{o_c}회", "마감": f"{c_c}회", "오픈:마감": f"{o_c} : {c_c}" if tot_w > 0 else "-", "휴무": f"{h_c}일"})

    sub_needed, unscheduled_days = [], []
    for d in range(1, last_day + 1):
        col_k = f"{sel_month}/{d}"
        dv = [("" if pd.isna(edited_df.loc[s, col_k]) else str(edited_df.loc[s, col_k]).strip()) for s in STAFF_ORDER]
        has_o, has_c = "오픈" in dv, "마감" in dv
        if not has_o and not has_c:
            if dv.count("휴무") >= 3:
                sub_needed.append(f"{day_labels[d]} : 전원 휴무 (오픈·마감 모두 비어있음)")
            else:
                unscheduled_days.append(d)
        elif not has_o or not has_c:
            sub_needed.append(f"{day_labels[d]} : {'오픈' if not has_o else '마감'} 1타임 대타 가능")

    sc1, sc2 = st.columns([1.45, 1.05])
    with sc1:
        st.markdown("##### 📊 인원별 주간 출근일수(5·4·4 확인) 및 오픈·마감 비율")
        st.dataframe(pd.DataFrame(stat_rows), use_container_width=True, hide_index=True)
    with sc2:
        st.markdown("##### 🔔 주 1타임 대타 자리 / 미생성 구간 확인")
        if sub_needed:
            st.info("주 5+4+4=13타임 배정 후 남은 **대타 가능 타임**입니다 (필요 시 이민철 행에 입력):\n\n- " + "\n- ".join(sub_needed))
        else:
            st.success("배정된 모든 근무일에 오픈·마감 인원이 모두 채워져 있습니다!")
        if unscheduled_days:
            st.caption(f"아직 생성하지 않은 뒤쪽 공란 구간: {sel_month}/{unscheduled_days[0]} ~ {sel_month}/{unscheduled_days[-1]} ({len(unscheduled_days)}일)")

    plain_html = build_schedule_table_html(edited_df, sel_year, sel_month, 1, last_day, combined_notes)
    excel_html = f"<html><head><meta charset='utf-8'></head><body>{plain_html}</body></html>".encode("utf-8-sig")
    csv_backup = edited_df.to_csv().encode("utf-8-sig")

    dl1, dl2 = st.columns(2)
    with dl1:
        st.download_button(f"📥 색상·참고사항 포함 엑셀 다운로드 ({sel_year}년_{sel_month}월_근무표.xls)", excel_html, file_name=f"{sel_year}년_{sel_month}월_근무표.xls", mime="application/vnd.ms-excel", use_container_width=True)
    with dl2:
        st.download_button(f"💾 추후 재수정용 백업 저장 ({sel_year}년_{sel_month}월_백업.csv)", csv_backup, file_name=f"{sel_year}년_{sel_month}월_백업.csv", mime="text/csv", use_container_width=True)

    with st.expander("📋 구글 스프레드시트 / 엑셀 바로 붙여넣기용 텍스트 (Ctrl+C → Ctrl+V)"):
        st.code(build_tsv_text(edited_df, sel_year, sel_month), language=None)
