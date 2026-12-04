"""Farm Assistant UI: Persian / English, RTL-aware, light / dark. Talks to the FastAPI service only."""
import html
import os
from pathlib import Path

import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://localhost:5000/api/v1").rstrip("/")
SAMPLES_DIR = Path(os.getenv("SAMPLES_DIR", Path(__file__).resolve().parents[1] / "data" / "sample_images"))
MIME = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png"}
HEALTHY = "Tomato_healthy"
DEFAULT_LOCATION = {"fa": "ساری", "en": "Sari"}
MAX_SAMPLES = 12

# ============================================================== translations
EN_NAMES = {
    "Tomato_Bacterial_spot": "Bacterial spot",
    "Tomato_Early_blight": "Early blight",
    "Tomato_Late_blight": "Late blight",
    "Tomato_Leaf_Mold": "Leaf mold",
    "Tomato_Septoria_leaf_spot": "Septoria leaf spot",
    "Tomato_Spider_mites_Two_spotted_spider_mite": "Two-spotted spider mite",
    "Tomato__Target_Spot": "Target spot",
    "Tomato__Tomato_YellowLeaf__Curl_Virus": "Yellow leaf curl virus",
    "Tomato__Tomato_mosaic_virus": "Tomato mosaic virus",
    "Tomato_healthy": "Healthy",
}

T = {
    "fa": {
        "page_title": "دستیار هوشمند مزرعه",
        "title": "دستیار هوشمند مزرعه",
        "subtitle": "عکس برگ گوجه‌فرنگی را بدهید؛ بیماری، شرایط آب‌وهوا و برنامه‌ی درمان را دریافت کنید.",
        "how": [
            ("🧬", "تشخیص", "شبکه‌ی عصبی و پایگاه دانش"),
            ("🌤️", "آب‌وهوا", "پیش‌بینی ۷۲ ساعته"),
            ("💊", "نسخه", "سم، زمان و هزینه"),
            ("👨‍⚕️", "تأیید انسانی", "اگر مدل مطمئن نباشد"),
        ],
        "s1": "۱. تصویر برگ",
        "tab_samples": "نمونه‌ها",
        "tab_upload": "آپلود تصویر",
        "no_samples": "هنوز نمونه‌ای موجود نیست. با اجرای scripts/prepare_samples.py چند تصویر بسازید.",
        "upload": "تصویر JPEG یا PNG را اینجا رها کنید",
        "selected": "تصویر انتخاب‌شده",
        "blurry": "نمونه‌ی کم‌کیفیت",
        "s2": "۲. موقعیت مزرعه",
        "location": "نام شهر یا منطقه",
        "run": "تشخیص و صدور برنامه‌ی درمان",
        "running": "عامل‌ها در حال بررسی هستند...",
        "resuming": "ادامه‌ی جریان کار پس از تأیید پزشک...",
        "s3": "۳. نتیجه",
        "conf": "اطمینان مدل",
        "verified": "تأیید پزشک گیاه",
        "unverified": "تشخیص خودکار",
        "review_title": "نیاز به تأیید پزشک گیاه",
        "review_text": "اطمینان مدل کمتر از آستانه است. سامانه متوقف شد و تا تأیید شما برنامه‌ای صادر نمی‌کند.",
        "review_model": "تشخیص فعلی مدل",
        "review_pick": "نام دقیق بیماری را تأیید یا اصلاح کنید",
        "review_ok": "ثبت تأیید و ادامه",
        "spray_label": "توصیه‌ی سمپاشی",
        "spray": {
            "not_needed": ("🌱", "نیازی به سمپاشی نیست",
                           "گیاه سالم تشخیص داده شد؛ مراقبت‌های معمول کافی است."),
            "spray_ok": ("✅", "می‌توانید سمپاشی کنید",
                         "احتمال بارش در ۷۲ ساعت آینده پایین است و شرایط برای سمپاشی مناسب است."),
            "spray_caution": ("⚠️", "سمپاشی با احتیاط",
                              "احتمال بارش متوسط است. سمپاشی را در ساعت‌های بدون بارش انجام دهید و پیش‌بینی را دوباره بررسی کنید."),
            "spray_avoid": ("🚫", "فعلاً سمپاشی نکنید",
                            "احتمال بارش بالاست و باران سم را می‌شوید. حدود ۴۸ ساعت صبر کنید."),
            "unknown": ("❔", "وضعیت آب‌وهوا نامشخص است",
                        "پیش‌بینی دریافت نشد. پیش از سمپاشی پیش‌بینی هوا را دستی بررسی کنید."),
        },
        "weather": "آب‌وهوای ۷۲ ساعت آینده",
        "w_place": "موقعیت",
        "w_temp": "میانگین دما",
        "w_rain": "حداکثر احتمال بارش",
        "w_none": "اطلاعات آب‌وهوا در دسترس نیست.",
        "plan": "برنامه‌ی درمان",
        "plan_other_lang": "این برنامه به زبان دیگری تولید شده است. برای دریافت آن به زبان فعلی، دوباره تشخیص را اجرا کنید.",
        "knowledge": "اطلاعات بازیابی‌شده از پایگاه دانش (RAG)",
        "knowledge_note": "متن اصلی منبع (فارسی)",
        "log": "گزارش اجرای عامل‌ها",
        "pipeline": ["تشخیص", "تأیید پزشک", "آب‌وهوا", "برنامه‌ی درمان"],
        "disclaimer": "این خروجی صرفاً راهنما است؛ پیش از سمپاشی با کارشناس کشاورزی مشورت کنید.",
        "api_down": "سرور API در دسترس نیست یا کلید LLM تنظیم نشده است.",
        "conn_error": "اتصال به سرور برقرار نشد",
        "dark": "تاریک", "light": "روشن",
    },
    "en": {
        "page_title": "Smart Farm Assistant",
        "title": "Smart Farm Assistant",
        "subtitle": "Upload a tomato leaf photo and get the disease, the weather outlook and a treatment plan.",
        "how": [
            ("🧬", "Diagnosis", "CNN + knowledge base"),
            ("🌤️", "Weather", "72-hour forecast"),
            ("💊", "Prescription", "Pesticide, timing, cost"),
            ("👨‍⚕️", "Human check", "When the model is unsure"),
        ],
        "s1": "1. Leaf image",
        "tab_samples": "Samples",
        "tab_upload": "Upload",
        "no_samples": "No samples yet. Run scripts/prepare_samples.py to create some.",
        "upload": "Drop a JPEG or PNG image here",
        "selected": "Selected image",
        "blurry": "Low-quality sample",
        "s2": "2. Farm location",
        "location": "City or region",
        "run": "Diagnose and create a treatment plan",
        "running": "The agents are working...",
        "resuming": "Continuing after the plant doctor's confirmation...",
        "s3": "3. Result",
        "conf": "Model confidence",
        "verified": "Plant-doctor verified",
        "unverified": "Automatic diagnosis",
        "review_title": "Plant-doctor review needed",
        "review_text": "Model confidence is below the threshold. The workflow is paused and will not issue a plan until you confirm.",
        "review_model": "Current model diagnosis",
        "review_pick": "Confirm or correct the exact disease",
        "review_ok": "Confirm and continue",
        "spray_label": "Spraying advice",
        "spray": {
            "not_needed": ("🌱", "No spraying needed",
                           "The plant looks healthy; routine care is enough."),
            "spray_ok": ("✅", "Good time to spray",
                         "Rain probability over the next 72 hours is low, so conditions are suitable for spraying."),
            "spray_caution": ("⚠️", "Spray with caution",
                              "Rain probability is moderate. Spray during dry hours and re-check the forecast."),
            "spray_avoid": ("🚫", "Do not spray yet",
                            "Rain is likely and would wash the pesticide off. Wait about 48 hours."),
            "unknown": ("❔", "Weather unavailable",
                        "The forecast could not be loaded. Check the weather manually before spraying."),
        },
        "weather": "Next 72 hours",
        "w_place": "Location",
        "w_temp": "Average temperature",
        "w_rain": "Peak rain probability",
        "w_none": "Weather data is not available.",
        "plan": "Treatment plan",
        "plan_other_lang": "This plan was generated in another language. Run the diagnosis again to get it in the current language.",
        "knowledge": "Knowledge-base text retrieved (RAG)",
        "knowledge_note": "Original source text (Persian)",
        "log": "Agent execution log",
        "pipeline": ["Diagnosis", "Doctor review", "Weather", "Treatment plan"],
        "disclaimer": "This output is guidance only; consult an agronomist before spraying.",
        "api_down": "The API is unreachable, or the LLM key is not configured.",
        "conn_error": "Could not reach the server",
        "dark": "Dark", "light": "Light",
    },
}


# ============================================================== state
def _system_dark() -> bool:
    try:
        return st.context.theme.type == "dark"
    except Exception:
        return False


ss = st.session_state
ss.setdefault("lang", "fa")
ss.setdefault("dark", _system_dark())
ss.setdefault("image", None)     # dict(name, bytes, mime)
ss.setdefault("result", None)    # last API response
if "location" not in ss or ss.location in DEFAULT_LOCATION.values():
    ss.location = DEFAULT_LOCATION[ss.lang]   # follow the language until the user types their own

LANG = ss.lang
RTL = LANG == "fa"
TXT = T[LANG]

st.set_page_config(page_title=TXT["page_title"], page_icon="🍅", layout="centered",
                   initial_sidebar_state="collapsed")


def num(value) -> str:
    """Format a number; Persian digits and decimal mark in Persian mode."""
    text = f"{value:g}" if isinstance(value, float) else str(value)
    return text.translate(str.maketrans("0123456789.", "۰۱۲۳۴۵۶۷۸۹٫")) if RTL else text


def pct(value) -> str:
    return f"{num(value)}٪" if RTL else f"{value}%"


def esc(value) -> str:
    return html.escape(str(value))


# ============================================================== styling
PALETTE = {
    False: dict(bg="#f3f6f1", card="#ffffff", card2="#eef3eb", border="#dce5d8", text="#1b2a20",
                muted="#5e6e63", primary="#2f7d4f", on_primary="#ffffff", input="#ffffff",
                ok="#1d7a45", ok_bg="#e3f4e9", warn="#9a6412", warn_bg="#fcf1d9",
                bad="#b3392c", bad_bg="#fae5e1", neutral_bg="#e9eef0", shadow="0 1px 2px rgba(20,40,25,.06), 0 6px 18px rgba(20,40,25,.05)"),
    True: dict(bg="#0d1511", card="#151f19", card2="#1b2820", border="#27382d", text="#e6efe8",
               muted="#9bafa0", primary="#4cbf80", on_primary="#0b1a11", input="#0f1913",
               ok="#62d492", ok_bg="#14301f", warn="#f1bb54", warn_bg="#33270e",
               bad="#f38c80", bad_bg="#371a1b", neutral_bg="#1c262b", shadow="0 1px 2px rgba(0,0,0,.4), 0 8px 24px rgba(0,0,0,.25)"),
}

STATIC_CSS = """
@import url('https://fonts.googleapis.com/css2?family=Vazirmatn:wght@400;600;800&family=Inter:wght@400;600;800&display=swap');

/* --- page --- */
html, body, .stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] { background: var(--bg) !important; }
header[data-testid="stHeader"], #MainMenu, footer, [data-testid="stToolbar"], [data-testid="stDecoration"] { display: none !important; }
.stApp { direction: var(--dir); color: var(--text); }
.block-container { max-width: 860px !important; padding: 1.4rem 1rem 3rem !important; }

/* --- typography: fonts only on text elements, never on icon elements --- */
.stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp p, .stApp li, .stApp label, .stApp summary,
.stApp button, .stApp input, .stApp textarea, .stApp small, .stApp td, .stApp th,
.stApp [data-testid="stMarkdownContainer"], .stApp [data-baseweb="select"], .stApp [data-baseweb="tab"],
.stApp .fa-html, .stApp .fa-html * { font-family: var(--font) !important; }
.stApp h1, .stApp h2, .stApp h3, .stApp h4, .stApp p, .stApp li, .stApp label,
.stApp [data-testid="stMarkdownContainer"], .stApp [data-testid="stWidgetLabel"] * { color: var(--text); }
.stApp [data-testid="stMarkdownContainer"] * { text-align: start; }
/* Streamlit gives markdown a -1rem bottom margin that assumes a trailing <p>; our HTML blocks end in <div> */
.stApp [data-testid="stMarkdownContainer"] { margin-bottom: 0 !important; }
.stApp [data-testid="stMarkdownContainer"] p:last-child { margin-bottom: 0; }
.stApp ul, .stApp ol { padding-inline-start: 1.4rem; padding-inline-end: 0; }
.stApp [data-testid="stMarkdownContainer"] hr { border-color: var(--border); }
.stApp [data-testid="stIconMaterial"], .stApp .material-symbols-rounded { font-family: "Material Symbols Rounded" !important; }

/* --- cards (st.container(key="card_*")) --- */
[class*="st-key-card"] { background: var(--card); border: 1px solid var(--border); border-radius: 18px;
    padding: 1.1rem 1.2rem; box-shadow: var(--shadow); }
.card-title { font-weight: 800; font-size: 1.05rem; margin: 0 0 .7rem; color: var(--text); }

/* --- top bar --- */
.st-key-topbar [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; align-items: center; gap: .4rem; }
.st-key-topbar [data-testid="stColumn"] { min-width: 0 !important; }
.app-title { font-size: 1.7rem; font-weight: 800; line-height: 1.25; color: var(--text); }
.app-sub { color: var(--muted); font-size: .95rem; margin-top: .25rem; }


/* selected-image row stays side by side on phones */
.st-key-selected [data-testid="stHorizontalBlock"] { flex-wrap: nowrap !important; gap: .8rem; }
.st-key-selected [data-testid="stColumn"]:first-child { flex: 0 0 96px !important; min-width: 96px !important; width: 96px !important; }
.st-key-selected [data-testid="stColumn"]:last-child { flex: 1 1 0 !important; min-width: 0 !important; }

/* --- how-it-works tiles --- */
.steps { display: grid; grid-template-columns: repeat(4, 1fr); gap: .6rem; margin: .4rem 0 1rem; }
.step { background: var(--card); border: 1px solid var(--border); border-radius: 14px; padding: .7rem .6rem; text-align: center; }
.stApp [data-testid="stMarkdownContainer"] .step, .stApp [data-testid="stMarkdownContainer"] .step *,
.stApp [data-testid="stMarkdownContainer"] .footer { text-align: center; }
.step .ic { font-size: 1.4rem; line-height: 1.2; }
.step .nm { font-weight: 600; font-size: .9rem; margin-top: .15rem; color: var(--text); }
.step .ds { font-size: .75rem; color: var(--muted); margin-top: .1rem; }
@media (max-width: 640px) { .steps { grid-template-columns: repeat(2, 1fr); } }

/* --- buttons --- */
.stApp [data-testid="stBaseButton-primary"] { background: var(--primary) !important; color: var(--on_primary) !important;
    border: 0 !important; border-radius: 12px !important; font-weight: 600; min-height: 2.8rem; }
.stApp [data-testid="stBaseButton-primary"]:hover { filter: brightness(1.08); }
.stApp [data-testid="stBaseButton-primary"]:disabled { opacity: .4; }
.stApp [data-testid="stBaseButton-secondary"] { background: var(--card2) !important; color: var(--text) !important;
    border: 1px solid var(--border) !important; border-radius: 12px !important; }
.stApp [data-testid="stBaseButton-secondary"]:hover { border-color: var(--primary) !important; }
.stApp button [data-testid="stMarkdownContainer"], .stApp button [data-testid="stMarkdownContainer"] p,
.stApp button p, .stApp button span { color: inherit !important; }

/* --- inputs --- */
.stApp [data-testid="stTextInputRootElement"], .stApp [data-baseweb="input"], .stApp [data-baseweb="base-input"],
.stApp [data-testid="stSelectbox"] [data-baseweb="select"] > div, .stApp [data-baseweb="select"] > div {
    background: var(--input) !important; border-color: var(--border) !important; border-radius: 12px !important; }
.stApp input, .stApp textarea { color: var(--text) !important; -webkit-text-fill-color: var(--text) !important; background: transparent !important; }
.stApp [data-baseweb="select"] * { color: var(--text) !important; }
/* newer Streamlit: selectbox is a plain  div > input + button  (no data-baseweb attributes) */
.stApp [data-testid="stSelectbox"] div:has(> input) { background: var(--input) !important; border: 1px solid var(--border) !important;
    border-radius: 12px !important; }
.stApp [data-testid="stSelectbox"] input { color: var(--text) !important; -webkit-text-fill-color: var(--text) !important; }
.stApp [data-testid="stSelectbox"] button, .stApp [data-testid="stSelectbox"] svg { color: var(--muted) !important; fill: currentColor; }
[data-baseweb="popover"] > div, [data-baseweb="popover"] ul, [data-baseweb="menu"] { background: var(--card) !important; }
[data-baseweb="popover"] li, [data-baseweb="popover"] li * { color: var(--text) !important; font-family: var(--font) !important; }
[data-baseweb="popover"] li:hover, [data-baseweb="popover"] li[aria-selected="true"] { background: var(--card2) !important; }
.stApp [data-testid="stWidgetLabel"] p { color: var(--muted); font-size: .88rem; }

/* selectbox dropdown is rendered in a portal outside .stApp */
[data-testid="stSelectboxVirtualDropdown"] { background: var(--card) !important; border: 1px solid var(--border); border-radius: 12px; }
[data-testid="stSelectboxVirtualDropdown"], [data-testid="stSelectboxVirtualDropdown"] * { color: var(--text) !important; font-family: var(--font) !important; }
[data-testid="stSelectboxVirtualDropdown"] [role="option"]:hover, [data-testid="stSelectboxVirtualDropdown"] [role="option"][aria-selected="true"] { background: var(--card2) !important; }
[data-testid="stSelectboxVirtualDropdown"] [role="listbox"] { direction: var(--dir); }

/* --- file uploader --- */
.stApp [data-testid="stFileUploaderDropzone"] { background: var(--card2) !important; border: 1.5px dashed var(--border) !important; border-radius: 14px !important; }
.stApp [data-testid="stFileUploaderDropzone"] * { color: var(--muted) !important; }
.stApp [data-testid="stFileUploaderDropzone"] button { background: var(--card) !important; color: var(--text) !important; border: 1px solid var(--border) !important; }

/* --- tabs --- */
.stApp [data-baseweb="tab-list"] { gap: .3rem; border-bottom: 1px solid var(--border); }
.stApp button[data-baseweb="tab"] { background: transparent !important; }
.stApp button[data-baseweb="tab"] p { color: var(--muted) !important; font-weight: 600; }
.stApp button[data-baseweb="tab"][aria-selected="true"] p { color: var(--primary) !important; }
.stApp [data-baseweb="tab-highlight"] { background: var(--primary) !important; }
.stApp [data-baseweb="tab-border"] { background: transparent !important; }

/* --- expander --- */
.stApp [data-testid="stExpander"] details { background: var(--card); border: 1px solid var(--border) !important; border-radius: 14px; }
.stApp [data-testid="stExpander"] summary, .stApp [data-testid="stExpander"] summary * { color: var(--text) !important; }
.stApp [data-testid="stImage"] img { border-radius: 12px; }
.stApp [data-testid="stSpinner"] * { color: var(--muted) !important; }
.stApp [data-testid="stAlert"] { border-radius: 12px; }

/* --- result pieces --- */
.result-head { display: flex; flex-wrap: wrap; gap: 1rem; align-items: center; justify-content: space-between; }
.eyebrow { color: var(--muted); font-size: .8rem; letter-spacing: .02em; }
.disease { font-size: 1.6rem; font-weight: 800; color: var(--text); line-height: 1.3; }
.conf { min-width: 200px; flex: 1 1 200px; max-width: 320px; }
.conf .row { display: flex; justify-content: space-between; font-size: .85rem; color: var(--muted); margin-bottom: .3rem; }
.conf .row b { color: var(--text); font-size: 1.05rem; }
.bar { height: 10px; background: var(--card2); border-radius: 99px; overflow: hidden; border: 1px solid var(--border); }
.bar > div { height: 100%; background: var(--primary); border-radius: 99px; }
.pill { display: inline-block; padding: .15rem .7rem; border-radius: 99px; font-size: .78rem; font-weight: 600;
    background: var(--neutral_bg); color: var(--muted); margin-top: .5rem; }
.pill.ok { background: var(--ok_bg); color: var(--ok); }
.chips { display: flex; flex-wrap: wrap; gap: .35rem; margin-top: .9rem; }
.chip { padding: .15rem .65rem; border-radius: 99px; font-size: .78rem; background: var(--ok_bg); color: var(--ok); font-weight: 600; }
.chip.off { background: var(--neutral_bg); color: var(--muted); font-weight: 400; }

.decision { display: flex; gap: 1rem; align-items: center; border-radius: 16px; padding: 1.1rem 1.2rem; border: 1px solid transparent; }
.decision .big { font-size: 2.2rem; line-height: 1; }
.decision .hd { font-size: 1.25rem; font-weight: 800; }
.decision .tx { font-size: .92rem; margin-top: .2rem; opacity: .95; }
.decision .lb { font-size: .75rem; font-weight: 600; opacity: .8; margin-bottom: .1rem; }
.decision.not_needed, .decision.spray_ok { background: var(--ok_bg); color: var(--ok); border-color: var(--ok); }
.decision.spray_caution { background: var(--warn_bg); color: var(--warn); border-color: var(--warn); }
.decision.spray_avoid { background: var(--bad_bg); color: var(--bad); border-color: var(--bad); }
.decision.unknown { background: var(--neutral_bg); color: var(--muted); border-color: var(--border); }
.decision .hd, .decision .tx, .decision .lb { color: inherit; }

.tiles { display: grid; grid-template-columns: repeat(3, 1fr); gap: .6rem; }
.tile { background: var(--card2); border: 1px solid var(--border); border-radius: 14px; padding: .8rem .9rem; }
.tile .k { font-size: .78rem; color: var(--muted); }
.tile .v { font-size: 1.35rem; font-weight: 800; color: var(--text); margin-top: .15rem; }
.tile .bar { margin-top: .5rem; height: 6px; }
.num { direction: ltr; unicode-bidi: isolate; display: inline-block; }
@media (max-width: 640px) { .tiles { grid-template-columns: 1fr; } }

.callout { background: var(--warn_bg); border: 1px solid var(--warn); color: var(--warn); border-radius: 14px; padding: .9rem 1.1rem; margin-bottom: .8rem; }
.callout b { display: block; font-size: 1.05rem; margin-bottom: .15rem; color: inherit; }
.note { color: var(--muted); font-size: .82rem; margin-top: .5rem; }
.footer { color: var(--muted); font-size: .8rem; text-align: center; margin-top: 1.5rem; }
.sel { display: inline-block; margin-top: .5rem; padding: .15rem .7rem; border-radius: 99px; background: var(--ok_bg); color: var(--ok); font-size: .82rem; font-weight: 600; }
.st-key-gallery [data-testid="stHorizontalBlock"] { flex-wrap: wrap !important; gap: .6rem; }
.st-key-gallery [data-testid="stColumn"] { min-width: 105px !important; flex: 1 1 105px !important; }
@media (max-width: 640px) {
  .st-key-topbar [data-testid="stHorizontalBlock"] { flex-wrap: wrap !important; }
  .st-key-topbar [data-testid="stColumn"]:first-child { flex: 1 1 100% !important; min-width: 100% !important; }
  .st-key-topbar [data-testid="stColumn"]:not(:first-child) { flex: 1 1 0 !important; }
  .app-title { font-size: 1.35rem; }
  .st-key-gallery [data-testid="stColumn"] { width: calc(33.33% - .5rem) !important; min-width: calc(33.33% - .5rem) !important;
      flex: 0 0 calc(33.33% - .5rem) !important; }
  [class*="st-key-card"] { padding: .9rem .9rem; }
}
.st-key-gallery [data-testid="stBaseButton-secondary"] { padding: .3rem .35rem; min-height: 2.3rem; height: auto; }
.st-key-gallery [data-testid="stBaseButton-secondary"] *  { font-size: .78rem; line-height: 1.3; white-space: normal !important;
    overflow: visible !important; text-overflow: clip !important; }
"""


def inject_css() -> None:
    p = PALETTE[bool(ss.dark)]
    font = ("'Vazirmatn', 'Segoe UI', Tahoma, sans-serif" if RTL else
            "'Inter', 'Segoe UI', system-ui, 'Vazirmatn', sans-serif")
    variables = "".join(f"--{k}: {v};" for k, v in p.items())
    st.markdown(f"<style>:root{{{variables}--dir:{'rtl' if RTL else 'ltr'};--font:{font};}}\n{STATIC_CSS}</style>",
                unsafe_allow_html=True)


inject_css()


# ============================================================== API helpers
def api_error(resp_or_exc) -> str:
    if isinstance(resp_or_exc, Exception):
        return f"{TXT['conn_error']}: {resp_or_exc}"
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
    return sorted(p for p in SAMPLES_DIR.iterdir() if p.suffix.lower() in MIME)[:MAX_SAMPLES]


classes = fetch_classes()
FA_NAMES = {c["label"]: c["name_fa"] for c in classes}


def disease_name(label: str) -> str:
    if not label:
        return "—"
    return FA_NAMES.get(label, label) if RTL else EN_NAMES.get(label, label.replace("_", " "))


def sample_caption(path: Path) -> str:
    if path.stem == "blurry_demo":
        return TXT["blurry"]
    return disease_name(path.stem) if path.stem in EN_NAMES else path.stem.replace("_", " ")


# ============================================================== header
def set_lang(code: str) -> None:
    ss.lang = code


def toggle_dark() -> None:
    ss.dark = not ss.dark


with st.container(key="topbar"):
    c_title, c_fa, c_en, c_theme = st.columns([7, 1.5, 1.5, 1.2], vertical_alignment="center")
    with c_title:
        st.markdown(f'<div class="app-title">🍅 {esc(TXT["title"])}</div>'
                    f'<div class="app-sub">{esc(TXT["subtitle"])}</div>', unsafe_allow_html=True)
    c_fa.button("فارسی", key="b_fa", on_click=set_lang, args=("fa",), width="stretch",
                type="primary" if LANG == "fa" else "secondary")
    c_en.button("English", key="b_en", on_click=set_lang, args=("en",), width="stretch",
                type="primary" if LANG == "en" else "secondary")
    c_theme.button("☀️" if ss.dark else "🌙", key="b_theme", on_click=toggle_dark, width="stretch")

if not classes:
    st.error(TXT["api_down"])

how = "".join(f'<div class="step"><div class="ic">{ic}</div><div class="nm">{esc(nm)}</div>'
              f'<div class="ds">{esc(ds)}</div></div>' for ic, nm, ds in TXT["how"])
st.markdown(f'<div class="steps">{how}</div>', unsafe_allow_html=True)

# ============================================================== step 1: image
with st.container(key="card_image"):
    st.markdown(f'<div class="card-title">{esc(TXT["s1"])}</div>', unsafe_allow_html=True)
    tab_samples, tab_upload = st.tabs([TXT["tab_samples"], TXT["tab_upload"]])

    with tab_samples:
        samples = list_samples()
        if not samples:
            st.markdown(f'<div class="note">{esc(TXT["no_samples"])}</div>', unsafe_allow_html=True)
        else:
            with st.container(key="gallery"):
                cols = st.columns(6)
                for i, path in enumerate(samples):
                    with cols[i % 6]:
                        st.image(str(path), width="stretch")
                        if st.button(sample_caption(path), key=f"s{i}", width="stretch"):
                            ss.image = {"name": path.name, "bytes": path.read_bytes(),
                                        "mime": MIME[path.suffix.lower()]}
                            ss.result = None

    with tab_upload:
        up = st.file_uploader(TXT["upload"], type=["jpg", "jpeg", "png"], label_visibility="collapsed")
        if up is not None and (ss.image is None or ss.image["name"] != up.name):
            ss.image = {"name": up.name, "bytes": up.getvalue(),
                        "mime": MIME.get(Path(up.name).suffix.lower(), "image/jpeg")}
            ss.result = None

    img = ss.image
    if img:
        with st.container(key="selected"):
            left, right = st.columns([1, 3], vertical_alignment="center")
            left.image(img["bytes"], width="stretch")
            right.markdown(f'<div class="note">{esc(TXT["selected"])}</div>'
                           f'<span class="sel">✓ {esc(img["name"])}</span>', unsafe_allow_html=True)

# ============================================================== step 2: run
with st.container(key="card_run"):
    st.markdown(f'<div class="card-title">{esc(TXT["s2"])}</div>', unsafe_allow_html=True)
    location = st.text_input(TXT["location"], key="location")
    run = st.button(TXT["run"], type="primary", width="stretch", key="run",
                    disabled=ss.image is None or not location.strip())

if run:
    with st.spinner(TXT["running"]):
        data, err = call_api("POST", "/diagnosis/start",
                             files={"image": (ss.image["name"], ss.image["bytes"], ss.image["mime"])},
                             data={"location": location.strip(), "language": LANG})
    if err:
        st.error(err)
    else:
        ss.result = data


# ============================================================== results
def render_weather(res: dict) -> None:
    w = res.get("weather")
    st.markdown(f'<div class="card-title">🌤️ {esc(TXT["weather"])}</div>', unsafe_allow_html=True)
    if not w or w.get("advice") == "unavailable" or w.get("avg_temp_c") is None:
        st.markdown(f'<div class="note">{esc(TXT["w_none"])}</div>', unsafe_allow_html=True)
        return
    rain = int(w["max_precip_probability"])
    st.markdown(
        '<div class="tiles">'
        f'<div class="tile"><div class="k">{esc(TXT["w_place"])}</div><div class="v">{esc(w["location"])}</div></div>'
        f'<div class="tile"><div class="k">{esc(TXT["w_temp"])}</div>'
        f'<div class="v"><span class="num">{num(w["avg_temp_c"])}°C</span></div></div>'
        f'<div class="tile"><div class="k">{esc(TXT["w_rain"])}</div>'
        f'<div class="v"><span class="num">{pct(rain)}</span></div>'
        f'<div class="bar"><div style="width:{min(rain, 100)}%"></div></div></div>'
        '</div>', unsafe_allow_html=True)


def render_result(res: dict) -> None:
    st.markdown(f'<div class="card-title" style="margin-top:1.4rem">{esc(TXT["s3"])}</div>', unsafe_allow_html=True)
    conf = min(max(float(res["confidence_score"]), 0.0), 1.0)
    verified = res["human_verified"]
    status = res["status"]

    # --- diagnosis header
    with st.container(key="card_head"):
        chips = ""
        if status == "completed":
            names = TXT["pipeline"]
            chips = ('<div class="chips">'
                     f'<span class="chip">✓ {esc(names[0])}</span>'
                     f'<span class="chip{"" if verified else " off"}">{"✓" if verified else "–"} {esc(names[1])}</span>'
                     f'<span class="chip">✓ {esc(names[2])}</span>'
                     f'<span class="chip">✓ {esc(names[3])}</span></div>')
        st.markdown(
            '<div class="result-head"><div>'
            f'<div class="eyebrow">{esc(res["pest_identified"])}</div>'
            f'<div class="disease">{esc(disease_name(res["pest_identified"]))}</div>'
            f'<span class="pill{" ok" if verified else ""}">{esc(TXT["verified"] if verified else TXT["unverified"])}</span>'
            '</div><div class="conf">'
            f'<div class="row"><span>{esc(TXT["conf"])}</span><b><span class="num">{pct(round(conf * 100))}</span></b></div>'
            f'<div class="bar"><div style="width:{conf * 100:.0f}%"></div></div></div></div>{chips}',
            unsafe_allow_html=True)

    # --- paused: human-in-the-loop
    if status == "needs_review":
        review = res["review"]
        st.markdown(f'<div class="callout"><b>👨‍⚕️ {esc(TXT["review_title"])}</b>{esc(TXT["review_text"])}</div>',
                    unsafe_allow_html=True)
        with st.container(key="card_review"):
            st.markdown(f'<div class="note">{esc(TXT["review_model"])}: '
                        f'<b>{esc(disease_name(review["current_diagnosis"]))}</b></div>', unsafe_allow_html=True)
            labels = [c["label"] for c in classes] or [review["current_diagnosis"]]
            default = labels.index(review["current_diagnosis"]) if review["current_diagnosis"] in labels else 0
            chosen = st.selectbox(TXT["review_pick"], labels, index=default, format_func=disease_name)
            if st.button(TXT["review_ok"], type="primary", width="stretch", key="confirm"):
                with st.spinner(TXT["resuming"]):
                    data, err = call_api("POST", "/diagnosis/resume",
                                         json={"thread_id": res["thread_id"], "verified_disease": chosen})
                if err:
                    st.error(err)
                else:
                    ss.result = data
                    st.rerun()
        return

    # --- spray decision (the headline answer)
    icon, headline, detail = TXT["spray"].get(res["spray_recommendation"] or "unknown", TXT["spray"]["unknown"])
    state = res["spray_recommendation"] or "unknown"
    st.markdown(
        f'<div class="decision {esc(state)}" style="margin-top:.9rem"><div class="big">{icon}</div><div>'
        f'<div class="lb">{esc(TXT["spray_label"])}</div><div class="hd">{esc(headline)}</div>'
        f'<div class="tx">{esc(detail)}</div></div></div>', unsafe_allow_html=True)

    # --- weather
    with st.container(key="card_weather"):
        render_weather(res)

    # --- plan
    with st.container(key="card_plan"):
        st.markdown(f'<div class="card-title">💊 {esc(TXT["plan"])}</div>', unsafe_allow_html=True)
        st.markdown(res["treatment_plan"])
        if res.get("language") and res["language"] != LANG:
            st.markdown(f'<div class="note">{esc(TXT["plan_other_lang"])}</div>', unsafe_allow_html=True)

    with st.expander(f"📚 {TXT['knowledge']}"):
        st.caption(TXT["knowledge_note"])
        st.write(res["knowledge"])
    with st.expander(f"🧾 {TXT['log']}"):
        st.code("\n".join(res["messages"]), language=None)

    st.markdown(f'<div class="footer">{esc(TXT["disclaimer"])}</div>', unsafe_allow_html=True)


if ss.result:
    render_result(ss.result)
