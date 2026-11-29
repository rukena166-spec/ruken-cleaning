"""تطبيق التسجيل العام (الرابط الذي تنشره الشركة للزبائن)."""
import re
import uuid
from datetime import datetime, timedelta, timezone

import streamlit as st
from common import add_request, RTL_CSS

st.set_page_config(page_title="تسجيل خدمة تنظيف الألواح الشمسية", page_icon="☀️")
st.markdown(RTL_CSS, unsafe_allow_html=True)

# عدّل العروض هنا متى شئت
OFFERS = ["بدون عرض", "خصم التسجيل المبكر", "عرض التنظيف قبل الصيف"]
SYSTEM_TYPES = ["منزلية", "تجارية", "زراعية", "صناعية / مشروع"]
PERIODS = ["صباحاً", "ظهراً", "مساءً"]
IQ_TZ = timezone(timedelta(hours=3))


def normalize_phone(raw: str) -> str:
    table = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
    digits = re.sub(r"\D", "", raw.translate(table))
    if digits.startswith("964"):
        digits = "0" + digits[3:]
    return digits


st.title("☀️ تسجيل طلب تنظيف الألواح الشمسية")
st.caption("شركة ركن التعمير للطاقة الشمسية — سجّل بياناتك وسيتواصل معك فريقنا لتحديد الموعد.")

if st.session_state.get("done"):
    st.success(f"تم استلام طلبك بنجاح ✅ رقم طلبك: {st.session_state['done']}. سنتواصل معك قريباً.")
    st.stop()

with st.form("register"):
    name = st.text_input("الاسم الكامل *")
    phone = st.text_input("رقم الهاتف (واتساب) *", placeholder="07xxxxxxxxx")
    address = st.text_input("العنوان (المحافظة / المنطقة / أقرب نقطة دالة) *")
    map_link = st.text_input("رابط الموقع على خرائط جوجل (اختياري)")
    system_type = st.selectbox("نوع المنظومة", SYSTEM_TYPES)
    size_kw = st.number_input("حجم المنظومة (كيلوواط)", min_value=0.0, step=0.5)
    panels = st.number_input("عدد الألواح *", min_value=0, step=1)
    last_clean = st.selectbox(
        "متى كان آخر تنظيف؟", ["لم تُنظف سابقاً", "أقل من 3 أشهر", "3 - 6 أشهر", "أكثر من 6 أشهر"]
    )
    c1, c2 = st.columns(2)
    pref_date = c1.date_input("التاريخ المناسب", min_value=datetime.now(IQ_TZ).date())
    pref_period = c2.selectbox("الفترة المناسبة", PERIODS)
    offer = st.selectbox("العرض", OFFERS)
    notes = st.text_area("ملاحظات (اختياري)")
    agree = st.checkbox("أوافق على استخدام بياناتي لأغراض تنسيق الخدمة فقط")
    submitted = st.form_submit_button("إرسال الطلب")

if submitted:
    phone_n = normalize_phone(phone)
    errors = []
    if len(name.strip()) < 3:
        errors.append("يرجى كتابة الاسم الكامل.")
    if not re.fullmatch(r"07\d{9}", phone_n):
        errors.append("رقم الهاتف غير صحيح (مثال: 07701234567).")
    if len(address.strip()) < 5:
        errors.append("يرجى كتابة العنوان بوضوح.")
    if panels < 1:
        errors.append("يرجى إدخال عدد الألواح.")
    if not agree:
        errors.append("يرجى الموافقة على استخدام البيانات.")

    if errors:
        for e in errors:
            st.error(e)
    else:
        req_id = uuid.uuid4().hex[:8].upper()
        row = [
            req_id, datetime.now(IQ_TZ).strftime("%Y-%m-%d %H:%M"),
            name.strip(), phone_n, address.strip(), map_link.strip(),
            system_type, size_kw, int(panels), last_clean,
            f"{pref_date} - {pref_period}", offer, notes.strip(),
            "جديد", "", "",
        ]
        try:
            add_request(row)
            st.session_state["done"] = req_id
            st.rerun()
        except Exception:
            st.error("حدث خطأ أثناء الإرسال، يرجى المحاولة لاحقاً أو التواصل معنا هاتفياً.")
