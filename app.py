import streamlit as st
import re
import html
import urllib.parse
from datetime import datetime
import pdfplumber

st.set_page_config(
    page_title="데이페이 계약서 자동 변환기_V261221",
    page_icon="🎬",
    layout="centered"
)

# 렌탈샵 데스크 콘솔 테마 CSS
st.markdown("""
<style>
    .block-container {
        padding-top: 2rem;
        padding-bottom: 3rem;
        max-width: 820px;
    }
    .rental-header {
        background: linear-gradient(135deg, #141821 0%, #1E2433 100%);
        border: 1px solid #2E364A;
        border-left: 5px solid #FF6B2C;
        border-radius: 12px;
        padding: 20px 24px;
        margin-bottom: 20px;
        box-shadow: 0 8px 24px rgba(0, 0, 0, 0.22);
    }
    .rental-badge-row {
        display: flex;
        align-items: center;
        gap: 8px;
        margin-bottom: 10px;
        flex-wrap: wrap;
    }
    .badge-console {
        background-color: rgba(255, 107, 44, 0.16);
        color: #FF8A57;
        border: 1px solid rgba(255, 107, 44, 0.4);
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 0.8px;
        padding: 3px 9px;
        border-radius: 999px;
    }
    .badge-branch {
        background-color: rgba(59, 130, 246, 0.15);
        color: #7BB2FF;
        border: 1px solid rgba(59, 130, 246, 0.35);
        font-size: 11px;
        font-weight: 600;
        padding: 3px 9px;
        border-radius: 999px;
    }
    .badge-ready {
        margin-left: auto;
        background-color: rgba(16, 185, 129, 0.14);
        color: #34D399;
        border: 1px solid rgba(16, 185, 129, 0.35);
        font-size: 11px;
        font-weight: 700;
        padding: 3px 10px;
        border-radius: 999px;
    }
    .rental-title {
        color: #F8FAFC;
        font-size: 22px;
        font-weight: 800;
        margin: 0;
        letter-spacing: -0.3px;
    }
    .rental-sub {
        color: #94A3B8;
        font-size: 13px;
        margin-top: 6px;
        margin-bottom: 0;
    }
    [data-testid="stFileUploader"] {
        border: 1.5px dashed rgba(255, 107, 44, 0.45);
        border-radius: 12px;
        padding: 10px 14px;
        background-color: rgba(255, 107, 44, 0.03);
    }
    .hud-grid {
        display: grid;
        grid-template-columns: repeat(2, 1fr);
        gap: 10px;
        margin-top: 12px;
        margin-bottom: 16px;
    }
    @media (max-width: 560px) {
        .hud-grid {
            grid-template-columns: 1fr;
        }
    }
    .hud-card {
        background-color: #161B26;
        border: 1px solid #2A3244;
        border-radius: 10px;
        padding: 12px 15px;
    }
    .hud-label {
        color: #8A99AD;
        font-size: 11px;
        font-weight: 700;
        letter-spacing: 0.6px;
        text-transform: uppercase;
        margin-bottom: 4px;
    }
    .hud-value {
        color: #F1F5F9;
        font-size: 14.5px;
        font-weight: 700;
        word-break: keep-all;
    }
    .pill-gangnam {
        display: inline-block;
        background-color: rgba(245, 158, 11, 0.18);
        color: #FBBF24;
        border: 1px solid rgba(245, 158, 11, 0.45);
        font-size: 11.5px;
        font-weight: 700;
        padding: 2px 8px;
        border-radius: 6px;
        margin-left: 6px;
    }
    .pill-multi {
        display: inline-block;
        background-color: rgba(59, 130, 246, 0.18);
        color: #60A5FA;
        border: 1px solid rgba(59, 130, 246, 0.4);
        font-size: 11.5px;
        font-weight: 700;
        padding: 2px 8px;
        border-radius: 6px;
        margin-left: 6px;
    }
    .pill-ok {
        display: inline-block;
        background-color: rgba(16, 185, 129, 0.16);
        color: #34D399;
        border: 1px solid rgba(16, 185, 129, 0.35);
        font-size: 11.5px;
        font-weight: 700;
        padding: 2px 8px;
        border-radius: 6px;
        margin-left: 6px;
    }
    .cal-btn {
        display: block;
        width: 100%;
        background: linear-gradient(135deg, #2563EB 0%, #1D4ED8 100%);
        color: #FFFFFF !important;
        text-align: center;
        text-decoration: none !important;
        padding: 14px 20px;
        border-radius: 10px;
        font-size: 16px;
        font-weight: 800;
        border: 1px solid #3B82F6;
        box-shadow: 0 4px 14px rgba(37, 99, 235, 0.35);
        transition: all 0.15s ease-in-out;
        margin-bottom: 6px;
    }
    .cal-btn:hover {
        background: linear-gradient(135deg, #3B82F6 0%, #2563EB 100%);
        box-shadow: 0 6px 20px rgba(59, 130, 246, 0.5);
        transform: translateY(-1px);
    }
    .cal-caption {
        color: #8A99AD;
        font-size: 12px;
        text-align: center;
        margin-bottom: 18px;
    }
    textarea {
        font-family: "Pretendard", "Apple SD Gothic Neo", "Malgun Gothic", monospace !important;
        line-height: 1.55 !important;
    }
</style>

<div class="rental-header">
    <div class="rental-badge-row">
        <span class="badge-console">CINE &amp; GEAR RENTAL DESK</span>
        <span class="badge-branch">부천 · 강남 지점 연동</span>
        <span class="badge-ready">● SYSTEM READY</span>
    </div>
    <p class="rental-title">🎬 데이페이 계약서 자동 변환기_V261221</p>
    <p class="rental-sub">임대차계약서 PDF 스캔을 통해 출고 장비 리스트 추출 및 구글 캘린더 스케줄을 즉시 등록합니다.</p>
</div>
""", unsafe_allow_html=True)

uploaded_file = st.file_uploader("📂 임대차계약서 PDF 파일을 드래그하여 올려주세요", type=["pdf"])

if uploaded_file is not None:
    try:
        text = ""
        equipments = []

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

        with pdfplumber.open(uploaded_file) as pdf:
            for page in pdf.pages:
                # 1. 텍스트 추출 (임차인, 대여/반납 일시, 비고란 용도)
                extracted = page.extract_text(layout=True)
                if extracted:
                    text += extracted + "\n"

                # 2. 표 셀 단위 정밀 추출 (장비 목록 줄바꿈 꼬임 방지)
                tables = page.extract_tables()
                for table in tables:
                    is_equip_table = False
                    for row in table:
                        row_strs = [str(cell or '').strip() for cell in row]

                        if not is_equip_table:
                            if any("품명" in c.replace(" ", "") or "관리번호" in c.replace(" ", "") for c in row_strs):
                                is_equip_table = True
                            continue

                        if is_equip_table:
                            if any('TOTAL' in c.upper() for c in row_strs):
                                is_equip_table = False
                                break

                            if not row_strs or len(row_strs) < 2:
                                continue

                            no_col = row_strs[0]
                            name_col = row_strs[1].replace('\n', ' ').strip()

                            if not name_col:
                                continue

                            k_col = row_strs[2].replace('\n', ' ').strip() if len(row_strs) > 2 else ""
                            qty_col = row_strs[3].replace('\n', ' ').strip() if len(row_strs) > 3 else "1"

                            name_col = re.sub(r'^[ㄴ└]\s*', '', name_col)
                            name_col = re.sub(r'부천장비|합정장비|강남장비', '', name_col)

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

        renter_name = ""
        rent_start = ""
        rent_end = ""

        lines = [line.strip() for line in text.split('\n') if line.strip()]

        # 비고란 결제/금액 문구 정리 함수
        def clean_remarks_text(raw_text):
            pat_list = [
                r'수량\s*\d+',
                r'사용\s*포인트\s*\d*',
                r'총\s*대여시간\s*\d*(일|시간)?',
                r'소계\s*₩?\s*[\d,]*',
                r'부가세\s*₩?\s*[\d,]*',
                r'추가\s*요금\s*[A-Za-z0-9\-]*',
                r'총합계.*?(₩?\s*[\d,]+)?',
                r'연장\s*요금',
                r'대여\s*금액',
                r'할인\s*합계',
                r'안심\s*합계',
                r'안심\s*보험',
                r'렌탈\s*금액',
                r'보증금',
                r'\(?\s*포함\s*\)?',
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

        # 최종 텍스트 양식 구성 (기존 양식 100% 보존)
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

        # 렌탈 데스크 출고 요약 HUD 카드
        gangnam_count = sum(1 for eq in equipments if re.search(r'\(\d+\)\s*강남', eq))
        multi_qty_count = sum(1 for eq in equipments if re.search(r'--\s*\d+EA', eq))

        status_pills = ""
        if gangnam_count > 0:
            status_pills += f'<span class="pill-gangnam">🚚 강남 장비 {gangnam_count}건</span>'
        if multi_qty_count > 0:
            status_pills += f'<span class="pill-multi">📦 복수 수량 {multi_qty_count}건</span>'
        if not status_pills:
            status_pills = '<span class="pill-ok">✅ 지점 내 출고</span>'

        st.markdown(f"""
        <div class="hud-grid">
            <div class="hud-card">
                <div class="hud-label">👤 CLIENT / 임차인</div>
                <div class="hud-value">{html.escape(name_str)}</div>
            </div>
            <div class="hud-card">
                <div class="hud-label">🎥 GEAR CHECK / 출고 구성</div>
                <div class="hud-value">총 {len(equipments)}품목 {status_pills}</div>
            </div>
            <div class="hud-card">
                <div class="hud-label">📤 CHECK-OUT / 대여 일시</div>
                <div class="hud-value">{html.escape(rent_start if rent_start else '확인 불가')}</div>
            </div>
            <div class="hud-card">
                <div class="hud-label">📥 RETURN / 반납 일시</div>
                <div class="hud-value">{html.escape(rent_end if rent_end else '확인 불가')}</div>
            </div>
        </div>
        """, unsafe_allow_html=True)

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
            st.text_area("결과 텍스트 (Ctrl+A, Ctrl+C)", result.strip(), height=340)
        with tab2:
            st.caption("우측 상단 복사 아이콘을 클릭하면 전체 텍스트가 한 번에 복사됩니다.")
            st.code(result.strip(), language=None)

    except Exception as e:
        st.error(f"오류 발생: {str(e)}")
