import calendar
import itertools
import json
import os
import random
from datetime import date
import pandas as pd
import streamlit as st

STAFF_ORDER = ["이민철", "고서연", "김태호", "이진영"]
WORK_STAFF = ["고서연", "김태호", "이진영"]
WEEKLY_TARGETS = {"고서연": 5, "김태호": 4, "이진영": 4}
WEEKDAY_KR = ["월", "화", "수", "목", "금", "토", "일"]
SHIFT_OPTIONS = ["", "오픈", "마감", "휴무"]
YEAR_OPTIONS = list(range(2025, 2036))
SAVE_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "saved_schedules.json")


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
    cols = [f"{month}/{d}" for d in range(1, last_day + 1)]
    if not os.path.exists(SAVE_FILE):
        return None
    try:
        with open(SAVE_FILE, "r", encoding="utf-8") as f:
            store = json.load(f)
        if ym_key not in store:
            return None
        grid = store[ym_key].get("grid", [])
        if len(grid) != len(STAFF_ORDER) or (grid and len(grid[0]) != last_day):
            return None
        return pd.DataFrame(grid, index=STAFF_ORDER, columns=cols).fillna("").astype(str)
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
    cols = [f"{month}/{d}" for d in range(1, last_day + 1)]
    df = pd.DataFrame("", index=STAFF_ORDER, columns=cols)
    for raw_line in tsv_text.splitlines():
        if not raw_line.strip():
            continue
        cells = [c.strip() for c in raw_line.split("\t")]
        for idx, cell in enumerate(cells[:2]):
            if cell in STAFF_ORDER:
                for d_i, val in enumerate(cells[idx + 1:idx + 1 + last_day]):
                    v = val.strip()
                    if v in ("오픈", "마감", "휴무"):
                        df.loc[cell, f"{month}/{d_i + 1}"] = v
                    elif cell == "이민철" and v not in ("", "1"):
                        df.loc[cell, f"{month}/{d_i + 1}"] = v
                break
    return df


def generate_range_schedule(
    existing_df: pd.DataFrame,
    year: int,
    month: int,
    start_day: int,
    end_day: int,
    off_requests: dict,
    fill_all_slots: bool = True,
    seed: int = 42
) -> pd.DataFrame:
    rng = random.Random(seed)
    _, last_day = calendar.monthrange(year, month)
    df = existing_df.fillna("").astype(str).copy()
    weeks = get_month_weeks(year, month)

    merged_offs = {s: set(off_requests.get(s, [])) for s in WORK_STAFF}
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

    cum_diff = {s: 0.0 for s in WORK_STAFF}
    for wk in weeks:
        lb = [d for d in wk if d < start_day and any(df.loc[s, f"{month}/{d}"].strip() != "" for s in WORK_STAFF)]
        if lb:
            for s in WORK_STAFF:
                w_cnt = sum(1 for d in lb if df.loc[s, f"{month}/{d}"].strip() in ("오픈", "마감"))
                cum_diff[s] += w_cnt - (WEEKLY_TARGETS[s] * len(lb) / 7.0)

    for wk in weeks:
        target_days = [d for d in wk if start_day <= d <= end_day]
        if not target_days:
            continue

        locked_in_wk = [d for d in wk if d not in target_days and any(df.loc[s, f"{month}/{d}"].strip() != "" for s in WORK_STAFF)]
        already_worked = {s: sum(1 for d in locked_in_wk if df.loc[s, f"{month}/{d}"].strip() in ("오픈", "마감")) for s in WORK_STAFF}
        eff_L = len(target_days) + len(locked_in_wk)

        day_options = {}
        for d in target_days:
            avail = [s for s in WORK_STAFF if d not in merged_offs[s]]
            if fill_all_slots:
                opts = list(itertools.combinations(avail, min(2, len(avail))))
            else:
                opts = (list(itertools.combinations(avail, 2)) + list(itertools.combinations(avail, 1))) if len(avail) >= 2 else ([(avail[0],)] if len(avail) == 1 else [()])
            rng.shuffle(opts)
            day_options[d] = opts

        desired_wk = {s: (WEEKLY_TARGETS[s] * eff_L / 7.0) - already_worked[s] for s in WORK_STAFF}
        best_cost, best_plan = None, None

        def dfs(idx, cur_counts, cur_streaks, max_streaks, chosen):
            nonlocal best_cost, best_plan
            if idx == len(target_days):
                cost = 0.0
                for s in WORK_STAFF:
                    diff = cur_counts[s] - desired_wk[s]
                    tot_wk_s = already_worked[s] + cur_counts[s]
                    if eff_L == 7 and s == "고서연" and tot_wk_s > 5:
                        cost += (tot_wk_s - 5) * 18.0
                    if eff_L == 7 and s in ("김태호", "이진영") and tot_wk_s > 5:
                        cost += (tot_wk_s - 5) * 45.0
                    if not fill_all_slots and eff_L == 7:
                        cost += abs(tot_wk_s - WEEKLY_TARGETS[s]) * 55.0
                    else:
                        cost += (diff * diff) * 12.0 + ((cum_diff[s] + diff) ** 2) * 8.0
                    if max_streaks[s] > 5:
                        cost += (max_streaks[s] - 5) * 35.0
                if not fill_all_slots:
                    cost += sum(1 for wset in chosen if len(wset) < 2) * 15.0
                if best_cost is None or cost < best_cost:
                    best_cost, best_plan = cost, list(chosen)
                return

            if not fill_all_slots and best_cost is not None and sum(1 for wset in chosen if len(wset) < 2) * 15.0 >= best_cost:
                return

            d = target_days[idx]
            for w_tuple in day_options[d]:
                w_set = set(w_tuple)
                nxt_c = {s: cur_counts[s] + (1 if s in w_set else 0) for s in WORK_STAFF}
                nxt_s = {s: (cur_streaks[s] + 1 if s in w_set else 0) for s in WORK_STAFF}
                nxt_m = {s: max(max_streaks[s], nxt_s[s]) for s in WORK_STAFF}
                chosen.append(w_set)
                dfs(idx + 1, nxt_c, nxt_s, nxt_m, chosen)
                chosen.pop()

        dfs(0, {s: 0 for s in WORK_STAFF}, dict(streak), dict(streak), [])

        for d, w_set in zip(target_days, best_plan):
            col = f"{month}/{d}"
            if df.loc["이민철", col].strip() == "nan":
                df.loc["이민철", col] = ""
            workers = [s for s in WORK_STAFF if s in w_set]
            for s in WORK_STAFF:
                if s not in w_set:
                    df.loc[s, col] = "휴무"
                    streak[s] = 0
                else:
                    streak[s] += 1

            if len(workers) == 2:
                s1, s2 = workers[0], workers[1]
                prev_c = f"{month}/{d - 1}" if d > 1 else None
                p1 = df.loc[s1, prev_c].strip() if prev_c else ""
                p2 = df.loc[s2, prev_c].strip() if prev_c else ""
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

        for s in WORK_STAFF:
            cum_diff[s] += sum(1 for w_set in best_plan if s in w_set) - desired_wk[s]

    for s in WORK_STAFF:
        for od in off_requests.get(s, []):
            if od < start_day or od > end_day:
                col = f"{month}/{od}"
                if col in df.columns and df.loc[s, col].strip() == "":
                    df.loc[s, col] = "휴무"
    return df


def build_schedule_table_html(df: pd.DataFrame, year: int, month: int, hl_start: int = 0, hl_end: int = 0) -> str:
    _, last_day = calendar.monthrange(year, month)
    bg_map = {"오픈": "#CFE2F3", "마감": "#D9EAD3", "휴무": "#F4CCCC"}
    parts = [
        '<table style="border-collapse:collapse; width:100%; min-width:1050px; font-family:Pretendard,Malgun Gothic,sans-serif; font-size:12.5px; text-align:center; color:#111827; background:#FFFFFF;">',
        "<tr>",
        f'<td rowspan="2" style="border:2px solid #000; font-weight:800; font-size:13.5px; width:72px; background:#FFFFFF; color:#111827; line-height:1.25;">{str(year)[2:]}년<br>{month}월</td>'
    ]
    for d in range(1, last_day + 1):
        wd = date(year, month, d).weekday()
        lb = "2.5px solid #000" if (d == 1 or wd == 6) else "1px solid #333"
        rb = "2.5px solid #000" if d == last_day else "1px solid #333"
        hdr_bg = "#BAE6FD" if (hl_start <= d <= hl_end) else "#E2E8F0"
        parts.append(f'<td style="border-top:2px solid #000; border-bottom:1px solid #333; border-left:{lb}; border-right:{rb}; background:{hdr_bg}; font-weight:700; padding:4px 3px;">{month}/{d}</td>')
    parts.append("</tr><tr>")

    for d in range(1, last_day + 1):
        wd = date(year, month, d).weekday()
        lb = "2.5px solid #000" if (d == 1 or wd == 6) else "1px solid #333"
        rb = "2.5px solid #000" if d == last_day else "1px solid #333"
        wc = "#DC2626" if wd == 6 else ("#2563EB" if wd == 5 else "#111827")
        parts.append(f'<td style="border-top:1px solid #333; border-bottom:2px solid #000; border-left:{lb}; border-right:{rb}; background:#FFFFFF; color:{wc}; font-weight:700; padding:4px 3px;">{WEEKDAY_KR[wd]}</td>')
    parts.append("</tr>")

    for r_idx, staff in enumerate(df.index):
        bb = "2px solid #000" if r_idx == len(df.index) - 1 else "1px solid #333"
        parts.append(f'<tr><td style="border-left:2px solid #000; border-right:2.5px solid #000; border-top:1px solid #333; border-bottom:{bb}; font-weight:800; background:#FFFFFF; padding:6px 4px; white-space:nowrap;">{staff}</td>')
        for d in range(1, last_day + 1):
            wd = date(year, month, d).weekday()
            col_key = f"{month}/{d}"
            raw_v = df.loc[staff, col_key] if col_key in df.columns else ""
            val = "" if pd.isna(raw_v) or str(raw_v).strip() == "nan" else str(raw_v).strip()
            bg = bg_map.get(val, "#FFFFFF")
            fw = "700" if val in ("오픈", "마감") else "500"
            lb = "2.5px solid #000" if (d == 1 or wd == 6) else "1px solid #333"
            rb = "2.5px solid #000" if d == last_day else "1px solid #333"
            parts.append(f'<td style="border-top:1px solid #333; border-bottom:{bb}; border-left:{lb}; border-right:{rb}; background:{bg}; font-weight:{fw}; padding:6px 2px; white-space:nowrap;">{val}</td>')
        parts.append("</tr>")

    parts.append("</table>")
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
        """
        <style>
        .block-container, [data-testid='stMainBlockContainer'] { max-width: 1360px !important; }
        .ym-banner { background: linear-gradient(135deg, #172033 0%, #1E293B 100%); border: 1px solid #334155; border-left: 5px solid #3B82F6; border-radius: 10px; padding: 14px 18px; margin-bottom: 12px; display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 8px; }
        .ym-title { color: #F8FAFC; font-size: 20px; font-weight: 800; margin: 0; }
        .ym-meta { color: #93C5FD; font-size: 13px; font-weight: 600; }
        </style>
        """,
        unsafe_allow_html=True
    )

    today = date.today()
    default_year = today.year + 1 if today.month == 12 else today.year
    default_month = 1 if today.month == 12 else today.month + 1

    if "sched_nav_year" not in st.session_state:
        st.session_state["sched_nav_year"] = default_year
    if "sched_nav_month" not in st.session_state:
        st.session_state["sched_nav_month"] = default_month

    saved_keys = load_all_saved_keys()

    # ★ 상단 연도 · 1월~12월 전환 컨트롤 바
    st.markdown("##### 🗓️ 근무표 연도 · 월 선택 (달을 바꿔도 월별 작업 내역이 각각 자동 저장됩니다)")
    nav1, nav2, nav3, nav4 = st.columns([0.9, 1.2, 4.8, 0.9])
    with nav1:
        st.button("◀ 이전 달", on_click=_go_prev_month, use_container_width=True)
    with nav2:
        sel_year = int(st.selectbox(
            "연도 선택",
            options=YEAR_OPTIONS,
            format_func=lambda y: f"📅 {y}년",
            key="sched_nav_year",
            label_visibility="collapsed"
        ))
    with nav4:
        st.button("다음 달 ▶", on_click=_go_next_month, use_container_width=True)
    with nav3:
        sel_month = int(st.radio(
            "월 선택",
            options=list(range(1, 13)),
            format_func=lambda m: f"{m}월✓" if f"{st.session_state['sched_nav_year']}_{m}" in saved_keys else f"{m}월",
            key="sched_nav_month",
            horizontal=True,
            label_visibility="collapsed"
        ))

    _, last_day = calendar.monthrange(sel_year, sel_month)
    first_wd_kr = WEEKDAY_KR[date(sel_year, sel_month, 1).weekday()]
    last_wd_kr = WEEKDAY_KR[date(sel_year, sel_month, last_day).weekday()]

    st.markdown(
        f'<div class="ym-banner">'
        f'<p class="ym-title">📌 {sel_year}년 {sel_month}월 근무 스케줄표</p>'
        f'<span class="ym-meta">{sel_month}/1({first_wd_kr}) ~ {sel_month}/{last_day}({last_wd_kr}) · 총 {last_day}일 (✓ 표시는 저장된 스케줄이 있는 달)</span>'
        f'</div>',
        unsafe_allow_html=True
    )

    weeks = get_month_weeks(sel_year, sel_month)
    sat_days = [w[-1] for w in weeks if date(sel_year, sel_month, w[-1]).weekday() == 5]
    mid_sat = min(sat_days, key=lambda d: abs(d - 15)) if sat_days else 14

    day_labels = {d: f"{sel_month}/{d}({WEEKDAY_KR[date(sel_year, sel_month, d).weekday()]})" for d in range(1, last_day + 1)}

    opt_first = f"1️⃣ 앞 2주 ({sel_month}/1 ~ {sel_month}/{mid_sat})"
    opt_second = f"2️⃣ 뒤 2주 ({sel_month}/{mid_sat + 1} ~ {sel_month}/{last_day})"
    opt_full = f"📅 {sel_month}월 한 달 전체 ({sel_month}/1 ~ {sel_month}/{last_day})"
    opt_custom = "🎯 날짜 직접 지정"

    period_choice = st.radio(
        "생성·변경할 기간 선택 (선택한 기간 바깥의 기존 근무는 바뀌지 않고 잠금 유지됩니다)",
        options=[opt_first, opt_second, opt_full, opt_custom],
        horizontal=True
    )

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

    fill_mode = st.radio(
        "배정 규칙",
        options=[
            "✅ 빈날 없이 매일 오픈+마감 3교대 배정 (같은 날 2명 이상 희망휴무가 겹칠 때만 예외)",
            "주간 출근일수(5·4·4일) 고정 우선 (주 1타임 대타 공석 허용)"
        ],
        horizontal=True
    )
    fill_all_slots = fill_mode.startswith("✅")

    st.markdown(f"##### 📌 희망 휴무일 지정 — 현재 선택 구간: `{sel_month}/{start_day} ~ {sel_month}/{end_day}` (나머지 날짜는 잠금 보호)")
    range_days = list(range(start_day, end_day + 1))
    oc1, oc2, oc3 = st.columns(3)
    with oc1:
        off_ko = st.multiselect(f"고서연 희망 휴무 ({sel_month}/{start_day}~{sel_month}/{end_day})", options=range_days, format_func=lambda d: day_labels[d], key=f"off_ko_{sel_year}_{sel_month}_{start_day}_{end_day}")
    with oc2:
        off_kim = st.multiselect(f"김태호 희망 휴무 ({sel_month}/{start_day}~{sel_month}/{end_day})", options=range_days, format_func=lambda d: day_labels[d], key=f"off_kim_{sel_year}_{sel_month}_{start_day}_{end_day}")
    with oc3:
        off_lee = st.multiselect(f"이진영 희망 휴무 ({sel_month}/{start_day}~{sel_month}/{end_day})", options=range_days, format_func=lambda d: day_labels[d], key=f"off_lee_{sel_year}_{sel_month}_{start_day}_{end_day}")

    off_req = {"고서연": off_ko, "김태호": off_kim, "이진영": off_lee}
    ym_key = f"{sel_year}_{sel_month}"
    state_key, latest_key, seed_key, ver_key = f"sched_df_{ym_key}", f"latest_df_{ym_key}", f"sched_seed_{ym_key}", f"sched_ver_{ym_key}"

    if seed_key not in st.session_state:
        st.session_state[seed_key] = 42
    if ver_key not in st.session_state:
        st.session_state[ver_key] = 0

    if state_key not in st.session_state:
        saved_df = load_saved_month(ym_key, sel_year, sel_month)
        if saved_df is not None:
            st.session_state[state_key] = saved_df
            st.session_state[latest_key] = saved_df.copy()
        else:
            empty_df = pd.DataFrame("", index=STAFF_ORDER, columns=[f"{sel_month}/{d}" for d in range(1, last_day + 1)])
            init_df = generate_range_schedule(empty_df, sel_year, sel_month, 1, mid_sat, {}, True, st.session_state[seed_key])
            st.session_state[state_key] = init_df
            st.session_state[latest_key] = init_df.copy()
            save_month_data(ym_key, init_df)

    b1, b2, b3 = st.columns([1.8, 1.6, 1.1])
    with b1:
        if st.button(f"✨ 선택한 기간({sel_month}/{start_day}~{sel_month}/{end_day})만 스케줄 생성", use_container_width=True, type="primary"):
            base_df = st.session_state.get(latest_key, st.session_state[state_key]).copy()
            new_df = generate_range_schedule(base_df, sel_year, sel_month, start_day, end_day, off_req, fill_all_slots, st.session_state[seed_key])
            st.session_state[state_key], st.session_state[latest_key] = new_df, new_df.copy()
            st.session_state[ver_key] += 1
            save_month_data(ym_key, new_df)
    with b2:
        if st.button(f"🔄 선택한 기간({sel_month}/{start_day}~{sel_month}/{end_day})만 다른 조합 재배치", use_container_width=True):
            st.session_state[seed_key] += 7
            base_df = st.session_state.get(latest_key, st.session_state[state_key]).copy()
            new_df = generate_range_schedule(base_df, sel_year, sel_month, start_day, end_day, off_req, fill_all_slots, st.session_state[seed_key])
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
        rc1, rc2 = st.columns(2)
        with rc1:
            pasted_tsv = st.text_area("엑셀·구글 시트에서 기존 표(이민철~이진영 행)를 복사(Ctrl+C) 후 붙여넣기(Ctrl+V)", height=100, key=f"paste_{ym_key}")
            if st.button("📋 붙여넣은 표로 복원하기", use_container_width=True) and pasted_tsv.strip():
                restored = parse_pasted_tsv(pasted_tsv, sel_year, sel_month)
                st.session_state[state_key], st.session_state[latest_key] = restored, restored.copy()
                st.session_state[ver_key] += 1
                save_month_data(ym_key, restored)
                st.rerun()
        with rc2:
            up_csv = st.file_uploader("또는 저장해 둔 백업 CSV 파일 업로드", type=["csv"], key=f"up_sched_{ym_key}")
            if up_csv is not None and st.button("📂 CSV 백업 파일 적용하기", use_container_width=True):
                loaded = pd.read_csv(up_csv, index_col=0).fillna("").astype(str)
                st.session_state[state_key], st.session_state[latest_key] = loaded, loaded.copy()
                st.session_state[ver_key] += 1
                save_month_data(ym_key, loaded)
                st.rerun()

    editor_key = f"editor_{ym_key}_{st.session_state[ver_key]}"
    if editor_key not in st.session_state and latest_key in st.session_state:
        st.session_state[state_key] = st.session_state[latest_key].copy()

    st.markdown(f"##### ✏️ {sel_year}년 {sel_month}월 스케줄 직접 수정 (칸 클릭으로 오픈 · 마감 · 휴무 · 공란 변경)")
    col_cfg = {f"{sel_month}/{d}": st.column_config.SelectboxColumn(day_labels[d], options=SHIFT_OPTIONS, width="small") for d in range(1, last_day + 1)}
    edited_df = st.data_editor(st.session_state[state_key], key=editor_key, column_config=col_cfg, use_container_width=True)
    if not edited_df.equals(st.session_state.get(latest_key)):
        st.session_state[latest_key] = edited_df.copy()
        save_month_data(ym_key, edited_df)

    st.markdown(f"##### 🖼️ {sel_year}년 {sel_month}월 최종 스케줄표 (하늘색 헤더 = 현재 선택 구간 / 회색 헤더 = 잠금 보호 구간)")
    table_html = build_schedule_table_html(edited_df, sel_year, sel_month, start_day, end_day)
    st.markdown(f'<div style="overflow-x:auto; background:#FFFFFF; padding:10px; border-radius:8px; border:1px solid #CBD5E1; margin-bottom:16px;">{table_html}</div>', unsafe_allow_html=True)

    stat_rows = []
    for s in STAFF_ORDER:
        rv = [("" if pd.isna(v) else str(v).strip()) for v in edited_df.loc[s].values]
        o_c, c_c, h_c = rv.count("오픈"), rv.count("마감"), rv.count("휴무")
        tot_w = o_c + c_c
        stat_rows.append({"이름": s, "총 출근": f"{tot_w}일", "오픈": f"{o_c}회", "마감": f"{c_c}회", "오픈 : 마감 비율": f"{o_c} : {c_c}" if tot_w > 0 else "-", "휴무": f"{h_c}일"})

    understaffed, unscheduled_days = [], []
    for d in range(1, last_day + 1):
        col_k = f"{sel_month}/{d}"
        dv = [("" if pd.isna(edited_df.loc[s, col_k]) else str(edited_df.loc[s, col_k]).strip()) for s in STAFF_ORDER]
        has_o, has_c = "오픈" in dv, "마감" in dv
        if not has_o and not has_c:
            if dv.count("휴무") >= 3:
                understaffed.append(f"{day_labels[d]} : 3명 전원 희망휴무 겹침 (오픈·마감 대타 필요)")
            else:
                unscheduled_days.append(d)
        elif not has_o or not has_c:
            understaffed.append(f"{day_labels[d]} : {'오픈' if not has_o else '마감'} 비어있음 (2명 휴무 겹침)")

    sc1, sc2 = st.columns([1.3, 1.2])
    with sc1:
        st.markdown("##### 📊 현재까지 배정된 출근 및 오픈·마감 비율 집계")
        st.dataframe(pd.DataFrame(stat_rows), use_container_width=True, hide_index=True)
    with sc2:
        st.markdown("##### 🔔 빈 타임 / 미생성 구간 상태")
        if understaffed:
            st.warning("희망 휴무 중복 등으로 대타가 필요한 날짜입니다 (이민철 행에서 배정 가능):\n\n- " + "\n- ".join(understaffed))
        else:
            st.success("배정된 모든 근무일에 오픈·마감 인원이 빈날 없이 채워져 있습니다!")
        if unscheduled_days:
            st.info(f"아직 생성하지 않은 공란 구간: {sel_month}/{unscheduled_days[0]} ~ {sel_month}/{unscheduled_days[-1]} ({len(unscheduled_days)}일)")

    plain_html = build_schedule_table_html(edited_df, sel_year, sel_month, 1, last_day)
    excel_html = f"<html><head><meta charset='utf-8'></head><body>{plain_html}</body></html>".encode("utf-8-sig")
    csv_backup = edited_df.to_csv().encode("utf-8-sig")

    dl1, dl2 = st.columns(2)
    with dl1:
        st.download_button(f"📥 색상·테두리 그대로 엑셀 다운로드 ({sel_year}년_{sel_month}월_근무표.xls)", excel_html, file_name=f"{sel_year}년_{sel_month}월_근무표.xls", mime="application/vnd.ms-excel", use_container_width=True)
    with dl2:
        st.download_button(f"💾 추후 재수정용 백업 저장 ({sel_year}년_{sel_month}월_백업.csv)", csv_backup, file_name=f"{sel_year}년_{sel_month}월_백업.csv", mime="text/csv", use_container_width=True)

    with st.expander("📋 구글 스프레드시트 / 엑셀 바로 붙여넣기용 텍스트 (Ctrl+C → Ctrl+V)"):
        st.code(build_tsv_text(edited_df, sel_year, sel_month), language=None)
