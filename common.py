import requests
import streamlit as st

HEADERS = [
    "ID", "التاريخ", "الاسم", "الهاتف", "العنوان", "رابط الموقع",
    "نوع المنظومة", "حجم المنظومة (kW)", "عدد الألواح", "آخر تنظيف",
    "الوقت المناسب", "العرض", "ملاحظات الزبون",
    "الحالة", "الموعد المحدد", "ملاحظات الإداري",
]
STATUSES = ["جديد", "تم التواصل", "تم تحديد الموعد", "تم التنفيذ", "ملغي"]

RTL_CSS = """
<style>
.stApp, .stMarkdown, label, .stAlert { direction: rtl; text-align: right; }
input, textarea { direction: rtl; text-align: right; }
[data-testid="stMetric"] { text-align: right; }
</style>
"""


def _call(payload: dict) -> dict:
    payload["token"] = st.secrets["script_token"]
    resp = requests.post(st.secrets["script_url"], json=payload, timeout=40)
    resp.raise_for_status()
    data = resp.json()
    if not data.get("ok"):
        raise RuntimeError(data.get("error", "unknown error"))
    return data


def add_request(row: list) -> None:
    _call({"action": "add", "row": [str(x) for x in row]})


def list_requests() -> list:
    return _call({"action": "list"})["rows"]


def update_request(req_id: str, status: str, appt: str, note: str) -> None:
    _call({"action": "update", "id": req_id, "status": status, "appt": appt, "note": note})
