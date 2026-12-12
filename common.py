import base64

import requests
import streamlit as st

HEADERS = [
    "ID", "التاريخ", "الاسم", "الهاتف", "العنوان", "رابط الموقع",
    "نوع المنظومة", "صورة المنظومة", "عدد الألواح", "آخر تنظيف",
    "الوقت المناسب", "العرض", "ملاحظات الزبون",
    "الحالة", "الموعد المحدد", "ملاحظات الإداري", "صالح حتى",
]
STATUSES = ["جديد", "تم التواصل", "تم تحديد الموعد", "تم التنفيذ", "ملغي"]

RTL_CSS = """
<style>
.stApp, .stMarkdown, label, .stAlert { direction: rtl; text-align: right; }
input, textarea { direction: rtl; text-align: right; }
[data-testid="stMetric"] { text-align: right; }
</style>
"""


class ApiError(RuntimeError):
    """خطأ قادم من Apps Script (مثل duplicate) مع البيانات المرفقة به."""

    def __init__(self, code: str, data: dict | None = None):
        super().__init__(code)
        self.code = code
        self.data = data or {}


def _call(payload: dict) -> dict:
    payload["token"] = st.secrets["script_token"]
    resp = requests.post(st.secrets["script_url"], json=payload, timeout=60)
    resp.raise_for_status()
    data = resp.json()
    if not data.get("ok"):
        raise ApiError(data.get("error", "unknown error"), data)
    return data


def add_request(row: list, image_b64: str | None = None) -> dict:
    payload = {"action": "add", "row": [str(x) for x in row]}
    if image_b64:
        payload["image"] = image_b64
    return _call(payload)


def list_requests() -> list:
    return _call({"action": "list"})["rows"]


def update_request(req_id: str, status: str, appt: str, note: str) -> None:
    _call({"action": "update", "id": req_id, "status": status, "appt": appt, "note": note})


def get_image(req_id: str):
    img = _call({"action": "image", "id": req_id}).get("image")
    return base64.b64decode(img) if img else None


def delete_requests(ids: list, reset_if_empty: bool = False) -> dict:
    return _call({"action": "delete", "ids": [str(i) for i in ids], "reset_if_empty": bool(reset_if_empty)})
