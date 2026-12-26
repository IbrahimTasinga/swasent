import io
import pandas as pd
import streamlit as st
from swasent_client import SwaClient, SwaError, LABELS
import analysis as an
from care import TEXT as CARE_TEXT


SW = {
    "Connection": "Muunganisho", "Model service address (https://...)": "Anwani ya huduma ya model (https://...)", "API key": "API key",
    "Test connection": "Jaribu muunganisho", "Connected": "Imeunganishwa", "Not connected yet": "Bado haijaunganishwa",
    "Enter the address and key in the sidebar first.": "Weka anwani na key kwenye upande wa kushoto kwanza.",
    "Try a sentence": "Jaribu sentensi", "Batch": "Kundi", "Teach the model": "Fundisha model", "Model status": "Hali ya model", "Your data": "Data yako",
    "Write a sentence": "Andika sentensi", "Predict": "Tabiri", "Label": "Lebo", "Confidence": "Uhakika",
    "Upload a CSV with a text column": "Pakia CSV yenye safu ya text", "Text column": "Safu ya maandishi", "How many rows": "Idadi ya safu",
    "Each row uses one request from your plan limit.": "Kila safu inatumia ombi moja la kikomo cha mpango wako.",
    "Run predictions": "Endesha utabiri", "Download results": "Pakua matokeo", "Result": "Matokeo",
    "Only sentences the model is unsure about (below this confidence)": "Sentensi ambazo model haina uhakika nazo (chini ya uhakika huu)",
    "Send": "Tuma", "Send the ticked labels to the model": "Tuma lebo zilizotiki kwa model", "Retrain now": "Fundisha upya sasa",
    "Add one example": "Ongeza mfano mmoja", "Sent": "Imetumwa", "Nothing to send.": "Hakuna cha kutuma.", "Refresh": "Onyesha upya", "The model is not sure about this one (confidence below": "Model haina uhakika na sentensi hii (uhakika chini ya", "Check it by hand, or send it to the Review queue in the Teach tab.": "Ipitie mwenyewe, au itume kwenye foleni ya Review kupitia kichupo cha Teach.",
    "Upload a SwaSent dataset export (CSV)": "Pakia dataset ya SwaSent (CSV)", "Label balance": "Mgawanyo wa lebo", "Sentence length": "Urefu wa sentensi",
    "Most common words": "Maneno yanayojirudia zaidi", "Agreement with the source label": "Makubaliano na lebo ya chanzo",
    "Compare the model with your labels": "Linganisha model na lebo zako", "Sample size": "Ukubwa wa sampuli",
    "Compare": "Linganisha", "Accuracy on your sample": "Usahihi kwenye sampuli yako", "Macro-F1 on your sample": "Macro-F1 kwenye sampuli yako",
    "Tick, correct the label if needed, then send.": "Tiki, sahihisha lebo ikibidi, kisha tuma.",
    "No predictions yet. Run the Batch tab or try sentences first.": "Bado hakuna utabiri. Tumia Kundi au jaribu sentensi kwanza.",
    "Language": "Lugha",
}
lang = st.sidebar.radio("Language / Lugha", ["EN", "SW"], horizontal=True, key="lang")
def T(s): return SW.get(s, s) if lang == "SW" else s

def secret(name):
    try:
        return st.secrets.get(name, "")
    except Exception:
        return ""

import hmac, datetime, time
gate = secret("APP_PASSWORD")
if not gate:
    st.error("Admin is switched off: set APP_PASSWORD in the app secrets."); st.page_link("public.py", label="Back to the public page"); st.stop()

# Staff session: logs out by itself after a quiet period (default 15 minutes, change with ADMIN_IDLE_MINUTES in secrets)
try: IDLE = float(secret("ADMIN_IDLE_MINUTES") or 15) * 60
except ValueError: IDLE = 900.0
MAX_SESSION = 8 * 3600

def end_session(msg):
    st.session_state.clear(); st.session_state["logout_msg"] = msg; st.rerun()

_now = time.time()
if st.session_state.get("unlocked"):
    if _now - st.session_state.get("last", _now) > IDLE: end_session("You were logged out because of inactivity. / Umetolewa kwa sababu ya kutotumia app.")
    if _now - st.session_state.get("login_at", _now) > MAX_SESSION: end_session("Session ended after 8 hours. Please log in again. / Kikao kimeisha baada ya saa 8, ingia tena.")
    st.session_state["last"] = _now
if not st.session_state.get("unlocked"):
    st.title("SwaSent · Admin")
    if st.session_state.get("logout_msg"): st.info(st.session_state["logout_msg"])
    pw = st.text_input("Password / Nenosiri", type="password")
    if pw and hmac.compare_digest(pw, gate): st.session_state["unlocked"] = True; st.session_state["last"] = time.time(); st.session_state["login_at"] = time.time(); st.session_state.pop("logout_msg", None); st.rerun()
    elif pw: time.sleep(1.5); st.error("Wrong password / Nenosiri si sahihi")
    st.page_link("public.py", label="Back to the public page")
    st.stop()

@st.fragment(run_every=10)
def _watchdog():
    # runs by itself while the page sits open; it never counts as activity, so a forgotten tab gets logged out
    if time.time() - st.session_state.get("last", time.time()) > IDLE:
        end_session("You were logged out because of inactivity. / Umetolewa kwa sababu ya kutotumia app.")
_watchdog()
if st.sidebar.button("Log out / Toka", type="primary", width="stretch"):
    st.session_state.clear(); st.session_state["just_out"] = True; st.switch_page("public.py")
st.sidebar.caption(f"Auto log-out after {int(IDLE // 60) if IDLE >= 60 else int(IDLE)} {'min' if IDLE >= 60 else 'sec'} of no activity.")

st.sidebar.header(T("Connection"))
ep = st.sidebar.text_input(T("Model service address (https://...)"), value=st.session_state.get("ep", secret("SWASENT_ENDPOINT")), key="ep")
saved_key = secret("SWASENT_KEY")
key = st.sidebar.text_input(T("API key"), type="password", key="key", placeholder="(saved key in use)" if saved_key else "") or saved_key
client = SwaClient(ep, key) if ep else None
role = None
if client:
    sig = (ep, key)
    if st.session_state.get("sig") != sig or st.sidebar.button(T("Test connection")):
        try:
            client.health(); st.session_state["role"] = client.role(); st.session_state["mystatus"] = client.my_status; st.session_state["sig"] = sig; st.session_state["conn_err"] = ""
        except SwaError as e:
            st.session_state["role"] = None; st.session_state["sig"] = sig; st.session_state["conn_err"] = str(e)
    role = st.session_state.get("role")
    if role == "admin": st.sidebar.success(T("Connected") + " · admin")
    elif role == "client":
        st.sidebar.success(T("Connected") + " · predict only")
        ms = st.session_state.get("mystatus") or {}
        if ms: st.sidebar.caption(" · ".join(f"{k}: {v}" for k, v in ms.items() if k in ("plan", "state", "expires", "days_left", "used_today", "daily_limit")))
    elif st.session_state.get("conn_err"): st.sidebar.error(st.session_state["conn_err"])
st.sidebar.caption("The key stays in this browser session only.")
st.sidebar.page_link("public.py", label="Public page")
st.session_state.setdefault("results", pd.DataFrame(columns=["text", "label", "confidence"]))

def add_results(rows):
    cur = st.session_state["results"]
    st.session_state["results"] = pd.concat([cur, pd.DataFrame(rows)], ignore_index=True).drop_duplicates("text", keep="last")

st.title("SwaSent")
t1, t2, t3, t4, t5 = st.tabs([T("Try a sentence"), T("Batch"), T("Teach the model"), T("Model status"), T("Your data")])
need = lambda: (st.info(T("Enter the address and key in the sidebar first.")), st.stop()) if not client else None
def admin_only():
    if role != "admin":
        st.info("This part needs the main (admin) key. A client key can only predict."); st.stop()

with t5:
    up = st.file_uploader(T("Upload a SwaSent dataset export (CSV)"), type="csv", key="dscsv")
    if up:
        df = an.load(up)
        if "label" in df.columns and (df["label"] != "").any():
            lab = df[df["label"] != ""]
            a, b = st.columns(2)
            a.subheader(T("Label balance")); a.bar_chart(an.label_counts(lab))
            b.subheader(T("Sentence length")); b.bar_chart(lab["text"].str.split().str.len().clip(upper=60).value_counts().sort_index())
            st.subheader(T("Most common words")); cols = st.columns(3)
            for c, l in zip(cols, an.LABELS): c.markdown(f"**{l}**"); c.dataframe(an.top_words(lab, l), hide_index=True, width="stretch")
            if "source_label" in df.columns:
                k, n, po = an.cohen_kappa(df["label"], df["source_label"].fillna("").astype(str).str.lower())
                if k is not None:
                    st.subheader(T("Agreement with the source label")); c1, c2, c3 = st.columns(3); c1.metric("Rows", n); c2.metric("Agreement", f"{po:.0%}"); c3.metric("Cohen's kappa", f"{k:.2f}")
            if client:
                st.subheader(T("Compare the model with your labels"))
                m = st.slider(T("Sample size"), 10, min(300, len(lab)), min(50, len(lab))) if len(lab) > 10 else len(lab)
                if st.button(T("Compare")):
                    s = lab.sample(m, random_state=1); preds, bar, err = [], st.progress(0.0), None
                    for i, t in enumerate(s["text"]):
                        try: preds.append(client.predict(t)["label"])
                        except SwaError as e: err = str(e); break
                        bar.progress((i + 1) / m)
                    if err: st.error(err)
                    if preds:
                        truth = list(s["label"].head(len(preds)))
                        c1, c2 = st.columns(2); c1.metric(T("Accuracy on your sample"), f"{sum(x == y for x, y in zip(truth, preds)) / len(preds):.0%}")
                        mf = an.macro_f1(truth, preds); c2.metric(T("Macro-F1 on your sample"), "-" if mf is None else f"{mf:.2f}")
                        st.dataframe(an.confusion(truth, preds), width="stretch")
        else:
            st.warning("No labelled rows in this file.")

with t1:
    need()
    txt = st.text_area(T("Write a sentence"), "Huduma hii ni nzuri sana, asante!", height=100)
    if st.button(T("Predict"), type="primary") and txt.strip():
        try:
            r = client.predict(txt)
            add_results([{"text": txt.strip(), "label": r["label"], "confidence": r["confidence"]}])
            c1, c2, c3 = st.columns(3); c1.metric(T("Label"), r["label"]); c2.metric(T("Confidence"), "-" if r["confidence"] is None else f"{float(r['confidence']):.0%}")
            c3.metric("Source", "confirmed by an admin" if r.get("source") == "gold" else "model " + str(r.get("model") or ""))
            if r.get("care"): st.info(CARE_TEXT["EN"] + "\n\n" + CARE_TEXT["SW"])
            if r.get("uncertain"): st.warning(T("The model is not sure about this one (confidence below") + f" {float(r.get('threshold') or 0):.0%}). " + T("Check it by hand, or send it to the Review queue in the Teach tab."))
            if r.get("notice"): st.warning(r["notice"])
            if r["probs"]:
                st.bar_chart(pd.Series({k: float(v) for k, v in r["probs"].items()}))
        except SwaError as e:
            st.error(str(e))

with t2:
    need()
    up = st.file_uploader(T("Upload a CSV with a text column"), type="csv", key="batchcsv")
    if up:
        df = an.load(up)
        col = st.selectbox(T("Text column"), list(df.columns), index=list(df.columns).index("text"))
        n = st.slider(T("How many rows"), 1, min(500, len(df)), min(50, len(df)))
        st.caption(T("Each row uses one request from your plan limit."))
        if st.button(T("Run predictions"), type="primary"):
            rows, bar, err = [], st.progress(0.0), None
            for i, t in enumerate(df[col].astype(str).head(n)):
                try:
                    r = client.predict(t); rows.append({"text": t, "label": r["label"], "confidence": r["confidence"]})
                except SwaError as e:
                    err = str(e); break
                bar.progress((i + 1) / n)
            if rows: add_results(rows)
            if err: st.error(err + f"  ({len(rows)}/{n} done)")
    res = st.session_state["results"]
    if len(res):
        st.subheader(T("Result"))
        st.bar_chart(res["label"].value_counts())
        st.dataframe(res, width="stretch", hide_index=True)
        st.download_button(T("Download results"), res.to_csv(index=False).encode("utf-8-sig"), "swasent_predictions.csv", "text/csv")

with t3:
    need(); admin_only()
    res = st.session_state["results"]
    thr = st.slider(T("Only sentences the model is unsure about (below this confidence)"), 0.3, 0.95, 0.65, 0.01)
    unsure = res[pd.to_numeric(res["confidence"], errors="coerce").fillna(0) < thr].copy() if len(res) else res
    if not len(unsure):
        st.info(T("No predictions yet. Run the Batch tab or try sentences first."))
    else:
        st.caption(T("Tick, correct the label if needed, then send."))
        unsure.insert(0, "send", False); unsure = unsure.rename(columns={"label": "model"}); unsure["label"] = unsure["model"]
        ed = st.data_editor(unsure[["send", "text", "model", "confidence", "label"]], hide_index=True, width="stretch", key="teach_ed",
                            disabled=["text", "model", "confidence"], column_config={"label": st.column_config.SelectboxColumn(options=LABELS, required=True), "confidence": st.column_config.NumberColumn(format="%.2f")})
        if st.button("Send ticked sentences to SwaSent's Review queue (admin will decide)"):
            fl = [{"text": r.text, "label": r.model, "confidence": r.confidence} for r in ed.itertuples() if r.send]
            if not fl: st.warning(T("Nothing to send."))
            else:
                try: st.success(T("Sent") + ": " + str(client.flag(fl)) + "  - open SwaSent Studio > Review queue")
                except SwaError as e: st.error(str(e))
        if st.button(T("Send the ticked labels to the model"), type="primary"):
            ex = [{"text": r.text, "label": r.label, "source": "streamlit"} for r in ed.itertuples() if r.send]
            if not ex: st.warning(T("Nothing to send."))
            else:
                try: st.success(T("Sent") + ": " + str(client.learn(ex)))
                except SwaError as e: st.error(str(e))
    st.divider(); st.subheader(T("Add one example"))
    c1, c2 = st.columns([4, 1]); mt = c1.text_input("text", label_visibility="collapsed", key="mt"); ml = c2.selectbox("label", LABELS, label_visibility="collapsed")
    if st.button(T("Send")) and mt.strip():
        try: st.success(T("Sent") + ": " + str(client.learn([{"text": mt, "label": ml, "source": "streamlit"}])))
        except SwaError as e: st.error(str(e))
    if st.button(T("Retrain now")):
        try:
            r = client.retrain(); (st.success if r.get("status") == "accepted" else st.warning)(r.get("note") or str(r))
            with st.expander("Details"): st.json(r)
        except SwaError as e: st.error(str(e))

with t4:
    need(); admin_only()
    st.button(T("Refresh"))
    try:
        s_ = client.stats()
        c = st.columns(4); c[0].metric("Model", s_.get("model", "-")); c[1].metric("Confirmed labels", s_.get("gold_total", 0)); c[2].metric("Waiting to be learned", s_.get("pending", 0)); c[3].metric("Waiting in SwaSent queue", s_.get("inbox", 0))
        lt = s_.get("last_train"); st.caption("Last training: " + (datetime.datetime.fromtimestamp(lt).strftime("%Y-%m-%d %H:%M") if lt else "never") + " · base rows: " + str(s_.get("base_rows", "-")) + " · helper rows: " + str(s_.get("extra_rows", 0)) + " · uncertain below: " + (f"{float(s_['conf_min']):.0%}" if s_.get("conf_min") else "-"))
        gl = s_.get("gold_by_label") or {}
        if gl: st.bar_chart(pd.Series(gl))
        runs = s_.get("runs") or []
        if runs:
            rd = pd.DataFrame(runs); rd["ts"] = pd.to_datetime(rd["ts"], unit="s").dt.strftime("%Y-%m-%d %H:%M")
            st.subheader("Recent training runs"); st.dataframe(rd[[c for c in ["ts", "status", "version", "gold_rows", "val_n", "f1", "note"] if c in rd.columns]], hide_index=True, width="stretch")
    except SwaError as e: st.error(str(e))

