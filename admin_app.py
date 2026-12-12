"""لوحة الإداري (تطبيق منفصل بكلمة مرور)."""
import hmac
from datetime import datetime, timedelta, timezone

import pandas as pd
import streamlit as st
from common import list_requests, update_request, get_image, delete_requests, HEADERS, STATUSES, RTL_CSS

st.set_page_config(page_title="لوحة طلبات التنظيف", page_icon="🛠️", layout="wide")
st.markdown(RTL_CSS, unsafe_allow_html=True)


def check_login() -> bool:
    if st.session_state.get("auth"):
        return True
    st.title("🔒 دخول الإداري")
    pw = st.text_input("كلمة المرور", type="password")
    if st.button("دخول"):
        if hmac.compare_digest(pw.encode(), st.secrets["admin_password"].encode()):
            st.session_state["auth"] = True
            st.rerun()
        else:
            st.error("كلمة المرور غير صحيحة")
    return False


if not check_login():
    st.stop()

if "flash" in st.session_state:
    st.success(st.session_state.pop("flash"))

st.title("🛠️ لوحة طلبات تنظيف الألواح")
if st.button("🔄 تحديث البيانات"):
    st.rerun()

df = pd.DataFrame(list_requests(), columns=HEADERS)
df = df.iloc[::-1].reset_index(drop=True)  # الأحدث أولاً

_today = datetime.now(timezone(timedelta(hours=3))).strftime("%Y-%m-%d")


def number_state(row) -> str:
    if not row["صالح حتى"]:
        return "—"
    if row["الحالة"] in ("ملغي", "تم التنفيذ"):
        return "مغلق"
    return "ساري" if row["صالح حتى"] >= _today else "منتهي"


df["حالة الرقم"] = [number_state(row) for _, row in df.iterrows()]   # يعمل أيضاً مع جدول فارغ


@st.cache_data(ttl=600)
def load_photo(req_id: str):
    return get_image(req_id)


def has_photo(x) -> bool:
    return len(str(x)) >= 20

# ---- مؤشرات ----
panels_total = pd.to_numeric(df["عدد الألواح"], errors="coerce").fillna(0).sum()
m1, m2, m3, m4, m5 = st.columns(5)
m1.metric("إجمالي الطلبات", len(df))
m2.metric("جديد", int((df["الحالة"] == "جديد").sum()))
m3.metric("تم تحديد الموعد", int((df["الحالة"] == "تم تحديد الموعد").sum()))
m4.metric("تم التنفيذ", int((df["الحالة"] == "تم التنفيذ").sum()))
m5.metric("مجموع الألواح", int(panels_total))

# ---- فلاتر ----
f1, f2 = st.columns([2, 1])
statuses = f1.multiselect("الحالة", STATUSES, default=STATUSES)
query = f2.text_input("بحث (اسم / هاتف / عنوان)")
view = df[df["الحالة"].isin(statuses)].copy()
view["صورة المنظومة"] = view["صورة المنظومة"].apply(lambda x: "📷" if has_photo(x) else "—")
if query:
    mask = view[["الاسم", "الهاتف", "العنوان"]].astype(str).apply(
        lambda col: col.str.contains(query, case=False, na=False)
    ).any(axis=1)
    view = view[mask]

st.dataframe(view, width="stretch", hide_index=True)
st.download_button(
    "⬇️ تنزيل الطلبات (CSV)",
    view.to_csv(index=False).encode("utf-8-sig"),
    "requests.csv",
    "text/csv",
)

# ---- معالجة طلب ----
st.divider()
st.subheader("معالجة طلب")
if df.empty:
    st.info("لا توجد طلبات بعد.")
    st.stop()

options = {f"{r['ID']} — {r['الاسم']}": r for _, r in df.iterrows()}
r = options[st.selectbox("اختر الطلب", list(options))]

d1, d2 = st.columns(2)
d1.write(f"**الهاتف:** {r['الهاتف']}")
d1.write(f"**العنوان:** {r['العنوان']}")
d1.write(f"**الموقع:** {r['رابط الموقع'] or '—'}")
d2.write(f"**المنظومة:** {r['نوع المنظومة']} — {r['عدد الألواح']} لوح")
d2.write(f"**رقم الطلب صالح حتى:** {r['صالح حتى'] or '—'} ({r['حالة الرقم']})")
d2.write(f"**الوقت المناسب للزبون:** {r['الوقت المناسب']}")
d2.write(f"**العرض:** {r['العرض']} | **آخر تنظيف:** {r['آخر تنظيف']}")
if r["ملاحظات الزبون"]:
    st.write(f"**ملاحظات الزبون:** {r['ملاحظات الزبون']}")

if has_photo(r["صورة المنظومة"]):
    try:
        photo_bytes = load_photo(str(r["ID"]))
        if photo_bytes:
            st.image(photo_bytes, caption="صورة المنظومة", width=420)
    except Exception:
        st.caption("تعذّر تحميل صورة المنظومة")

phone = str(r["الهاتف"])
if phone.startswith("0"):
    st.link_button("💬 مراسلة عبر واتساب", f"https://wa.me/964{phone[1:]}")

with st.form("update"):
    cur = r["الحالة"] if r["الحالة"] in STATUSES else STATUSES[0]
    status = st.selectbox("الحالة", STATUSES, index=STATUSES.index(cur))
    appt = st.text_input("الموعد المحدد (مثال: 2026-12-05 10:00)", value=r["الموعد المحدد"])
    note = st.text_area("ملاحظات الإداري", value=r["ملاحظات الإداري"])
    if st.form_submit_button("💾 حفظ"):
        update_request(str(r["ID"]), status, appt, note)
        st.session_state["flash"] = "تم حفظ التعديلات ✅"
        st.rerun()

# ---- حذف طلبات ----
st.divider()
with st.expander("🗑️ حذف طلبات نهائياً"):
    st.caption("يُحذف الصف من الجدول، وتُنقل صورة المنظومة إلى سلة Google Drive (تبقى قابلة للاسترجاع نحو 30 يوماً).")
    select_all = st.checkbox(f"تحديد كل الطلبات ({len(options)})")
    picked = st.multiselect("أو اختر طلبات محددة", list(options), disabled=select_all)
    chosen = list(options) if select_all else picked
    reset_counter = st.checkbox("إن أصبح الجدول فارغاً فأعد الترقيم من CL-0001")
    confirm_word = st.text_input('للتأكيد اكتب كلمة "حذف"')
    if st.button(f"حذف {len(chosen)} طلب نهائياً", disabled=not chosen):
        if confirm_word.strip() != "حذف":
            st.error('اكتب كلمة "حذف" بالضبط للتأكيد.')
        else:
            res = delete_requests([options[k]["ID"] for k in chosen], reset_counter)
            msg = f"تم حذف {res.get('deleted', 0)} طلب"
            if res.get("serial_reset"):
                msg += " وأُعيد الترقيم من CL-0001"
            st.session_state["flash"] = msg + " ✅"
            st.rerun()
