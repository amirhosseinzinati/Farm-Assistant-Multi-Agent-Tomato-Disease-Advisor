"""Persian Streamlit front-end for the Farm Assistant API (FastAPI)."""
import os
from pathlib import Path

import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://localhost:5000/api/v1").rstrip("/")
SAMPLES_DIR = Path(os.getenv("SAMPLES_DIR", Path(__file__).resolve().parents[1] / "data" / "sample_images"))
MIME = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png"}

st.set_page_config(page_title="دستیار هوشمند مزرعه", page_icon="🍅", layout="centered")

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Vazirmatn:wght@400;600;800&display=swap');
html, body, .stApp, [class*="st-"], button, input, textarea { font-family: 'Vazirmatn', sans-serif !important; }
.stApp, section.main, [data-testid="stSidebar"] { direction: rtl; }
[data-testid="stMarkdownContainer"], [data-testid="stMetric"], [data-testid="stAlert"],
.stTextInput label, .stSelectbox label, .stFileUploader label, [data-testid="stCaptionContainer"] {
    direction: rtl; text-align: right;
}
pre, code { direction: ltr; text-align: left; }
.agent-step { display:inline-block; padding:2px 10px; margin:2px; border-radius:12px;
    background:#e7f0e3; color:#2e5d32; font-size:0.85rem; }
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------- API helpers
def api_error(resp_or_exc) -> str:
    if isinstance(resp_or_exc, Exception):
        return f"اتصال به سرور برقرار نشد: {resp_or_exc}"
    try:
        return str(resp_or_exc.json().get("detail", resp_or_exc.text))
    except ValueError:
        return resp_or_exc.text


@st.cache_data(ttl=60, show_spinner=False)
def fetch_classes():
    try:
        r = requests.get(f"{API_URL}/diagnosis/classes", timeout=10)
        return r.json() if r.ok else []
    except requests.RequestException:
        return []


def call_api(method, path, **kwargs):
    """Returns (json, error_message)."""
    try:
        r = requests.request(method, f"{API_URL}{path}", timeout=180, **kwargs)
    except requests.RequestException as exc:
        return None, api_error(exc)
    return (r.json(), None) if r.ok else (None, api_error(r))


def list_samples():
    if not SAMPLES_DIR.exists():
        return []
    return sorted(p for p in SAMPLES_DIR.iterdir() if p.suffix.lower() in MIME)[:12]


# ---------------------------------------------------------------- state
st.session_state.setdefault("image", None)    # dict(name, bytes, mime)
st.session_state.setdefault("result", None)   # last API response

classes = fetch_classes()
fa_by_label = {c["label"]: c["name_fa"] for c in classes}

# ---------------------------------------------------------------- sidebar
with st.sidebar:
    st.header("درباره‌ی سامانه")
    st.markdown(
        "این سامانه مانند یک تیم مشاور کشاورزی کار می‌کند:\n\n"
        "- 🧬 **عامل تشخیص**: شبکه‌ی عصبی (CNN) و جست‌وجو در پایگاه دانش (RAG)\n"
        "- 🌤️ **عامل محیطی**: پیش‌بینی ۷۲ ساعته‌ی آب‌وهوا\n"
        "- 💊 **عامل نسخه‌نویس**: برنامه‌ی درمان و برآورد هزینه با LLM\n"
        "- 👨‍⚕️ **پزشک گیاه**: اگر اطمینان مدل کم باشد، تأیید انسانی لازم است"
    )
    st.caption(f"API: {API_URL}")
    if not classes:
        st.error("سرور API در دسترس نیست یا کلید LLM تنظیم نشده است.")

# ---------------------------------------------------------------- header
st.title("🍅 دستیار هوشمند مزرعه")
st.write("عکس برگ گوجه‌فرنگی را بدهید تا بیماری، شرایط آب‌وهوا و برنامه‌ی درمان را دریافت کنید.")

# ---------------------------------------------------------------- step 1: image
st.subheader("۱. تصویر برگ")
tab_samples, tab_upload = st.tabs(["نمونه‌ها", "آپلود تصویر"])

with tab_samples:
    samples = list_samples()
    if not samples:
        st.info("هنوز نمونه‌ای موجود نیست. با اجرای `scripts/prepare_samples.py` چند تصویر نمونه بسازید.")
    else:
        cols = st.columns(4)
        for i, path in enumerate(samples):
            with cols[i % 4]:
                st.image(str(path), width="stretch")
                caption = fa_by_label.get(path.stem, path.stem.replace("_", " "))
                if st.button(caption, key=f"s{i}", width="stretch"):
                    st.session_state.image = {"name": path.name, "bytes": path.read_bytes(),
                                              "mime": MIME[path.suffix.lower()]}
                    st.session_state.result = None

with tab_upload:
    up = st.file_uploader("تصویر JPEG یا PNG", type=["jpg", "jpeg", "png"])
    if up is not None:
        st.session_state.image = {"name": up.name, "bytes": up.getvalue(),
                                  "mime": MIME.get(Path(up.name).suffix.lower(), "image/jpeg")}

img = st.session_state.image
if img:
    st.success(f"تصویر انتخاب‌شده: {img['name']}")
    st.image(img["bytes"], width=240)

# ---------------------------------------------------------------- step 2: run
st.subheader("۲. موقعیت مزرعه")
location = st.text_input("نام شهر یا منطقه", value="ساری")

if st.button("🔍 تشخیص و صدور برنامه‌ی درمان", type="primary", disabled=img is None or not location.strip()):
    with st.spinner("عامل‌ها در حال بررسی هستند..."):
        data, err = call_api("POST", "/diagnosis/start",
                             files={"image": (img["name"], img["bytes"], img["mime"])},
                             data={"location": location.strip()})
    if err:
        st.error(err)
    else:
        st.session_state.result = data

# ---------------------------------------------------------------- results
res = st.session_state.result
if res:
    st.divider()
    st.subheader("۳. نتیجه")

    c1, c2, c3 = st.columns(3)
    c1.metric("بیماری", res["pest_name_fa"] or "—")
    c2.metric("اطمینان مدل", f"{res['confidence_score'] * 100:.0f}٪")
    c3.metric("تأیید پزشک گیاه", "بله" if res["human_verified"] else "خیر")
    st.progress(min(max(res["confidence_score"], 0.0), 1.0))

    if res["status"] == "needs_review":
        review = res["review"]
        st.warning(f"⚠️ {review['reason']}. سامانه متوقف شد و منتظر تأیید پزشک گیاه است.")
        st.caption(f"تشخیص فعلی مدل: {fa_by_label.get(review['current_diagnosis'], review['current_diagnosis'])}")
        labels = [c["label"] for c in classes] or [review["current_diagnosis"]]
        default = labels.index(review["current_diagnosis"]) if review["current_diagnosis"] in labels else 0
        chosen = st.selectbox("👨‍⚕️ نام دقیق بیماری را تأیید یا اصلاح کنید", labels, index=default,
                              format_func=lambda l: fa_by_label.get(l, l))
        if st.button("✅ ثبت تأیید و ادامه", type="primary"):
            with st.spinner("ادامه‌ی جریان کار پس از تأیید پزشک..."):
                data, err = call_api("POST", "/diagnosis/resume",
                                     json={"thread_id": res["thread_id"], "verified_disease": chosen})
            if err:
                st.error(err)
            else:
                st.session_state.result = data
                st.rerun()
    else:
        steps = "".join(f'<span class="agent-step">{m}</span>' for m in res["messages"])
        st.markdown(steps, unsafe_allow_html=True)
        with st.expander("💊 برنامه‌ی درمان", expanded=True):
            st.markdown(res["treatment_plan"])
        with st.expander("🌤️ وضعیت آب‌وهوا"):
            st.text(res["weather_data"])
        with st.expander("📚 اطلاعات بازیابی‌شده از پایگاه دانش (RAG)"):
            st.write(res["knowledge"])
        st.caption("این خروجی صرفاً راهنما است؛ پیش از سمپاشی با کارشناس کشاورزی مشورت کنید.")
