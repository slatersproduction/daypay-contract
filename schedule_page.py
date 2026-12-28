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
                    if
