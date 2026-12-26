import time
import streamlit as st
from swasent_client import SwaClient, SwaError
from care import TEXT as CARE, care_check

SITE = "https://swasent.site.je"
TXT = {
    "EN": {"title": "Read the sentiment of any Swahili sentence", "sub": "Type a Swahili sentence and see how it feels.", "ph": "Example: Huduma ya mtandao imekuwa mbovu sana wiki hii",
           "go": "Analyse sentence", "ex": "Try an example", "site": "Open SwaSent Studio", "sitenote": "Explore Swahili sentiment datasets, give feedback and help improve the model.",
           "neg": "Negative", "neu": "Neutral", "pos": "Positive", "conf": "Confidence", "unsure": "The model is not sure about this one. Treat it as a rough guess.", "wait": "Too many tries from this browser. Please wait a few minutes.",
           "off": "The analysis service is not connected right now. Please try again later.", "empty": "Write a sentence first.",
           "priv": "Privacy: do not write names or phone numbers. Sentences typed here are not saved by this page. Predictions come from a statistical model and can be wrong.", "staff": "Staff"},
    "SW": {"title": "Soma hisia za sentensi yoyote ya Kiswahili", "sub": "Andika sentensi ya Kiswahili uone inahisi vipi.", "ph": "Mfano: Huduma ya mtandao imekuwa mbovu sana wiki hii",
           "go": "Changanua sentensi", "ex": "Jaribu mfano", "site": "Fungua SwaSent Studio", "sitenote": "Chunguza datasets za hisia za Kiswahili, toa maoni na usaidie kuboresha model.",
           "neg": "Hasi", "neu": "Wastani", "pos": "Chanya", "conf": "Uhakika", "unsure": "Model haina uhakika na sentensi hii. Chukulia kama makadirio tu.", "wait": "Majaribio mengi kutoka kivinjari hiki. Tafadhali subiri dakika chache.",
           "off": "Huduma ya uchambuzi haijaunganishwa sasa. Tafadhali jaribu tena baadaye.", "empty": "Andika sentensi kwanza.",
           "priv": "Faragha: usiandike majina wala namba za simu. Sentensi unazoandika hapa hazihifadhiwi na ukurasa huu. Utabiri unatoka kwenye model ya takwimu na unaweza kukosea.", "staff": "Wafanyakazi"},
}
EXAMPLES = ["Huduma ni nzuri sana, asante!", "Mtandao ni mbovu leo, nimechoka", "Nimepata laini mpya leo asubuhi", "Bei za vifurushi zimepanda tena, sijapenda"]

def secret(n):
    try: return st.secrets.get(n, "")
    except Exception: return ""

if st.session_state.pop("just_out", False): st.toast("You have logged out. / Umetoka.", icon="✅")
lang = st.radio("Language / Lugha", ["EN", "SW"], horizontal=True, key="plang", label_visibility="collapsed")
L = TXT[lang]
st.title(L["title"]); st.caption(L["sub"])

st.session_state.setdefault("ptext", "")
def use(e): st.session_state["ptext"] = e
text = st.text_area(" ", key="ptext", placeholder=L["ph"], max_chars=600, label_visibility="collapsed", height=110)
go = st.button(L["go"], type="primary", width="stretch")
st.caption(L["ex"])
cols = st.columns(2)
for i, e in enumerate(EXAMPLES): cols[i % 2].button(e, key=f"ex{i}", on_click=use, args=(e,), width="stretch")

if go:
    ep, key = secret("SWASENT_ENDPOINT"), secret("SWASENT_KEY")
    now = time.time(); hist = [t for t in st.session_state.get("hist", []) if now - t < 600]
    if not text.strip(): st.warning(L["empty"])
    elif not ep: st.info(L["off"])
    elif len(hist) >= 15: st.warning(L["wait"])
    else:
        if care_check(text):
            st.markdown("<div style='border:2px solid #c4283c;border-radius:14px;background:#fde9ec;color:#3a0d14;padding:14px 16px;margin:6px 0 14px'>"
                        "<div style='font-weight:700;font-size:1.05rem;color:#9c1428;margin-bottom:6px'>&#10084;&#65039; " + ("You are not alone" if lang == "EN" else "Hauko peke yako") + "</div>"
                        + CARE[lang] + "</div>", unsafe_allow_html=True)
        try:
            r = SwaClient(ep, key).predict(text); st.session_state["hist"] = hist + [now]
            name = {"positive": L["pos"], "negative": L["neg"], "neutral": L["neu"]}[r["label"]]
            (st.success if r["label"] == "positive" else st.error if r["label"] == "negative" else st.info)(f"**{name}**" + ("" if r["confidence"] is None else f"  ·  {L['conf']}: {float(r['confidence']):.0%}"))
            if r.get("uncertain"): st.warning(L["unsure"])
            for k, nm in (("positive", L["pos"]), ("neutral", L["neu"]), ("negative", L["neg"])):
                v = float((r["probs"] or {}).get(k, 0)); st.progress(min(1.0, v), text=f"{nm}  {v:.0%}")
        except SwaError:
            st.info(L["off"])

st.divider()
st.markdown(f"**{L['sitenote']}**")
st.link_button(L["site"] + "  →", SITE, type="primary", width="stretch")
st.caption(L["priv"])
st.page_link("admin.py", label=L["staff"])
