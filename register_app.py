"""تطبيق التسجيل العام (الرابط الذي تنشره الشركة للزبائن)."""
import base64
import html
import re
from datetime import datetime, timedelta, timezone
from io import BytesIO
from pathlib import Path
from urllib.parse import quote

import streamlit as st
from PIL import Image, ImageOps
from common import add_request, ApiError, RTL_CSS

# ================= إعدادات الشركة (عدّلها هنا) =================
COMPANY_NAME = "شركة ركن التعمير للطاقة الشمسية"
TAGLINE = "خدمة تنظيف الألواح الشمسية — خبرة منذ 2009"
NAVY = "#0D4F6B"
GOLD = "#F5C518"

# أرقام التواصل المعروضة للزبون (قسم الصيانة). غيّرها إن كان للتنظيف رقم خاص
CONTACT_PHONES = ["07754000083", "07700307115"]
# رقم واتساب الشركة بصيغة دولية بلا + ولا 00 (07754000083 ← 9647754000083)
WHATSAPP_NUMBER = "9647754000083"
BRANCHES = [
    "الموصل / حي الشفاء / تقاطع المستشفى / مجاور محطة تعبئة ابن الاثير",
    "الموصل / تقاطع الجسر الرابع / عمارة الياقوت والمرجان",
]
RESPONSE_TIME = "خلال فترة قصيرة"   # عدّله بما تستطيع الشركة الالتزام به

OFFERS = ["بدون عرض", "خصم التسجيل المبكر", "عرض التنظيف قبل الصيف"]  # عدّل العروض هنا
SYSTEM_TYPES = ["منزلية", "تجارية", "زراعية", "صناعية / مشروع"]
PERIODS = ["صباحاً", "ظهراً", "مساءً"]
IQ_TZ = timezone(timedelta(hours=3))

BASE = Path(__file__).parent

# صورة افتراضية (رسم توضيحي بألوان الشركة) تُستخدم حتى ترفع صورتك الحقيقية
FALLBACK_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 280"><defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#0D4F6B"/><stop offset="1" stop-color="#1B7DA3"/></linearGradient></defs><rect width="800" height="280" fill="url(#g)"/><circle cx="680" cy="70" r="38" fill="#F5C518"/><g stroke="#F5C518" stroke-width="6" stroke-linecap="round"><line x1="730" y1="70" x2="746" y2="70"/><line x1="715.4" y1="105.4" x2="726.7" y2="116.7"/><line x1="680" y1="120" x2="680" y2="136"/><line x1="644.6" y1="105.4" x2="633.3" y2="116.7"/><line x1="630" y1="70" x2="614" y2="70"/><line x1="644.6" y1="34.6" x2="633.3" y2="23.3"/><line x1="680" y1="20" x2="680" y2="4"/><line x1="715.4" y1="34.6" x2="726.7" y2="23.3"/></g><polygon points="150,240 650,240 590,110 210,110" fill="#0A2F45" stroke="#F5C518" stroke-width="4"/><g stroke="#6FB3CF" stroke-width="2" opacity="0.8"><line x1="190" y1="150" x2="610" y2="150"/><line x1="170" y1="190" x2="630" y2="190"/><line x1="305" y1="110" x2="275" y2="240"/><line x1="400" y1="110" x2="400" y2="240"/><line x1="495" y1="110" x2="525" y2="240"/></g><polygon points="230,240 290,240 350,110 300,110" fill="#fff" opacity="0.13"/><g fill="#fff" opacity="0.9"><path d="M120 60 q14 22 0 34 q-14 -12 0 -34z"/><path d="M90 120 q10 16 0 25 q-10 -9 0 -25z"/><path d="M160 150 q8 13 0 20 q-8 -7 0 -20z"/></g><g fill="#F5C518"><path d="M360 70 l6 16 16 6 -16 6 -6 16 -6 -16 -16 -6 16 -6z"/><path d="M520 85 l4 11 11 4 -11 4 -4 11 -4 -11 -11 -4 11 -4z"/></g></svg>"""

BRAND_CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@400;600;700&display=swap');
:root { --navy: %NAVY%; --gold: %GOLD%; }
.stApp p, .stApp label, .stApp h2, .stApp h3, .stApp input, .stApp textarea, .stApp button, .stApp li { font-family: 'Cairo', sans-serif; }
#MainMenu, footer { visibility: hidden; }
.block-container { max-width: 760px; padding-top: 1.2rem; }
.brand-header { display: flex; align-items: center; gap: 14px; background: var(--navy); color: #fff; padding: 14px 18px; border-radius: 16px; border-bottom: 5px solid var(--gold); }
.st-key-logo-box { display: flex; justify-content: center; margin-bottom: 0.5rem; }
.st-key-hero-box img { border-radius: 14px; max-height: 260px; object-fit: cover; }
.brand-header .sun { font-size: 40px; }
.brand-header .title { color: #fff; font-size: 1.2rem; font-weight: 700; line-height: 1.5; font-family: 'Cairo', sans-serif; }
.brand-header p { color: var(--gold); margin: 0; font-size: 0.9rem; }
.perks { display: flex; gap: 10px; flex-wrap: wrap; margin-bottom: 1rem; }
.perk { flex: 1 1 160px; background: #fff; border: 1px solid #dbe6ec; border-top: 4px solid var(--gold); border-radius: 12px; padding: 10px 12px; font-size: 0.88rem; color: #1A2B34; font-family: 'Cairo', sans-serif; }
.perk b { color: var(--navy); display: block; margin-bottom: 2px; }
.ok-card { background: #fff; border: 2px solid var(--navy); border-radius: 16px; padding: 20px; margin: 1rem 0; }
.ok-card h2 { color: var(--navy); margin-top: 0; }
.req-id { display: inline-block; background: var(--gold); color: var(--navy); font-weight: 700; font-size: 1.3rem; padding: 4px 16px; border-radius: 10px; letter-spacing: 2px; direction: ltr; }
.site-footer { margin-top: 2rem; padding: 14px 16px; background: var(--navy); color: #fff; border-radius: 14px; font-size: 0.85rem; line-height: 1.9; font-family: 'Cairo', sans-serif; }
.site-footer b { color: var(--gold); }
.site-footer a { color: #fff; }
</style>""".replace("%NAVY%", NAVY).replace("%GOLD%", GOLD)

MIME = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg",
        "webp": "image/webp", "svg": "image/svg+xml"}


def find_asset(stem: str):
    """يبحث في مجلد assets دون الاهتمام بحالة الأحرف (logo.PNG = logo.png)."""
    folder = BASE / "assets"
    if not folder.exists():
        return None
    for p in sorted(folder.iterdir()):
        name = p.name.lower()
        # يقبل logo.png و LOGO.PNG وكذلك الأسماء ذات الامتداد المكرر مثل logo.png.png
        if p.is_file() and name.startswith(stem + ".") and p.suffix.lower().lstrip(".") in MIME:
            return p
    return None


@st.cache_data
def load_image(path_str: str, max_w: int, as_png: bool):
    """يصغّر الصورة تلقائياً ويعيدها جاهزة للعرض عبر st.image."""
    p = Path(path_str)
    if p.suffix.lower() == ".svg":
        return p.read_text(encoding="utf-8")
    img = ImageOps.exif_transpose(Image.open(p))
    if img.width > max_w:
        img = img.resize((max_w, int(img.height * max_w / img.width)))
    buf = BytesIO()
    if as_png:
        img.convert("RGBA").save(buf, "PNG", optimize=True)
    else:
        img.convert("RGB").save(buf, "JPEG", quality=82, optimize=True)
    return buf.getvalue()


def normalize_phone(raw: str) -> str:
    table = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
    digits = re.sub(r"\D", "", raw.translate(table))
    if digits.startswith("964"):
        digits = "0" + digits[3:]
    return digits


def prepare_photo(file) -> str:
    """يصغّر صورة الزبون ويحوّلها إلى JPEG (نص base64) قبل إرسالها."""
    if file.size > 10 * 1024 * 1024:
        raise ValueError("too large")
    img = ImageOps.exif_transpose(Image.open(file))
    img.thumbnail((1000, 1000))
    buf = BytesIO()
    img.convert("RGB").save(buf, "JPEG", quality=75, optimize=True)
    return base64.b64encode(buf.getvalue()).decode()


def render_header():
    logo = find_asset("logo")
    hero = find_asset("cleaning")
    if logo:
        with st.container(key="logo-box"):
            st.image(load_image(str(logo), 400, True), width=130)
    icon = "" if logo else '<span class="sun">☀️</span>'
    st.markdown(
        '<div class="brand-header">' + icon +
        '<div><div class="title">' + COMPANY_NAME + '</div><p>' + TAGLINE + '</p></div></div>',
        unsafe_allow_html=True,
    )
    with st.container(key="hero-box"):
        st.image(load_image(str(hero), 1200, False) if hero else FALLBACK_SVG, width="stretch")


def render_footer():
    phones = " &nbsp;|&nbsp; ".join(f'<a href="tel:{p}">{p}</a>' for p in CONTACT_PHONES)
    branches = "<br>".join("📍 " + b for b in BRANCHES)
    st.markdown(
        '<div class="site-footer"><b>' + COMPANY_NAME + '</b><br>' + branches +
        '<br>📞 ' + phones + '</div>',
        unsafe_allow_html=True,
    )


def render_done(info: dict):
    name = html.escape(info["name"])
    offer_line = (f'<p>🎁 العرض المختار: <b>{html.escape(info["offer"])}</b></p>'
                  if info["offer"] != OFFERS[0] else "")
    st.markdown(
        '<div class="ok-card"><h2>✅ تم استلام طلبك بنجاح</h2>'
        f'<p>شكراً لك <b>{name}</b>، سجّلنا طلب تنظيف الألواح الشمسية الخاص بك.</p>'
        f'<p>رقم طلبك: <span class="req-id">{info["id"]}</span></p>'
        + (f'<p>🗓️ الرقم صالح حتى: <b>{html.escape(info["expires"])}</b>، وهو مرتبط باسمك ورقم هاتفك. '
           'لا يمكن تقديم طلب جديد بالرقم نفسه قبل انتهاء الصلاحية، وبعدها تستطيع التسجيل من جديد.</p>'
           if info.get("expires") else "") +
        f'<p>🕒 الوقت المفضّل: <b>{html.escape(info["when"])}</b></p>'
        + offer_line +
        f'<p>سيتواصل معك فريقنا <b>{RESPONSE_TIME}</b> لتأكيد الموعد النهائي، يرجى إبقاء هاتفك متاحاً.</p>'
        '<p>احتفظ برقم الطلب، أو التقط صورة لهذه الصفحة.</p></div>',
        unsafe_allow_html=True,
    )
    if info.get("photo_failed"):
        st.warning("تم حفظ طلبك، لكن تعذّر رفع الصورة. سيطلبها منك فريقنا عند التواصل.")
    msg = f"مرحباً، قدمت طلب تنظيف ألواح شمسية رقم {info['id']} باسم {info['name']}."
    st.link_button("💬 تواصل معنا عبر واتساب", f"https://wa.me/{WHATSAPP_NUMBER}?text={quote(msg)}")
    if st.button("➕ تقديم طلب جديد"):
        st.session_state.pop("done", None)
        st.rerun()


st.set_page_config(page_title=f"{COMPANY_NAME} | تنظيف الألواح الشمسية", page_icon="☀️")
st.markdown(RTL_CSS + BRAND_CSS, unsafe_allow_html=True)
render_header()

if st.query_params.get("debug") == "1":   # افتح الرابط مع ?debug=1 لتشخيص الصور
    _folder = BASE / "assets"
    st.caption("assets: " + (", ".join(f"{p.name} ({p.stat().st_size // 1024}KB)" for p in sorted(_folder.iterdir()))
                              if _folder.exists() else "المجلد assets غير موجود"))

if st.session_state.get("done"):
    render_done(st.session_state["done"])
    render_footer()
    st.stop()

st.markdown(
    '<div class="perks">'
    '<div class="perk"><b>⚡ إنتاج أعلى</b>الغبار يقلل كفاءة الألواح، والتنظيف الدوري يحافظ على أدائها</div>'
    '<div class="perk"><b>👷 فريق متخصص</b>كوادر مدرّبة وأدوات مناسبة لسلامة الألواح</div>'
    '<div class="perk"><b>🕒 موعد يناسبك</b>اختر الوقت المناسب وسنؤكده معك</div>'
    '</div>',
    unsafe_allow_html=True,
)
st.subheader("سجّل طلب التنظيف")

with st.form("register"):
    name = st.text_input("الاسم الكامل *")
    phone = st.text_input("رقم الهاتف (واتساب) *", placeholder="07xxxxxxxxx")
    address = st.text_input("العنوان (المحافظة / المنطقة / أقرب نقطة دالة) *")
    map_link = st.text_input("رابط الموقع على خرائط جوجل (اختياري)")
    system_type = st.selectbox("نوع المنظومة", SYSTEM_TYPES)
    panels = st.number_input("عدد الألواح *", min_value=0, step=1)
    photo = st.file_uploader("صورة المنظومة (اختياري)", type=["jpg", "jpeg", "png"],
                             help="التقط صورة للألواح ليقدّر فريقنا حالتها مسبقاً")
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
    photo_b64 = None
    if photo is not None:
        try:
            photo_b64 = prepare_photo(photo)
        except Exception:
            errors.append("تعذّر قراءة الصورة، تأكد أنها JPG أو PNG وبحجم أقل من 10 ميغابايت، أو أرسل الطلب بدونها.")

    if errors:
        for e in errors:
            st.error(e)
    else:
        when = f"{pref_date} - {pref_period}"
        row = [
            "", "",   # الرقم التسلسلي والتاريخ يحددهما النظام تلقائياً
            name.strip(), phone_n, address.strip(), map_link.strip(),
            system_type, "", int(panels), last_clean,
            when, offer, notes.strip(),
            "جديد", "", "",
        ]
        try:
            res = add_request(row, photo_b64)
            st.session_state["done"] = {
                "id": res["serial"], "expires": res.get("expires", ""),
                "name": name.strip(), "when": when, "offer": offer,
                "photo_failed": bool(photo_b64) and not res.get("image_ok", True),
            }
            st.rerun()
        except ApiError as e:
            if e.code == "duplicate":
                st.warning(
                    f"لديك طلب قائم برقم {e.data.get('serial')} صالح حتى {e.data.get('expires')}. "
                    "لا يمكن تقديم طلب جديد قبل انتهاء صلاحيته. للاستفسار أو الإلغاء تواصل معنا: "
                    + " / ".join(CONTACT_PHONES)
                )
            else:
                st.error("حدث خطأ أثناء الإرسال، يرجى المحاولة لاحقاً أو التواصل معنا هاتفياً.")
        except Exception:
            st.error("حدث خطأ أثناء الإرسال، يرجى المحاولة لاحقاً أو التواصل معنا هاتفياً.")

render_footer()
