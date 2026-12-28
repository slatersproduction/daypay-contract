import os
import subprocess
import streamlit as st
import re
import html
import urllib.parse
from datetime import datetime, timezone, timedelta
import pandas as pd
import pdfplumber
from schedule_page import render_schedule_page


def get_version_date(default_date="261228"):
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


APP_VERSION = f"V{get_version_date('261228')}"

st.set_page_config(
    page_title=f"데이페이 부천점 업무 보조 페이지_{APP_VERSION}",
    page_icon="🎬",
    layout="centered"
)

if "gangnam_ledger" not in st.session_state:
    st.session_state["gangnam_ledger"] = []

st.markdown(
    """
<style>
.block-container, [data-testid="stMainBlockContainer"] { padding-top: 4.8rem !important; padding-bottom: 3rem !important; max-width: 820px; }
header[data-testid="stHeader"] { background: transparent !important; }
.rental-header { background: linear-gradient(135deg, #141821 0%, #1E2433 100%); border: 1px solid #2E364A; border-left: 5px solid #FF6B2C; border-radius: 12px; padding: 22px 24px; margin: 6px 0 14px 0; box-shadow: 0 8px 24px rgba(0,0,0,0.22); }
.rental-badge-row { display: flex; align-items: center; gap: 8px; margin-bottom: 12px; flex-wrap: wrap; }
.badge-console { background: rgba(255,107,44,0.16); color: #FF8A57; border: 1px solid rgba(255,107,44,0.4); font-size: 11px; font-weight: 700; letter-spacing: 0.8px; padding: 4px 10px; border-radius: 999px; line-height: 1.2; }
.badge-branch { background: rgba(59,130,246,0.15); color: #7BB2FF; border: 1px solid rgba(59,130,246,0.35); font-size: 11px; font-weight: 600; padding: 4px 10px; border-radius: 999px; line-height: 1.2; }
.badge-ready { margin-left: auto; background: rgba(16,185,129,0.14); color: #34D399; border: 1px solid rgba(16,185,129,0.35); font-size: 11px; font-weight: 700; padding: 4px 10px; border-radius: 999px; line-height: 1.2; }
.rental-title { color: #F8FAFC; font-size: 22px; font-weight: 800; margin: 0; line-height: 1.4; letter-spacing: -0.3px; }
.rental-sub { color: #94A3B8; font-size: 13.5px; margin: 6px 0 0 0; line-height: 1.5; }
div[data-testid="stRadio"] > div { background: #161B26; border: 1px solid #2A3244; border-radius: 10px; padding: 8px 14px; margin-bottom: 14px; }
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
</style>
""",
    unsafe_allow_html=True
)

st.markdown(
    f"""
<div class="rental-header">
  <div class="rental-badge-row">
    <span class="badge-console">CINE &amp; GEAR RENTAL DESK</span>
    <span class="badge-branch">부천 · 강남 지점 연동</span>
    <span class="badge-ready">● SYSTEM READY</span>
  </div>
  <p class="rental-title">🎬 데이페이 부천점 업무 보조 페이지_{APP_VERSION}</p>
  <p class="rental-sub">임대차계약서 변환 · 강남 반입 장비 정산 · 월간 근무 스케줄 자동 생성을 한 곳에서 처리합니다.</p>
</div>
""",
    unsafe_allow_html=True
)


def parse_krw(val):
    if not val:
        return 0
    s = str(val).strip()
    if re.match(r'^[-~\s]*(?:W|₩|\\)?[Oo0]+[-~\s]*$', s, re.IGNORECASE) or 'OM-' in s.upper():
        return 0
    m = re.search(r'(\d[\d,]*)', s)
    return int(m.group(1).replace(',', '')) if m else 0


def format_k_number(match):
    res = []
    for n in re.split(r'[,、]', match.group(1)):
        n = n.strip()
        if not n:
            continue
        if len(n) == 2:
            res.append(f"({n}) 강남")
        elif len(n) == 3:
            res.append(f"({n}) 부천")
        else:
            res.append(f"({n})")
    return " ".join(res)


def analyze_k_branch(raw_k, raw_name, qty):
    gangnam_codes, bucheon_codes = [], []
    for km in re.finditer(r'\bK\d{4,5}-((?:\d+(?:\s*[,、]\s*\d+)*))', raw_k):
        for n in [x.strip() for x in re.split(r'[,、]', km.group(1)) if x.strip()]:
            if len(n) == 2:
                gangnam_codes.append(f"({n})")
            elif len(n) == 3:
                bucheon_codes.append(f"({n})")

    combined = f"{raw_k} {raw_name}"
    gn_word_cnt = len(re.findall(r'강남장비|합정장비', combined))
    bc_word_cnt = len(re.findall(r'부천장비', combined))
    gn_units = len(gangnam_codes) + gn_word_cnt
    bc_units = len(bucheon_codes) + bc_word_cnt

    if gn_units > 0 and bc_units == 0 and gn_units < qty and not gangnam_codes and gn_word_cnt == 1:
        gn_units = qty
    return gangnam_codes, gn_units, (gn_units + bc_units)


def clean_remarks_text(raw_text):
    pat_list = [
        r'수량\s*\d+', r'사용\s*포인트\s*\d*', r'총\s*대여시간\s*\d*(일|시간)?',
        r'소계\s*₩?\s*[\d,]*', r'부가세\s*₩?\s*[\d,]*', r'추가\s*요금\s*[A-Za-z0-9\-]*',
        r'총합계.*?(₩?\s*[\d,]+)?', r'연장\s*요금', r'대여\s*금액', r'할인\s*합계',
        r'안심\s*합계', r'안심\s*보험', r'렌탈\s*금액', r'보증금', r'\(?\s*포함\s*\)?',
        r'₩?\s*[\d,]{4,}'
    ]
    cleaned = raw_text
    for pat in pat_list:
        cleaned = re.sub(pat, ' ', cleaned, flags=re.IGNORECASE)

    valid = []
    for c in re.split(r'\s{2,}', cleaned):
        c = c.strip()
        if c and not re.match(r'^(\d+시간|\d+일|₩?\s*[\d,]+|-?WO|-?W0|OM-|0|\d+)$', c, re.IGNORECASE):
            valid.append(c)
    return " ".join(valid)


def get_cal_datetime(dt_string):
    if not dt_string:
        return None
    m = re.search(r'(?:(20\d{2})[-/.])?(\d{1,2})[-/.](\d{1,2})\s+(\d{1,2}:\d{2})', dt_string)
    if not m:
        return None
    year = m.group(1) if m.group(1) else str(datetime.now().year)
    return f"{year}{m.group(2).zfill(2)}{m.group(3).zfill(2)}T{m.group(4).replace(':', '')}00"


def parse_pdf_contract(uploaded_file):
    text, equipments, raw_equip_rows = "", [], []
    table_total_1d, gross_rental_fee, duration_label = 0, 0, ""

    with pdfplumber.open(uploaded_file) as pdf:
        for page in pdf.pages:
            extracted = page.extract_text(layout=True)
            if extracted:
                text += extracted + "\n"

            for table in page.extract_tables():
                is_equip = False
                i_no, i_nm, i_k, i_qt, i_pr = 0, 1, 2, 3, 4

                for row in table:
                    r_strs = [str(cell or '').strip() for cell in row]
                    for ci in range(len(r_strs) - 1):
                        k_cl = re.sub(r'\s+', '', r_strs[ci])
                        v_cl = r_strs[ci + 1]
                        if k_cl == '총대여시간' and v_cl and not duration_label:
                            duration_label = v_cl.replace('\n', ' ').strip()
                        elif k_cl in ('렌탈금액', '대여금액') and v_cl and gross_rental_fee == 0:
                            pf = parse_krw(v_cl)
                            if pf > 0:
                                gross_rental_fee = pf

                    if not is_equip:
                        if any("품명" in c.replace(" ", "") or "관리번호" in c.replace(" ", "") for c in r_strs):
                            is_equip = True
                            for ci, c in enumerate(r_strs):
                                ch = c.replace(" ", "").replace("\n", "")
                                if ch.upper() == "NO":
                                    i_no = ci
                                elif "품명" in ch:
                                    i_nm = ci
                                elif "관리번호" in ch:
                                    i_k = ci
                                elif "수량" in ch:
                                    i_qt = ci
                                elif "금액" in ch:
                                    i_pr = ci
                        continue

                    if any('TOTAL' in c.upper() for c in r_strs):
                        for ci, c in enumerate(r_strs):
                            if 'TOTAL' in c.upper():
                                for nxt in r_strs[ci + 1:]:
                                    pt = parse_krw(nxt)
                                    if pt > 0:
                                        table_total_1d += pt
                                        break
                        break

                    if not r_strs or len(r_strs) <= i_nm:
                        continue

                    no_c = r_strs[i_no] if i_no < len(r_strs) else ""
                    raw_nm = r_strs[i_nm].replace('\n', ' ').strip()
                    if not raw_nm:
                        continue

                    raw_k = r_strs[i_k].replace('\n', ' ').strip() if i_k < len(r_strs) else ""
                    qt_c = r_strs[i_qt].replace('\n', ' ').strip() if i_qt < len(r_strs) else "1"
                    pr_c = r_strs[i_pr].replace('\n', ' ').strip() if i_pr < len(r_strs) else ""
                    raw_equip_rows.append((no_c, raw_nm, raw_k, qt_c, pr_c))

                    nm_c = re.sub(r'부천장비|합정장비|강남장비', '', re.sub(r'^[ㄴ└]\s*', '', raw_nm))
                    k_c = raw_k
                    if k_c:
                        k_c = re.sub(r'\bK\d{4,5}-((?:\d+(?:\s*[,、]\s*\d+)*))', format_k_number, k_c)
                        k_c = re.sub(r'\bK\d{4,5}\b|부천장비|합정장비|강남장비|\(\s*\)', '', k_c)
                        k_c = re.sub(r'^[\s,、]+|[\s,、]+$', '', k_c).strip()

                    full_nm = re.sub(r'\s+', ' ', f"{nm_c} {k_c}".strip())
                    is_main = bool(re.match(r'^\d+$', no_c))
                    m_q = re.search(r'^(\d+)', qt_c)
                    qty = m_q.group(1) if m_q else '1'
                    pfx = "- " if is_main else "ㄴ "
                    equipments.append(f"{pfx}{full_nm}" if qty == '1' else f"{pfx}{full_nm} -- {qty}EA")

    if not duration_label:
        m_d = re.search(r'총\s*대여시간[\s\|:]*(\d+\s*(?:일|시간))', text)
        if m_d:
            duration_label = m_d.group(1).strip()
    if gross_rental_fee == 0:
        m_f = re.search(r'(?:렌탈\s*금액|대여\s*금액)[\s\|:]*₩?\s*([\d,]+)', text)
        if m_f:
            gross_rental_fee = int(m_f.group(1).replace(',', ''))

    renter_name, rent_start, rent_end = "", "", ""
    remarks_lines, in_remarks = [], False

    for line_str in [ln.strip() for ln in text.split('\n') if ln.strip()]:
        if "임차인" in line_str and not renter_name:
            nc = re.sub(r'\s{2,}', ' ', re.sub(r'(임차인|성명|귀하|:|\||계약회사명)', '', line_str)).strip()
            if nc and not re.search(r'\d{6}-\d', nc):
                renter_name = nc
        if not rent_start and re.search(r'(수령지점\s*/?\s*일시|대여일시|대여기간)', line_str):
            cs = re.sub(r'.*(수령지점\s*/?\s*일시|대여일시|대여기간)[\s:\|]*', '', line_str).strip()
            if cs:
                rent_start = cs
        if not rent_end and re.search(r'(반납지점\s*/?\s*일시|반납일시)', line_str):
            ce = re.sub(r'.*(반납지점\s*/?\s*일시|반납일시)[\s:\|]*', '', line_str).strip()
            if ce:
                rent_end = ce

        if "TOTAL" in line_str.upper():
            in_remarks = True
            ct = re.sub(r'^(비\s*고|비|고)\s*', '', line_str.split('TOTAL')[0].replace('|', '').strip()).strip()
            rt = clean_remarks_text(ct)
            if rt:
                remarks_lines.append(rt)
            continue

        if in_remarks:
            if any(k in line_str for k in ("입금은행", "국내 최고 수준", "고객지원센터")) or re.search(r'PAGE\s*\d+/\d+', line_str.upper()):
                continue
            lc = re.sub(r'^(비\s*고|비|고)\s*', '', line_str.split('|')[0].strip()).strip()
            lc = re.sub(r'[-—]*\s*PAGE\s*\d+/\d+\s*[-—]*', '', lc, flags=re.IGNORECASE).strip()
            rt = clean_remarks_text(lc)
            if rt:
                remarks_lines.append(rt)

    return {
        "name": renter_name or "이름없음",
        "start": rent_start,
        "end": rent_end,
        "equipments": equipments,
        "remarks": "\n".join(remarks_lines).strip(),
        "raw_rows": raw_equip_rows,
        "total_1d": table_total_1d,
        "gross_fee": gross_rental_fee,
        "duration": duration_label
    }


def render_contract_page():
    uploaded_file = st.file_uploader("📂 임대차계약서 PDF 파일을 드래그하여 올려주세요", type=["pdf"])
    if uploaded_file is not None:
        try:
            d = parse_pdf_contract(uploaded_file)
            name_str, rent_start, rent_end = d["name"], d["start"], d["end"]
            equipments, remarks, raw_rows = d["equipments"], d["remarks"], d["raw_rows"]

            result = f"👤 대여자: {name_str}\n"
            result += f"📅 대여 일시: {rent_start if rent_start else '확인 불가'}\n"
            result += f"📅 반납 일시: {rent_end if rent_end else '확인 불가'}\n\n*장비 목록\n"
            result += "".join(f"{eq}\n" for eq in equipments) if equipments else "- 장비 목록을 자동으로 찾을 수 없습니다.\n"
            if remarks:
                result += f"\n*비고\n{remarks}\n"

            gn_cnt = sum(1 for eq in equipments if re.search(r'\(\d+\)\s*강남', eq))
            mq_cnt = sum(1 for eq in equipments if re.search(r'--\s*\d+EA', eq))
            pills = ""
            if gn_cnt > 0:
                pills += f'<span class="pill-gangnam">🚚 강남 장비 {gn_cnt}건</span>'
            if mq_cnt > 0:
                pills += f'<span class="pill-multi">📦 복수 수량 {mq_cnt}건</span>'
            if not pills:
                pills = '<span class="pill-ok">✅ 지점 내 출고</span>'

            st.markdown(
                '<div class="hud-grid">'
                f'<div class="hud-card"><div class="hud-label">👤 CLIENT / 임차인</div><div class="hud-value">{html.escape(name_str)}</div></div>'
                f'<div class="hud-card"><div class="hud-label">🎥 GEAR CHECK / 출고 구성</div><div class="hud-value">총 {len(equipments)}품목 {pills}</div></div>'
                f'<div class="hud-card"><div class="hud-label">📤 CHECK-OUT / 대여 일시</div><div class="hud-value">{html.escape(rent_start or "확인 불가")}</div></div>'
                f'<div class="hud-card"><div class="hud-label">📥 RETURN / 반납 일시</div><div class="hud-value">{html.escape(rent_end or "확인 불가")}</div></div>'
                '</div>',
                unsafe_allow_html=True
            )

            cal_s, cal_e = get_cal_datetime(rent_start), get_cal_datetime(rent_end)
            if cal_s and cal_e:
                cal_det = re.sub(r'--\s*\d+EA', r'<b>\g<0></b>', result.strip())
                cal_det = re.sub(r'\(\d+\)\s*강남', r'<b>\g<0></b>', cal_det).replace('\n', '<br>')
                cal_url = (
                    f"https://calendar.google.com/calendar/render?action=TEMPLATE"
                    f"&text={urllib.parse.quote(name_str)}&dates={cal_s}/{cal_e}&details={urllib.parse.quote(cal_det)}"
                )
                st.markdown(
                    f'<a class="cal-btn" href="{cal_url}" target="_blank">📅 구글 캘린더에 스케줄 바로 추가하기</a>'
                    f'<div class="cal-caption">캘린더 제목: <b>{html.escape(name_str)}</b> · 수량(-- EA) 및 <b>(번호) 강남</b> 장비 자동 볼드 적용</div>',
                    unsafe_allow_html=True
                )

            t1, t2 = st.tabs(["📋 출고 명세서 (확인 및 수동 복사)", "⚡ 원클릭 복사"])
            with t1:
                st.text_area("결과 텍스트 (Ctrl+A, Ctrl+C)", result.strip(), height=300)
            with t2:
                st.caption("우측 상단 복사 아이콘을 클릭하면 전체 텍스트가 한 번에 복사됩니다.")
                st.code(result.strip(), language=None)

            # 강남 반입 장비 자동 정산기
            tot_1d = d["total_1d"] or sum(parse_krw(r[4]) for r in raw_rows)
            if tot_1d > 0 and d["gross_fee"] > 0:
                b_mult = round(d["gross_fee"] / tot_1d, 2)
            else:
                md = re.search(r'(\d+)\s*일', d["duration"])
                b_mult = float(md.group(1)) if md else 1.0

            grouped = []
            for no_c, r_nm, r_k, r_qt, r_pr in raw_rows:
                is_m = bool(re.match(r'^\d+$', no_c.strip()))
                mq = re.search(r'^(\d+)', r_qt.strip())
                q_num = int(mq.group(1)) if mq else 1
                cnm = re.sub(r'\s+', ' ', re.sub(r'부천장비|합정장비|강남장비', '', re.sub(r'^[ㄴ└]\s*', '', re.sub(r'^[ㄴ└L]\s*(?=daypay)', '', r_nm)))).strip()
                codes, gn_u, tot_tag = analyze_k_branch(r_k, r_nm, q_num)
                node = {"name": cnm, "codes": " ".join(codes), "qty": q_num, "gn_u": gn_u, "tot_tag": tot_tag, "p1d": parse_krw(r_pr), "children": []}
                if is_m or not grouped:
                    grouped.append(node)
                else:
                    grouped[-1]["children"].append(node)

            gn_rows = []
            for g in grouped:
                if g["gn_u"] > 0:
                    rt = (g["gn_u"] / g["tot_tag"]) if g["tot_tag"] > 0 else 1.0
                    gn_rows.append({"포함": True, "장비명": g["name"], "관리번호": g["codes"] or "강남", "수량": g["gn_u"], "1일 금액": int(round(g["p1d"] * rt)), "일수(배수)": float(b_mult), "직접입력 금액": float("nan"), "메모": "세트/무료(-WO)" if g["p1d"] == 0 else ""})
                elif g["tot_tag"] == 0 and any(c["gn_u"] > 0 for c in g["children"]):
                    c_gn, c_tot = sum(c["gn_u"] for c in g["children"]), sum(c["tot_tag"] for c in g["children"])
                    rt = (c_gn / c_tot) if c_tot > 0 else 1.0
                    gn_rows.append({"포함": True, "장비명": g["name"], "관리번호": "SET", "수량": g["qty"], "1일 금액": int(round(g["p1d"] * rt)), "일수(배수)": float(b_mult), "직접입력 금액": float("nan"), "메모": "하위 강남 구성품 세트"})
                for c in g["children"]:
                    if c["gn_u"] > 0:
                        crt = (c["gn_u"] / c["tot_tag"]) if c["tot_tag"] > 0 else 1.0
                        cp1 = int(round(c["p1d"] * crt))
                        gn_rows.append({"포함": True, "장비명": f"ㄴ {c['name']}", "관리번호": c["codes"] or "강남", "수량": c["gn_u"], "1일 금액": cp1, "일수(배수)": float(b_mult), "직접입력 금액": float("nan"), "메모": f"{g['name']} 구성품" if cp1 == 0 else ""})

            dur_b = f"{d['duration']} · {b_mult:g}배 적용" if d["duration"] else f"{b_mult:g}배 적용"
            st.markdown(
                f'<div class="gn-panel"><p class="gn-panel-title">🚚 강남 지점 반입 장비 내역 및 정산서 ({dur_b})</p>'
                f'<p class="gn-panel-sub">계약서에서 강남 장비(2자리 관리번호)와 금액을 자동 분류합니다. 셀을 더블클릭해 단가를 수정하거나 맨 아래 + 행에 퀵비 등을 추가할 수 있습니다.</p></div>',
                unsafe_allow_html=True
            )

            if gn_rows:
                base_df = pd.DataFrame(gn_rows)
            else:
                base_df = pd.DataFrame({"포함": pd.Series(dtype="bool"), "장비명": pd.Series(dtype="str"), "관리번호": pd.Series(dtype="str"), "수량": pd.Series(dtype="int64"), "1일 금액": pd.Series(dtype="int64"), "일수(배수)": pd.Series(dtype="float64"), "직접입력 금액": pd.Series(dtype="float64"), "메모": pd.Series(dtype="str")})
                st.info("이번 계약서에는 자동 감지된 강남 지점 장비가 없습니다. 수동 추가가 필요하면 아래 표의 '+' 행을 클릭해 입력해 주세요.")
            base_df["직접입력 금액"] = pd.to_numeric(base_df["직접입력 금액"], errors="coerce").astype("float64")

            co1, co2 = st.columns(2)
            with co1:
                p_basis = st.radio("금액 계산 기준", ["총 대여금액 (일수·배수 반영)", "1일 단가 기준"], horizontal=True)
            with co2:
                s_rate = st.number_input("강남 정산 비율 (%)", min_value=0, max_value=100, value=100, step=5)

            ed_df = st.data_editor(
                base_df,
                key=f"gn_ed_{uploaded_file.name}_{uploaded_file.size}",
                num_rows="dynamic",
                use_container_width=True,
                hide_index=True,
                column_config={
                    "포함": st.column_config.CheckboxColumn("포함", default=True, width="small"),
                    "장비명": st.column_config.TextColumn("장비명 / 항목", width="large"),
                    "관리번호": st.column_config.TextColumn("번호", width="small"),
                    "수량": st.column_config.NumberColumn("수량", min_value=1, step=1, default=1, width="small"),
                    "1일 금액": st.column_config.NumberColumn("1일 금액(원)", step=1000, default=0, format="₩%d"),
                    "일수(배수)": st.column_config.NumberColumn("배수", min_value=0.0, step=0.5, default=float(b_mult), format="%.1fx", width="small"),
                    "직접입력 금액": st.column_config.NumberColumn("직접입력 금액(선택)", step=1000, format="₩%d"),
                    "메모": st.column_config.TextColumn("메모", width="medium")
                }
            )

            m_ds = re.search(r'(?:20\d{2}[-/.])?(\d{1,2}[-/.]\d{1,2})', rent_start)
            d_short = m_ds.group(1).replace('-', '/').replace('.', '/') if m_ds else ""
            fin_items, s_1d, s_gr, s_st = [], 0, 0, 0

            for _, r in ed_df.iterrows():
                if pd.notna(r.get("포함")) and not bool(r.get("포함")):
                    continue
                nm = str(r.get("장비명") or "").strip()
                if not nm or nm.lower() == "nan":
                    continue
                cd = "" if str(r.get("관리번호") or "").strip().lower() == "nan" else str(r.get("관리번호") or "").strip()
                qt = int(r["수량"]) if pd.notna(r.get("수량")) else 1
                p1 = int(r["1일 금액"]) if pd.notna(r.get("1일 금액")) else 0
                ml = float(r["일수(배수)"]) if pd.notna(r.get("일수(배수)")) else float(b_mult)
                eml = 1.0 if p_basis == "1일 단가 기준" else ml

                if pd.notna(r.get("직접입력 금액")):
                    gr = st_amt = int(round(float(r.get("직접입력 금액"))))
                    cnote = "직접입력"
                else:
                    gr = int(round(p1 * eml))
                    st_amt = int(round(gr * (s_rate / 100.0)))
                    cnote = f"1일 ₩{p1:,} × {eml:g}" if eml != 1.0 and p1 > 0 else ""

                mm = "" if str(r.get("메모") or "").strip().lower() == "nan" else str(r.get("메모") or "").strip()
                s_1d += p1
                s_gr += gr
                s_st += st_amt
                fin_items.append({"계약키": f"{name_str}_{rent_start}", "대여일시": rent_start or "확인 불가", "반납일시": rent_end or "확인 불가", "대여자": name_str, "장비명": nm, "관리번호": cd, "수량": qt, "1일 금액": p1, "적용배수": eml, "대여 총액": gr, "정산 금액": st_amt, "계산내역": cnote, "메모": mm})

            if fin_items:
                rl = f" (정산비율 {s_rate}% 적용)" if s_rate != 100 else ""
                st.markdown(
                    f'<div class="gn-summary-bar"><span class="gn-sum-label">강남 반입 {len(fin_items)}항목 · 1일 합계 ₩{s_1d:,} · 대여 총액 ₩{s_gr:,}{rl}</span>'
                    f'<span class="gn-sum-amount">최종 정산 합계: ₩{s_st:,}</span></div>',
                    unsafe_allow_html=True
                )

                p_info = f"{rent_start} ~ {rent_end}" + (f" ({d['duration']})" if d["duration"] else "")
                g_lines = [f"🚚 [강남 장비 내역] {name_str}", f"📅 일정: {p_info}", ""]
                t_lines = []
                for it in fin_items:
                    cp = f" {it['관리번호']}" if it["관리번호"] and it["관리번호"] != "SET" else ""
                    qp = f" -- {it['수량']}EA" if it["수량"] > 1 else ""
                    dt = [x for x in (it["계산내역"], it["메모"]) if x]
                    dp = f" ({', '.join(dt)})" if dt else ""
                    pb = "" if it["장비명"].startswith("ㄴ") else "- "
                    g_lines.append(f"{pb}{it['장비명']}{cp}{qp} : ₩{it['정산 금액']:,}{dp}")
                    t_lines.append("\t".join([d_short or it["대여일시"], it["대여자"], it["장비명"], it["관리번호"], str(it["수량"]), str(it["1일 금액"]), f"{it['적용배수']:g}", str(it["정산 금액"]), it["메모"]]))
                g_lines.extend(["", f"▶ 강남 장비 정산 합계: ₩{s_st:,}"])

                gt1, gt2 = st.tabs(["💬 카톡·메모 공유용 정산서", "📊 엑셀·구글시트 바로 붙여넣기 (Ctrl+V)"])
                with gt1:
                    st.code("\n".join(g_lines), language=None)
                with gt2:
                    st.code("\n".join(t_lines), language=None)

                if st.button("📥 아래 '누적 정산 장바구니'에 이 계약서 담기", use_container_width=True):
                    ck = f"{name_str}_{rent_start}"
                    ex = [row for row in st.session_state["gangnam_ledger"] if row.get("계약키") != ck]
                    ex.extend(fin_items)
                    st.session_state["gangnam_ledger"] = ex
                    st.success(f"'{name_str}' 고객님의 강남 장비 {len(fin_items)}건이 장바구니에 저장되었습니다!")

        except Exception as e:
            st.error(f"오류 발생: {str(e)}")

    if st.session_state["gangnam_ledger"]:
        st.markdown("---")
        ldf = pd.DataFrame(st.session_state["gangnam_ledger"])
        ecols = ["대여일시", "반납일시", "대여자", "장비명", "관리번호", "수량", "1일 금액", "적용배수", "정산 금액", "메모"]
        vdf = ldf[ecols]
        st.subheader(f"🗂️ 누적 강남 장비 정산 장바구니 ({ldf['계약키'].nunique()}건 계약 · 총 ₩{int(vdf['정산 금액'].sum()):,})")
        st.dataframe(vdf, use_container_width=True, hide_index=True)

        cdl, ccl = st.columns([3, 1])
        with cdl:
            t_str = datetime.now().strftime("%Y%m%d")
            st.download_button(
                f"📊 엑셀(CSV) 일괄 다운로드 (강남장비_정산_{t_str}.csv)",
                vdf.to_csv(index=False).encode("utf-8-sig"),
                file_name=f"강남장비_정산_{t_str}.csv",
                mime="text/csv",
                use_container_width=True
            )
        with ccl:
            if st.button("🗑️ 장바구니 비우기", use_container_width=True):
                st.session_state["gangnam_ledger"] = []
                st.rerun()


selected_category = st.radio(
    "업무 카테고리 선택",
    options=["📄 계약서 자동 변환기 & 강남 정산", "🗓️ 월간 근무 스케줄표"],
    horizontal=True,
    label_visibility="collapsed"
)

if selected_category == "🗓️ 월간 근무 스케줄표":
    render_schedule_page()
else:
    render_contract_page()
