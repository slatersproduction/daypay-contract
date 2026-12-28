import calendar
import itertools
import random
from datetime import date
import pandas as pd
import streamlit as st

STAFF_ORDER = ["이민철", "고서연", "김태호", "이진영"]
WORK_STAFF = ["고서연", "김태호", "이진영"]
WEEKLY_TARGETS = {"고서연": 5, "김태호": 4, "이진영": 4}
WEEKDAY_KR = ["월", "화", "수", "목", "금", "토", "일"]
SHIFT_OPTIONS = ["", "오픈", "마감", "휴무"]


def generate_month_schedule(year: int, month: int, off_requests: dict, seed: int = 42) -> pd.DataFrame:
    rng = random.Random(seed)
    _, last_day = calendar.monthrange(year, month)
    all_dates = [date(year, month, d) for d in range(1, last_day + 1)]

    # 일요일~토요일 주간 단위로 분할 (굵은 세로 구분선 기준)
    weeks, curr_week = [], []
    for dt in all_dates:
        if dt.weekday() == 6 and curr_week:
            weeks.append(curr_week)
            curr_week = []
        curr_week.append(dt.day)
    if curr_week:
        weeks.append(curr_week)

    # 규칙 1: 이민철은 기본 전체 공란 ("")
    sched = {s: {d: "" for d in range(1, last_day + 1)} for s in STAFF_ORDER}
    open_cnt = {s: 0 for s in WORK_STAFF}
    close_cnt = {s: 0 for s in WORK_STAFF}
    streak = {s: 0 for s in WORK_STAFF}

    for wk_days in weeks:
        L = len(wk_days)
        avail_map, k_map = {}, {}
        for s in WORK_STAFF:
            req_off = set(off_requests.get(s, [])) & set(wk_days)
            avail = [d for d in wk_days if d not in req_off]
            avail_map[s] = avail
            if L == 7:
                k_map[s] = min(WEEKLY_TARGETS[s], len(avail))
            else:
                k_map[s] = min(len(avail), round(WEEKLY_TARGETS[s] * L / 7))

        # 월초·월말 자투리 주간(7일 미만)에 하루 3명 중복 출근 방지
        if L < 7:
            while sum(k_map.values()) > 2 * L:
                cand = sorted(WORK_STAFF, key=lambda s: (k_map[s], -WEEKLY_TARGETS[s]), reverse=True)[0]
                if k_map[cand] > 0:
                    k_map[cand] -= 1
                else:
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
                    for d in wk_days:
                        cnt = (d in s_ko) + (d in s_kim) + (d in s_lee)
                        if cnt == 0:
                            pen += 1000
                        elif cnt == 3:
                            pen += 200
                        elif cnt == 1:
                            pen += 10
                    for s_nm, c_set in (("고서연", s_ko), ("김태호", s_kim), ("이진영", s_lee)):
                        st_len = streak[s_nm]
                        max_st = st_len
                        for d in wk_days:
                            st_len = st_len + 1 if d in c_set else 0
                            if st_len > max_st:
                                max_st = st_len
                        if max_st > 5:
                            pen += (max_st - 5) * 25
                    if best_score is None or pen < best_score:
                        best_score = pen
                        best_combo = {"고서연": s_ko, "김태호": s_kim, "이진영": s_lee}
                        if pen == 0 or (L == 7 and pen <= 10):
                            break
                if best_score is not None and (best_score == 0 or (L == 7 and best_score <= 10)):
                    break
            if best_score is not None and (best_score == 0 or (L == 7 and best_score <= 10)):
                break

        # 규칙 4: 개인별 오픈 - 마감 비율 균형 배정
        for d in wk_days:
            workers = [s for s in WORK_STAFF if d in best_combo[s]]
            for s in WORK_STAFF:
                if s not in workers:
                    sched[s][d] = "휴무"
                    streak[s] = 0
                else:
                    streak[s] += 1

            if len(workers) == 2:
                s1, s2 = workers[0], workers[1]
                diff_a = abs((open_cnt[s1] + 1) - close_cnt[s1]) + abs(open_cnt[s2] - (close_cnt[s2] + 1))
                diff_b = abs(open_cnt[s1] - (close_cnt[s1] + 1)) + abs((open_cnt[s2] + 1) - close_cnt[s2])
                if sched[s1].get(d - 1) == "마감":
                    diff_a += 0.3
                if sched[s2].get(d - 1) == "마감":
                    diff_b += 0.3
                if diff_a < diff_b or (diff_a == diff_b and rng.random() < 0.5):
                    sched[s1][d], sched[s2][d] = "오픈", "마감"
                    open_cnt[s1] += 1
                    close_cnt[s2] += 1
                else:
                    sched[s1][d], sched[s2][d] = "마감", "오픈"
                    close_cnt[s1] += 1
                    open_cnt[s2] += 1
            elif len(workers) == 1:
                s1 = workers[0]
                if open_cnt[s1] <= close_cnt[s1]:
                    sched[s1][d] = "오픈"
                    open_cnt[s1] += 1
                else:
                    sched[s1][d] = "마감"
                    close_cnt[s1] += 1
            elif len(workers) == 3:
                ws = sorted(workers, key=lambda s: open_cnt[s] - close_cnt[s])
                sched[ws[0]][d] = "오픈"
                open_cnt[ws[0]] += 1
                sched[ws[1]][d] = "오픈"
                open_cnt[ws[1]] += 1
                sched[ws[2]][d] = "마감"
                close_cnt[ws[2]] += 1

    cols = [f"{month}/{d}" for d in range(1, last_day + 1)]
    data = [[sched[s][d] for d in range(1, last_day + 1)] for s in STAFF_ORDER]
    return pd.DataFrame(data, index=STAFF_ORDER, columns=cols)


def build_schedule_table_html(df: pd.DataFrame, year: int, month: int) -> str:
    _, last_day = calendar.monthrange(year, month)
    bg_map = {"오픈": "#CFE2F3", "마감": "#D9EAD3", "휴무": "#F4CCCC"}

    parts = [
        '<table style="border-collapse:collapse; width:100%; min-width:1050px; font-family:Pretendard,Malgun Gothic,sans-serif; font-size:12.5px; text-align:center; color:#111827; background:#FFFFFF;">',
        "<tr>",
        f'<td rowspan="2" style="border:2px solid #000; font-weight:800; font-size:14px; width:64px; background:#FFFFFF; color:#111827;">{month}월</td>'
    ]
    for d in range(1, last_day + 1):
        wd = date(year, month, d).weekday()
        lb = "2.5px solid #000" if (d == 1 or wd == 6) else "1px solid #333"
        rb = "2.5px solid #000" if d == last_day else "1px solid #333"
        parts.append(
            f'<td style="border-top:2px solid #000; border-bottom:1px solid #333; border-left:{lb}; border-right:{rb}; background:#DAEEF3; font-weight:700; padding:4px 3px;">{month}/{d}</td>'
        )
    parts.append("</tr><tr>")

    for d in range(1, last_day + 1):
        wd = date(year, month, d).weekday()
        lb = "2.5px solid #000" if (d == 1 or wd == 6) else "1px solid #333"
        rb = "2.5px solid #000" if d == last_day else "1px solid #333"
        wc = "#DC2626" if wd == 6 else ("#2563EB" if wd == 5 else "#111827")
        parts.append(
            f'<td style="border-top:1px solid #333; border-bottom:2px solid #000; border-left:{lb}; border-right:{rb}; background:#FFFFFF; color:{wc}; font-weight:700; padding:4px 3px;">{WEEKDAY_KR[wd]}</td>'
        )
    parts.append("</tr>")

    for r_idx, staff in enumerate(df.index):
        bb = "2px solid #000" if r_idx == len(df.index) - 1 else "1px solid #333"
        parts.append("<tr>")
        parts.append(
            f'<td style="border-left:2px solid #000; border-right:2.5px solid #000; border-top:1px solid #333; border-bottom:{bb}; font-weight:800; background:#FFFFFF; padding:6px 4px; white-space:nowrap;">{staff}</td>'
        )
        for d in range(1, last_day + 1):
            wd = date(year, month, d).weekday()
            col_key = f"{month}/{d}"
            raw_v = df.loc[staff, col_key] if col_key in df.columns else ""
            val = "" if pd.isna(raw_v) or str(raw_v).strip() == "nan" else str(raw_v).strip()
            bg = bg_map.get(val, "#FFFFFF")
            fw = "700" if val in ("오픈", "마감") else "500"
            lb = "2.5px solid #000" if (d == 1 or wd == 6) else "1px solid #333"
            rb = "2.5px solid #000" if d == last_day else "1px solid #333"
            parts.append(
                f'<td style="border-top:1px solid #333; border-bottom:{bb}; border-left:{lb}; border-right:{rb}; background:{bg}; font-weight:{fw}; padding:6px 2px; white-space:nowrap;">{val}</td>'
            )
        parts.append("</tr>")

    parts.append("</table>")
    return "".join(parts)


def build_tsv_text(df: pd.DataFrame, year: int, month: int) -> str:
    _, last_day = calendar.monthrange(year, month)
    row1 = [f"{month}월"] + [f"{month}/{d}" for d in range(1, last_day + 1)]
    row2 = [""] + [WEEKDAY_KR[date(year, month, d).weekday()] for d in range(1, last_day + 1)]
    lines = ["\t".join(row1), "\t".join(row2)]
    for staff in df.index:
        vals = []
        for d in range(1, last_day + 1):
            raw_v = df.loc[staff, f"{month}/{d}"]
            vals.append("" if pd.isna(raw_v) or str(raw_v).strip() == "nan" else str(raw_v).strip())
        lines.append("\t".join([staff] + vals))
    return "\n".join(lines)


def render_schedule_page():
    st.markdown(
        "<style>.block-container, [data-testid='stMainBlockContainer'] { max-width: 1360px !important; }</style>",
        unsafe_allow_html=True
    )

    today = date.today()
    default_year = today.year + 1 if today.month == 12 else today.year
    default_month = 1 if today.month == 12 else today.month + 1

    c_y, c_m, c_btn1, c_btn2 = st.columns([1.1, 1.1, 1.6, 1.4])
    with c_y:
        sel_year = int(st.number_input("연도", min_value=2025, max_value=2035, value=default_year, step=1))
    with c_m:
        sel_month = int(st.selectbox("월", options=list(range(1, 13)), index=default_month - 1, format_func=lambda m: f"{m}월"))

    _, last_day = calendar.monthrange(sel_year, sel_month)
    day_labels = {
        d: f"{sel_month}/{d}({WEEKDAY_KR[date(sel_year, sel_month, d).weekday()]})"
        for d in range(1, last_day + 1)
    }

    st.markdown("##### 📌 인원별 희망 휴무일 지정 (선택한 날짜는 무조건 휴무로 고정)")
    oc1, oc2, oc3 = st.columns(3)
    with oc1:
        off_ko = st.multiselect(
            "고서연 희망 휴무 (주 5일 출근)",
            options=list(range(1, last_day + 1)),
            format_func=lambda d: day_labels[d],
            key=f"off_ko_{sel_year}_{sel_month}"
        )
    with oc2:
        off_kim = st.multiselect(
            "김태호 희망 휴무 (주 4일 출근)",
            options=list(range(1, last_day + 1)),
            format_func=lambda d: day_labels[d],
            key=f"off_kim_{sel_year}_{sel_month}"
        )
    with oc3:
        off_lee = st.multiselect(
            "이진영 희망 휴무 (주 4일 출근)",
            options=list(range(1, last_day + 1)),
            format_func=lambda d: day_labels[d],
            key=f"off_lee_{sel_year}_{sel_month}"
        )

    off_req = {"고서연": off_ko, "김태호": off_kim, "이진영": off_lee}
    state_key = f"sched_df_{sel_year}_{sel_month}"
    latest_key = f"latest_df_{sel_year}_{sel_month}"
    seed_key = f"sched_seed_{sel_year}_{sel_month}"
    ver_key = f"sched_ver_{sel_year}_{sel_month}"

    if seed_key not in st.session_state:
        st.session_state[seed_key] = 42
    if ver_key not in st.session_state:
        st.session_state[ver_key] = 0

    with c_btn1:
        st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
        if st.button("✨ 희망휴무 반영 자동 생성", use_container_width=True, type="primary"):
            new_df = generate_month_schedule(sel_year, sel_month, off_req, st.session_state[seed_key])
            st.session_state[state_key] = new_df
            st.session_state[latest_key] = new_df.copy()
            st.session_state[ver_key] += 1
    with c_btn2:
        st.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
        if st.button("🔄 다른 패턴으로 재배치", use_container_width=True):
            st.session_state[seed_key] += 7
            new_df = generate_month_schedule(sel_year, sel_month, off_req, st.session_state[seed_key])
            st.session_state[state_key] = new_df
            st.session_state[latest_key] = new_df.copy()
            st.session_state[ver_key] += 1

    if state_key not in st.session_state:
        init_df = generate_month_schedule(sel_year, sel_month, off_req, st.session_state[seed_key])
        st.session_state[state_key] = init_df
        st.session_state[latest_key] = init_df.copy()

    editor_key = f"editor_{sel_year}_{sel_month}_{st.session_state[ver_key]}"
    if editor_key not in st.session_state and latest_key in st.session_state:
        st.session_state[state_key] = st.session_state[latest_key].copy()

    with st.expander("📂 저장해 둔 스케줄 백업(CSV) 불러오기 (나중에 이어서 수정할 때)"):
        up_csv = st.file_uploader("백업 CSV 파일 선택", type=["csv"], key=f"up_sched_{sel_year}_{sel_month}")
        if up_csv is not None and st.button("업로드한 스케줄 적용하기"):
            loaded = pd.read_csv(up_csv, index_col=0).fillna("").astype(str)
            st.session_state[state_key] = loaded
            st.session_state[latest_key] = loaded.copy()
            st.session_state[ver_key] += 1
            st.rerun()

    st.markdown("##### ✏️ 스케줄 직접 수정 (칸을 클릭해 오픈 · 마감 · 휴무 · 공란 변경 / 이민철 대타 입력)")
    col_cfg = {
        f"{sel_month}/{d}": st.column_config.SelectboxColumn(
            f"{sel_month}/{d}({WEEKDAY_KR[date(sel_year, sel_month, d).weekday()]})",
            options=SHIFT_OPTIONS,
            width="small"
        )
        for d in range(1, last_day + 1)
    }
    edited_df = st.data_editor(
        st.session_state[state_key],
        key=editor_key,
        column_config=col_cfg,
        use_container_width=True
    )
    st.session_state[latest_key] = edited_df.copy()

    st.markdown("##### 🖼️ 최종 근무 스케줄표 (기존 엑셀 양식 · 주간 굵은 구분선 · 색상 자동 적용)")
    table_html = build_schedule_table_html(edited_df, sel_year, sel_month)
    st.markdown(
        f'<div style="overflow-x:auto; background:#FFFFFF; padding:10px; border-radius:8px; border:1px solid #CBD5E1; margin-bottom:16px;">{table_html}</div>',
        unsafe_allow_html=True
    )

    stat_rows = []
    for s in STAFF_ORDER:
        row_vals = [("" if pd.isna(v) else str(v).strip()) for v in edited_df.loc[s].values]
        o_c = row_vals.count("오픈")
        c_c = row_vals.count("마감")
        h_c = row_vals.count("휴무")
        tot_w = o_c + c_c
        stat_rows.append({
            "이름": s,
            "총 출근": f"{tot_w}일",
            "오픈": f"{o_c}회",
            "마감": f"{c_c}회",
            "오픈 : 마감 비율": f"{o_c} : {c_c}" if tot_w > 0 else "-",
            "휴무": f"{h_c}일"
        })

    understaffed = []
    for d in range(1, last_day + 1):
        col_k = f"{sel_month}/{d}"
        day_vals = [("" if pd.isna(edited_df.loc[s, col_k]) else str(edited_df.loc[s, col_k]).strip()) for s in STAFF_ORDER]
        has_o = "오픈" in day_vals
        has_c = "마감" in day_vals
        if not has_o or not has_c:
            msg = "오픈·마감 모두 공석" if (not has_o and not has_c) else ("오픈 비어있음" if not has_o else "마감 비어있음")
            understaffed.append(f"{day_labels[d]} : {msg}")

    sc1, sc2 = st.columns([1.3, 1.2])
    with sc1:
        st.markdown("##### 📊 인원별 출근 및 오픈·마감 비율 집계")
        st.dataframe(pd.DataFrame(stat_rows), use_container_width=True, hide_index=True)
    with sc2:
        st.markdown("##### 🔔 1인 근무 / 빈 타임 체크 (대타 확인용)")
        if understaffed:
            st.warning("대타 확인이 필요한 날짜입니다 (위 편집 표의 **이민철** 행에서 배정 가능):\n\n- " + "\n- ".join(understaffed))
        else:
            st.success("모든 날짜에 오픈·마감 인원이 최소 1명씩 배정되었습니다!")

    excel_html = f"<html><head><meta charset='utf-8'></head><body>{table_html}</body></html>".encode("utf-8-sig")
    csv_backup = edited_df.to_csv().encode("utf-8-sig")

    dl1, dl2 = st.columns(2)
    with dl1:
        st.download_button(
            label=f"📥 색상·테두리 그대로 엑셀 다운로드 ({sel_year}년_{sel_month}월_근무표.xls)",
            data=excel_html,
            file_name=f"{sel_year}년_{sel_month}월_근무표.xls",
            mime="application/vnd.ms-excel",
            use_container_width=True
        )
    with dl2:
        st.download_button(
            label=f"💾 추후 재수정용 백업 저장 ({sel_year}년_{sel_month}월_백업.csv)",
            data=csv_backup,
            file_name=f"{sel_year}년_{sel_month}월_백업.csv",
            mime="text/csv",
            use_container_width=True
        )

    with st.expander("📋 구글 스프레드시트 / 엑셀 바로 붙여넣기용 텍스트 (Ctrl+C → Ctrl+V)"):
        st.code(build_tsv_text(edited_df, sel_year, sel_month), language=None)
