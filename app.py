import os
import subprocess
import streamlit as st
import re
import html
import urllib.parse
from datetime import datetime, timezone, timedelta
import pandas as pd
import pdfplumber


def get_version_date(default_date="261225"):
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


APP_VERSION = f"V{get_version_date('261225')}"

st.set_page_config(
    page_title=f"데이페이 계약서 자동 변환기_{APP_VERSION}",
    page_icon="🎬",
    layout="centered"
)

if "gangnam_ledger" not in st.session_state:
    st.session_state["gangnam_ledger"] = []

# 렌탈샵 데스크 콘솔 테마 CSS
st.markdown(
    """
<style>
.block-container, [data-testid="stMainBlockContainer"] { padding-top: 4.8rem !important; padding-bottom: 3rem !important; max-width: 820px; }
header[data-testid="stHeader"] { background: transparent !important; }
.rental-header { background: linear-gradient(135deg, #141821 0%, #1E2433 100%); border: 1px solid #2E364A; border-left: 5px solid #FF6B2C; border-radius: 12px; padding: 22px 24px; margin: 6px 0 20px 0; box-shadow: 0 8px 24px rgba(0,0,0,0.22); }
.rental-badge-row { display: flex; align-items: center; gap: 8px; margin-bottom: 12px; flex-wrap: wrap; }
.badge-console { background: rgba(255,107,44,0.16); color: #FF8A57; border: 1px solid rgba(255,107,44,0.4); font-size: 11px; font-weight: 700; letter-spacing: 0.8px; padding: 4px 10px; border-radius: 999px; line-height: 1.2; }
.badge-branch { background: rgba(59,130,246,0.15); color: #7BB2FF; border: 1px solid rgba(59,130,246,0.35); font-size: 11px; font-weight: 600; padding: 4px 10px; border-radius: 999px; line-height: 1.2; }
.badge-ready { margin-left: auto; background: rgba(16,185,129,0.14); color: #34D399; border: 1px solid rgba(16,185,129,0.35); font-size: 11px; font-weight: 700; padding: 4px 10px; border-radius: 999px; line-height: 1.2; }
.rental-title { color: #F8FAFC; font-size: 22px; font-weight: 800; margin: 0; line-height: 1.4; letter-spacing: -0.3px; }
.rental-sub { color: #94A3B8; font-size: 13.5px; margin: 6px 0 0 0; line-height: 1.5; }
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
  <p class="rental-title">🎬 데이페이 계약서 자동 변환기_{APP_VERSION}</p>
  <p class="rental-sub">임대차계약서 PDF 스캔을 통해 출고 장비 리스트 추출, 강남 반입 장비 정산 및 구글 캘린더 스케줄을 즉시 처리합니다.</p>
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
    nums_str = match.group(1)
    nums = re.split(r'[,、]', nums_str)
    res = []
    for n in nums:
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
    gangnam_codes = []
    bucheon_codes = []
    for km in re.finditer(r'\bK\d{4,5}-((?:\d+(?:\s*[,、]\s*\d+)*))', raw_k):
        nums = [n.strip() for n in re.split(r'[,、]', km.group(1)) if n.strip()]
        for n in nums:
            if len(n) == 2:
                gangnam_codes.append(f"({n})")
            elif len(n) == 3:
                bucheon_codes.append(f"({n})")

    combined = f"{raw_k} {raw_name}"
    gn_word_cnt = len(re.findall(r'강남장비|합정장비', combined))
    bc_word_cnt = len(re.findall(r'부천장비', combined))
    gn_units = len(gangnam_codes) + gn_word_cnt
    bc_units = len(bucheon_codes) + bc_word_cnt

    if gn_units > 0 and bc_units == 0 and gn_units < qty:
        if len(gangnam_codes) == 0 and gn_word_cnt == 1:
            gn_units = qty

    return gangnam_codes, gn_units, (gn_units + bc_units)


uploaded_file = st.file_uploader("📂 임대차계약서 PDF 파일을 드래그하여 올려주세요", type=["pdf"])

if uploaded_file is not None:
    try:
        text = ""
        equipments = []
        raw_equip_rows = []
        table_total_1d = 0
        gross_rental_fee = 0
        duration_label = ""

        with pdfplumber.open(uploaded_file) as pdf:
            for page in pdf.pages:
                extracted = page.extract_text(layout=True)
                if extracted:
                    text += extracted + "\n"

                tables = page.extract_tables()
                for table in tables:
                    is_equip_table = False
                    idx_no, idx_name, idx_k, idx_qty, idx_price = 0, 1, 2, 3, 4

                    for row in table:
                        row_strs = [str(cell or '').strip() for cell in row]

                        for ci in range(len(row_strs) - 1):
                            key_clean = re.sub(r'\s+', '', row_strs[ci])
                            val_cell = row_strs[ci + 1]
                            if key_clean == '총대여시간' and val_cell and not duration_label:
                                duration_label = val_cell.replace('\n', ' ').strip()
                            elif key_clean in ('렌탈금액', '대여금액') and val_cell and gross_rental_fee == 0:
                                parsed_fee = parse_krw(val_cell)
                                if parsed_fee > 0:
                                    gross_rental_fee = parsed_fee

                        if not is_equip_table:
                            if any("품명" in c.replace(" ", "") or "관리번호" in c.replace(" ", "") for c in row_strs):
                                is_equip_table = True
                                for ci, c in enumerate(row_strs):
                                    ch = c.replace(" ", "").replace("\n", "")
                                    if ch.upper() == "NO":
                                        idx_no = ci
                                    elif "품명" in ch:
                                        idx_name = ci
                                    elif "관리번호" in ch:
                                        idx_k = ci
                                    elif "수량" in ch:
                                        idx_qty = ci
                                    elif "금액" in ch:
                                        idx_price = ci
                            continue

                        if is_equip_table:
                            if any('TOTAL' in c.upper() for c in row_strs):
                                for ci, c in enumerate(row_strs):
                                    if 'TOTAL' in c.upper():
                                        for next_c in row_strs[ci + 1:]:
                                            p_tot = parse_krw(next_c)
                                            if p_tot > 0:
                                                table_total_1d += p_tot
                                                break
                                is_equip_table = False
                                break

                            if not row_strs or len(row_strs) <= idx_name:
                                continue

                            no_col = row_strs[idx_no] if idx_no < len(row_strs) else ""
                            raw_name_col = row_strs[idx_name].replace('\n', ' ').strip()
                            if not raw_name_col:
                                continue

                            raw_k_col = row_strs[idx_k].replace('\n', ' ').strip() if idx_k < len(row_strs) else ""
                            qty_col = row_strs[idx_qty].replace('\n', ' ').strip() if idx_qty < len(row_strs) else "1"
                            price_col = row_strs[idx_price].replace('\n', ' ').strip() if idx_price < len(row_strs) else ""

                            raw_equip_rows.append((no_col, raw_name_col, raw_k_col, qty_col, price_col))

                            name_col = re.sub(r'^[ㄴ└]\s*', '', raw_name_col)
                            name_col = re.sub(r'부천장비|합정장비|강남장비', '', name_col)

                            k_col = raw_k_col
                            if k_col:
                                k_col = re.sub(r'\bK\d{4,5}-((?:\d+(?:\s*[,、]\s*\d+)*))', format_k_number, k_col)
                                k_col = re.sub(r'\bK\d{4,5}\b', '', k_col)
                                k_col = re.sub(r'부천장비|합정장비|강남장비', '', k_col)
                                k_col = re.sub(r'\(\s*\)', '', k_col)
                                k_col = re.sub(r'^[\s,、]+|[\s,、]+$', '', k_col).strip()

                            full_name = name_col
                            if k_col:
                                full_name += f" {k_col}"
                            full_name = re.sub(r'\s+', ' ', full_name).strip()

                            is_main = bool(re.match(r'^\d+$', no_col))
                            match = re.search(r'^(\d+)', qty_col)
                            qty = match.group(1) if match else '1'

                            prefix = "- " if is_main else "ㄴ "
                            if qty == '1':
                                equipments.append(f"{prefix}{full_name}")
                            else:
                                equipments.append(f"{prefix}{full_name} -- {qty}EA")

        if not duration_label:
            m_dur = re.search(r'총\s*대여시간[\s\|:]*(\d+\s*(?:일|시간))', text)
            if m_dur:
                duration_label = m_dur.group(1).strip()
        if gross_rental_fee == 0:
            m_fee = re.search(r'(?:렌탈\s*금액|대여\s*금액)[\s\|:]*₩?\s*([\d,]+)', text)
            if m_fee:
                gross_rental_fee = int(m_fee.group(1).replace(',', ''))

        renter_name = ""
        rent_start = ""
        rent_end = ""

        lines = [line.strip() for line in text.split('\n') if line.strip()]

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

            chunks = re.split(r'\s{2,}', cleaned)
            valid = []
            for c in chunks:
                c = c.strip()
                if not c:
                    continue
                if re.match(r'^(\d+시간|\d+일|₩?\s*[\d,]+|-?WO|-?W0|OM-|0|\d+)$', c, re.IGNORECASE):
                    continue
                valid.append(c)
            return " ".join(valid)

        remarks_lines = []
        in_remarks = False

        for line_str in lines:
            if "임차인" in line_str and not renter_name:
                name_clean = re.sub(r'(임차인|성명|귀하|:|\||계약회사명)', '', line_str).strip()
                name_clean = re.sub(r'\s{2,}', ' ', name_clean).strip()
                if name_clean and not re.search(r'\d{6}-\d', name_clean):
                    renter_name = name_clean

            if not rent_start and re.search(r'(수령지점\s*/?\s*일시|대여일시|대여기간)', line_str):
                clean_str = re.sub(r'.*(수령지점\s*/?\s*일시|대여일시|대여기간)[\s:\|]*', '', line_str).strip()
                if clean_str:
                    rent_start = clean_str

            if not rent_end and re.search(r'(반납지점\s*/?\s*일시|반납일시)', line_str):
                clean_str = re.sub(r'.*(반납지점\s*/?\s*일시|반납일시)[\s:\|]*', '', line_str).strip()
                if clean_str:
                    rent_end = clean_str

            if "TOTAL" in line_str.upper():
                in_remarks = True
                clean_total = line_str.split('TOTAL')[0].replace('|', '').strip()
                clean_total = re.sub(r'^(비\s*고|비|고)\s*', '', clean_total).strip()
                result_text = clean_remarks_text(clean_total)
                if result_text:
                    remarks_lines.append(result_text)
                continue

            if in_remarks:
                if "입금은행" in line_str or "국내 최고 수준" in line_str or "고객지원센터" in line_str:
                    continue
                if re.search(r'PAGE\s*\d+/\d+', line_str.upper()):
                    continue

                left_chunk = line_str.split('|')[0].strip()
                left_chunk = re.sub(r'^(비\s*고|비|고)\s*', '', left_chunk).strip()
                left_chunk = re.sub(r'[-—]*\s*PAGE\s*\d+/\d+\s*[-—]*', '', left_chunk, flags=re.IGNORECASE).strip()

                result_text = clean_remarks_text(left_chunk)
                if result_text:
                    remarks_lines.append(result_text)
                continue

        remarks = "\n".join(remarks_lines).strip()

        def get_cal_datetime(dt_string):
            if not dt_string:
                return None
            match = re.search(r'(?:(20\d{2})[-/.])?(\d{1,2})[-/.](\d{1,2})\s+(\d{1,2}:\d{2})', dt_string)
            if match:
                year = match.group(1) if match.group(1) else str(datetime.now().year)
                month = match.group(2).zfill(2)
                day = match.group(3).zfill(2)
                time_str = match.group(4).replace(":", "") + "00"
                return f"{year}{month}{day}T{time_str}"
            return None

        cal_start = get_cal_datetime(rent_start)
        cal_end = get_cal_datetime(rent_end)
        name_str = renter_name if renter_name else '이름없음'

        # 기존 출고 명세서 텍스트 (100% 동일 양식 유지)
        result = f"👤 대여자: {name_str}\n"
        result += f"📅 대여 일시: {rent_start if rent_start else '확인 불가'}\n"
        result += f"📅 반납 일시: {rent_end if rent_end else '확인 불가'}\n\n"
        result += "*장비 목록\n"

        if equipments:
            for eq in equipments:
                result += f"{eq}\n"
        else:
            result += "- 장비 목록을 자동으로 찾을 수 없습니다.\n"

        if remarks:
            result += f"\n*비고\n{remarks}\n"

        gangnam_count = sum(1 for eq in equipments if re.search(r'\(\d+\)\s*강남', eq))
        multi_qty_count = sum(1 for eq in equipments if re.search(r'--\s*\d+EA', eq))

        status_pills = ""
        if gangnam_count > 0:
            status_pills += f'<span class="pill-gangnam">🚚 강남 장비 {gangnam_count}건</span>'
        if multi_qty_count > 0:
            status_pills += f'<span class="pill-multi">📦 복수 수량 {multi_qty_count}건</span>'
        if not status_pills:
            status_pills = '<span class="pill-ok">✅ 지점 내 출고</span>'

        hud_html = (
            '<div class="hud-grid">'
            f'<div class="hud-card"><div class="hud-label">👤 CLIENT / 임차인</div><div class="hud-value">{html.escape(name_str)}</div></div>'
            f'<div class="hud-card"><div class="hud-label">🎥 GEAR CHECK / 출고 구성</div><div class="hud-value">총 {len(equipments)}품목 {status_pills}</div></div>'
            f'<div class="hud-card"><div class="hud-label">📤 CHECK-OUT / 대여 일시</div><div class="hud-value">{html.escape(rent_start if rent_start else "확인 불가")}</div></div>'
            f'<div class="hud-card"><div class="hud-label">📥 RETURN / 반납 일시</div><div class="hud-value">{html.escape(rent_end if rent_end else "확인 불가")}</div></div>'
            '</div>'
        )
        st.markdown(hud_html, unsafe_allow_html=True)

        if cal_start and cal_end:
            title_text = f"{name_str}"
            encoded_title = urllib.parse.quote(title_text)

            cal_details = result.strip()
            cal_details = re.sub(r'--\s*\d+EA', r'<b>\g<0></b>', cal_details)
            cal_details = re.sub(r'\(\d+\)\s*강남', r'<b>\g<0></b>', cal_details)
            cal_details = cal_details.replace('\n', '<br>')

            encoded_details = urllib.parse.quote(cal_details)
            cal_url = f"https://calendar.google.com/calendar/render?action=TEMPLATE&text={encoded_title}&dates={cal_start}/{cal_end}&details={encoded_details}"

            st.markdown(
                f'<a class="cal-btn" href="{cal_url}" target="_blank">'
                f'📅 구글 캘린더에 스케줄 바로 추가하기'
                f'</a>'
                f'<div class="cal-caption">캘린더 제목: <b>{html.escape(name_str)}</b> · 수량(-- EA) 및 <b>(번호) 강남</b> 장비 자동 볼드 적용</div>',
                unsafe_allow_html=True
            )

        tab1, tab2 = st.tabs(["📋 출고 명세서 (확인 및 수동 복사)", "⚡ 원클릭 복사"])
        with tab1:
            st.text_area("결과 텍스트 (Ctrl+A, Ctrl+C)", result.strip(), height=300)
        with tab2:
            st.caption("우측 상단 복사 아이콘을 클릭하면 전체 텍스트가 한 번에 복사됩니다.")
            st.code(result.strip(), language=None)

        # =====================================================================
        # ★ 강남 지점 반입 장비 항목 & 가격 자동 정산기
        # =====================================================================
        if table_total_1d == 0:
            table_total_1d = sum(parse_krw(r[4]) for r in raw_equip_rows)

        if table_total_1d > 0 and gross_rental_fee > 0:
            billing_mult = round(gross_rental_fee / table_total_1d, 2)
        else:
            m_days = re.search(r'(\d+)\s*일', duration_label)
            billing_mult = float(m_days.group(1)) if m_days else 1.0

        grouped_items = []
        for no_col, r_name, r_k, r_qty, r_price in raw_equip_rows:
            is_main_row = bool(re.match(r'^\d+$', no_col.strip()))
            m_q = re.search(r'^(\d+)', r_qty.strip())
            qty_num = int(m_q.group(1)) if m_q else 1
            p_1d = parse_krw(r_price)

            clean_nm = re.sub(r'^[ㄴ└L]\s*(?=daypay)', '', r_name)
            clean_nm = re.sub(r'^[ㄴ└]\s*', '', clean_nm)
            clean_nm = re.sub(r'부천장비|합정장비|강남장비', '', clean_nm)
            clean_nm = re.sub(r'\s+', ' ', clean_nm).strip()

            codes, gn_units, total_tagged = analyze_k_branch(r_k, r_name, qty_num)
            node = {
                "is_main": is_main_row,
                "name": clean_nm,
                "codes": " ".join(codes),
                "qty": qty_num,
                "gn_units": gn_units,
                "total_tagged": total_tagged,
                "price_1d": p_1d,
                "children": []
            }
            if is_main_row or not grouped_items:
                grouped_items.append(node)
            else:
                grouped_items[-1]["children"].append(node)

        gn_extracted_rows = []
        for g in grouped_items:
            if g["gn_units"] > 0:
                ratio = (g["gn_units"] / g["total_tagged"]) if g["total_tagged"] > 0 else 1.0
                gn_p1d = int(round(g["price_1d"] * ratio))
                gn_extracted_rows.append({
                    "포함": True,
                    "장비명": g["name"],
                    "관리번호": g["codes"] if g["codes"] else "강남",
                    "수량": int(g["gn_units"]),
                    "1일 금액": gn_p1d,
                    "일수(배수)": float(billing_mult),
                    "직접입력 금액": float("nan"),
                    "메모": "세트/무료(-WO)" if g["price_1d"] == 0 else ""
                })
            elif g["total_tagged"] == 0 and any(c["gn_units"] > 0 for c in g["children"]):
                c_gn = sum(c["gn_units"] for c in g["children"])
                c_tot = sum(c["total_tagged"] for c in g["children"])
                ratio = (c_gn / c_tot) if c_tot > 0 else 1.0
                gn_p1d = int(round(g["price_1d"] * ratio))
                gn_extracted_rows.append({
                    "포함": True,
                    "장비명": g["name"],
                    "관리번호": "SET",
                    "수량": int(g["qty"]),
                    "1일 금액": gn_p1d,
                    "일수(배수)": float(billing_mult),
                    "직접입력 금액": float("nan"),
                    "메모": "하위 강남 구성품 세트"
                })

            for c in g["children"]:
                if c["gn_units"] > 0:
                    c_ratio = (c["gn_units"] / c["total_tagged"]) if c["total_tagged"] > 0 else 1.0
                    c_p1d = int(round(c["price_1d"] * c_ratio))
                    gn_extracted_rows.append({
                        "포함": True,
                        "장비명": f"ㄴ {c['name']}",
                        "관리번호": c["codes"] if c["codes"] else "강남",
                        "수량": int(c["gn_units"]),
                        "1일 금액": c_p1d,
                        "일수(배수)": float(billing_mult),
                        "직접입력 금액": float("nan"),
                        "메모": f"{g['name']} 구성품" if c_p1d == 0 else ""
                    })

        dur_badge = f"{duration_label} · {billing_mult:g}배 적용" if duration_label else f"{billing_mult:g}배 적용"
        st.markdown(
            f'<div class="gn-panel">'
            f'<p class="gn-panel-title">🚚 강남 지점 반입 장비 내역 및 정산서 ({dur_badge})</p>'
            f'<p class="gn-panel-sub">계약서에서 강남 장비(2자리 관리번호)와 금액을 자동 분류합니다. 셀을 더블클릭해 단가를 수정하거나 맨 아래 + 행에 퀵비 등을 추가할 수 있습니다.</p>'
            f'</div>',
            unsafe_allow_html=True
        )

        if gn_extracted_rows:
            base_gn_df = pd.DataFrame(gn_extracted_rows)
        else:
            base_gn_df = pd.DataFrame({
                "포함": pd.Series(dtype="bool"),
                "장비명": pd.Series(dtype="str"),
                "관리번호": pd.Series(dtype="str"),
                "수량": pd.Series(dtype="int64"),
                "1일 금액": pd.Series(dtype="int64"),
                "일수(배수)": pd.Series(dtype="float64"),
                "직접입력 금액": pd.Series(dtype="float64"),
                "메모": pd.Series(dtype="str")
            })
            st.info("이번 계약서에는 자동 감지된 강남 지점 장비가 없습니다. 수동 추가가 필요하면 아래 표의 '+' 행을 클릭해 입력해 주세요.")

        base_gn_df["직접입력 금액"] = pd.to_numeric(base_gn_df["직접입력 금액"], errors="coerce").astype("float64")

        col_opt1, col_opt2 = st.columns([1, 1])
        with col_opt1:
            price_basis = st.radio(
                "금액 계산 기준",
                options=["총 대여금액 (일수·배수 반영)", "1일 단가 기준"],
                horizontal=True
            )
        with col_opt2:
            share_rate = st.number_input(
                "강남 정산 비율 (%)",
                min_value=0,
                max_value=100,
                value=100,
                step=5,
                help="예: 지점 간 50% 정산 시 50 입력 (기본 100%)"
            )

        file_uid = f"{uploaded_file.name}_{uploaded_file.size}"
        edited_gn_df = st.data_editor(
            base_gn_df,
            key=f"gn_editor_{file_uid}",
            num_rows="dynamic",
            use_container_width=True,
            hide_index=True,
            column_config={
                "포함": st.column_config.CheckboxColumn("포함", default=True, width="small"),
                "장비명": st.column_config.TextColumn("장비명 / 항목", width="large"),
                "관리번호": st.column_config.TextColumn("번호", width="small"),
                "수량": st.column_config.NumberColumn("수량", min_value=1, step=1, default=1, width="small"),
                "1일 금액": st.column_config.NumberColumn("1일 금액(원)", step=1000, default=0, format="₩%d"),
                "일수(배수)": st.column_config.NumberColumn("배수", min_value=0.0, step=0.5, default=float(billing_mult), format="%.1fx", width="small"),
                "직접입력 금액": st.column_config.NumberColumn("직접입력 금액(선택)", step=1000, format="₩%d", help="숫자를 입력하면 자동 계산 대신 해당 금액으로 고정됩니다 (퀵비·특수 단가 등)."),
                "메모": st.column_config.TextColumn("메모", width="medium")
            }
        )

        date_short = ""
        m_ds = re.search(r'(?:20\d{2}[-/.])?(\d{1,2}[-/.]\d{1,2})', rent_start)
        if m_ds:
            date_short = m_ds.group(1).replace('-', '/').replace('.', '/')

        final_gn_items = []
        total_1d_sum = 0
        total_gross_sum = 0
        total_settle_sum = 0

        for _, r in edited_gn_df.iterrows():
            inc_val = r.get("포함")
            if pd.notna(inc_val) and not bool(inc_val):
                continue
            nm = str(r.get("장비명") or "").strip()
            if not nm or nm.lower() == "nan":
                continue

            cd = str(r.get("관리번호") or "").strip()
            if cd.lower() == "nan":
                cd = ""
            qt = int(r["수량"]) if pd.notna(r.get("수량")) else 1
            p1 = int(r["1일 금액"]) if pd.notna(r.get("1일 금액")) else 0
            ml = float(r["일수(배수)"]) if pd.notna(r.get("일수(배수)")) else float(billing_mult)
            eff_ml = 1.0 if price_basis == "1일 단가 기준" else ml

            man_val = r.get("직접입력 금액")
            if pd.notna(man_val):
                gross_amt = int(round(float(man_val)))
                settle_amt = gross_amt
                calc_note = "직접입력"
            else:
                gross_amt = int(round(p1 * eff_ml))
                settle_amt = int(round(gross_amt * (share_rate / 100.0)))
                calc_note = f"1일 ₩{p1:,} × {eff_ml:g}" if eff_ml != 1.0 and p1 > 0 else ""

            mm = str(r.get("메모") or "").strip()
            if mm.lower() == "nan":
                mm = ""

            total_1d_sum += p1
            total_gross_sum += gross_amt
            total_settle_sum += settle_amt

            final_gn_items.append({
                "계약키": f"{name_str}_{rent_start}",
                "대여일시": rent_start if rent_start else "확인 불가",
                "반납일시": rent_end if rent_end else "확인 불가",
                "대여자": name_str,
                "장비명": nm,
                "관리번호": cd,
                "수량": qt,
                "1일 금액": p1,
                "적용배수": eff_ml,
                "대여 총액": gross_amt,
                "정산 금액": settle_amt,
                "계산내역": calc_note,
                "메모": mm
            })

        if final_gn_items:
            rate_label = f" (정산비율 {share_rate}% 적용)" if share_rate != 100 else ""
            st.markdown(
                f'<div class="gn-summary-bar">'
                f'<span class="gn-sum-label">강남 반입 {len(final_gn_items)}항목 · 1일 합계 ₩{total_1d_sum:,} · 대여 총액 ₩{total_gross_sum:,}{rate_label}</span>'
                f'<span class="gn-sum-amount">최종 정산 합계: ₩{total_settle_sum:,}</span>'
                f'</div>',
                unsafe_allow_html=True
            )

            period_info = f"{rent_start} ~ {rent_end}"
            if duration_label:
                period_info += f" ({duration_label})"
            gn_text_lines = [
                f"🚚 [강남 장비 내역] {name_str}",
                f"📅 일정: {period_info}",
                ""
            ]
            for it in final_gn_items:
                code_part = f" {it['관리번호']}" if it["관리번호"] and it["관리번호"] != "SET" else ""
                qty_part = f" -- {it['수량']}EA" if it["수량"] > 1 else ""
                detail_tags = [x for x in (it["계산내역"], it["메모"]) if x]
                detail_part = f" ({', '.join(detail_tags)})" if detail_tags else ""
                prefix_bullet = "" if it["장비명"].startswith("ㄴ") else "- "
                gn_text_lines.append(
                    f"{prefix_bullet}{it['장비명']}{code_part}{qty_part} : ₩{it['정산 금액']:,}{detail_part}"
                )
            gn_text_lines.append("")
            gn_text_lines.append(f"▶ 강남 장비 정산 합계: ₩{total_settle_sum:,}")
            gn_share_text = "\n".join(gn_text_lines)

            tsv_lines = []
            for it in final_gn_items:
                tsv_lines.append("\t".join([
                    date_short or it["대여일시"],
                    it["대여자"],
                    it["장비명"],
                    it["관리번호"],
                    str(it["수량"]),
                    str(it["1일 금액"]),
                    f"{it['적용배수']:g}",
                    str(it["정산 금액"]),
                    it["메모"]
                ]))
            gn_tsv_text = "\n".join(tsv_lines)

            gtab1, gtab2 = st.tabs(["💬 카톡·메모 공유용 정산서", "📊 엑셀·구글시트 바로 붙여넣기 (Ctrl+V)"])
            with gtab1:
                st.caption("우측 상단 복사 아이콘을 클릭해 카톡이나 정산 메모에 바로 붙여넣으세요.")
                st.code(gn_share_text, language=None)
            with gtab2:
                st.caption("복사 후 엑셀이나 구글 스프레드시트 셀에 Ctrl+V 하면 [날짜 | 대여자 | 장비명 | 번호 | 수량 | 1일금액 | 배수 | 정산금액 | 메모] 칸으로 자동 분리됩니다.")
                st.code(gn_tsv_text, language=None)

            if st.button("📥 아래 '누적 정산 장바구니'에 이 계약서 담기 (여러 건 모아서 엑셀 저장)", use_container_width=True):
                contract_key = f"{name_str}_{rent_start}"
                existing = [row for row in st.session_state["gangnam_ledger"] if row.get("계약키") != contract_key]
                existing.extend(final_gn_items)
                st.session_state["gangnam_ledger"] = existing
                st.success(f"'{name_str}' 고객님의 강남 장비 {len(final_gn_items)}건이 누적 정산 장바구니에 저장되었습니다!")

    except Exception as e:
        st.error(f"오류 발생: {str(e)}")

if st.session_state["gangnam_ledger"]:
    st.markdown("---")
    ledger_df = pd.DataFrame(st.session_state["gangnam_ledger"])
    export_cols = ["대여일시", "반납일시", "대여자", "장비명", "관리번호", "수량", "1일 금액", "적용배수", "정산 금액", "메모"]
    view_df = ledger_df[export_cols]
    grand_total = int(view_df["정산 금액"].sum())
    contract_cnt = ledger_df["계약키"].nunique()

    st.subheader(f"🗂️ 누적 강남 장비 정산 장바구니 ({contract_cnt}건 계약 · 총 ₩{grand_total:,})")
    st.dataframe(view_df, use_container_width=True, hide_index=True)

    c_dl, c_clear = st.columns([3, 1])
    with c_dl:
        csv_bytes = view_df.to_csv(index=False).encode("utf-8-sig")
        today_str = datetime.now().strftime("%Y%m%d")
        st.download_button(
            label=f"📊 엑셀(CSV) 파일로 일괄 다운로드 (강남장비_정산_{today_str}.csv)",
            data=csv_bytes,
            file_name=f"강남장비_정산_{today_str}.csv",
            mime="text/csv",
            use_container_width=True
        )
    with c_clear:
        if st.button("🗑️ 장바구니 비우기", use_container_width=True):
            st.session_state["gangnam_ledger"] = []
            st.rerun()
