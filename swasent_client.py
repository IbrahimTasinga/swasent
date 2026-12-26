"""Small client for the SwaSent model service (the same service the SwaSent Studio website talks to).

Endpoints used (taken from how the website calls them):
  POST /predict  {"text": ...}                      -> {"label", "confidence", "probs"}
  POST /learn    {"examples": [{"text","label","source"}]} -> {"added","changed","unchanged","rejected","pending"}
  POST /retrain  {"force": bool, "only_if_pending": int}
  GET  /stats
The API key goes in the X-API-Key header. Nothing here stores or prints the key.
"""
from care import care_check
import time
import requests

LABELS = ("positive", "negative", "neutral")


class SwaError(Exception):
    pass


class SwaClient:
    my_status = None

    def __init__(self, endpoint, key="", timeout=25):
        self.endpoint = (endpoint or "").strip().rstrip("/")
        self.key = (key or "").strip()
        self.timeout = timeout

    def _headers(self):
        h = {"Accept": "application/json", "Content-Type": "application/json"}
        if self.key:
            h["X-API-Key"] = self.key
        return h

    def _call(self, method, path, payload=None, timeout=None, retry=True):
        if not self.endpoint.startswith("https://") and not self.endpoint.startswith("http://127.0.0.1") and not self.endpoint.startswith("http://localhost"):
            raise SwaError("The endpoint must start with https://")
        url = self.endpoint + path
        for attempt in (1, 2):
            try:
                r = requests.request(method, url, json=payload, headers=self._headers(), timeout=timeout or self.timeout)
                break
            except requests.RequestException as e:
                if attempt == 2 or not retry:
                    raise SwaError("Cannot reach the model service (it may be waking up; try again in a minute): " + e.__class__.__name__)
                time.sleep(3)
        try:
            j = r.json()
        except ValueError:
            j = None
        if r.status_code == 409 and isinstance(j, dict):
            return j  # retrain: busy / too little data, the answer explains why
        if r.status_code >= 400:
            msg = ""
            if isinstance(j, dict):
                msg = " - ".join(str(x) for x in (j.get("message"), j.get("error"), j.get("note")) if x)
            if r.status_code == 401 and path in ("/learn", "/retrain", "/stats", "/flag"):
                raise SwaError("This action needs the main (admin) key, not a client key.")
            if r.status_code in (401, 403):
                raise SwaError("Key refused" + (": " + msg if msg else " (check the API key; it may be expired or paused)."))
            if r.status_code == 429:
                raise SwaError("Limit reached for this key" + (": " + msg if msg else " (daily or monthly plan limit)."))
            raise SwaError("Model service error %d%s" % (r.status_code, (": " + msg) if msg else ""))
        if not isinstance(j, dict):
            raise SwaError("The service answered with something unexpected (check the URL).")
        return j

    def predict(self, text):
        j = self._call("POST", "/predict", {"text": str(text)[:600]})
        lab = j.get("label")
        if lab not in LABELS:
            raise SwaError("Unexpected answer from the model.")
        thr = j.get("threshold") if j.get("threshold") is not None else 0.65
        unsure = j.get("uncertain")
        if unsure is None:  # older service without the field: decide here
            unsure = j.get("source") != "gold" and j.get("confidence") is not None and float(j["confidence"]) < thr
        return {"label": lab, "confidence": j.get("confidence"), "probs": j.get("probs") or {}, "source": j.get("source"), "model": j.get("model"), "notice": j.get("notice"), "uncertain": bool(unsure), "threshold": thr, "care": bool(j.get("care")) or care_check(text)}

    def learn(self, examples):
        tot = {"added": 0, "changed": 0, "unchanged": 0, "rejected": 0, "pending": 0}
        clean = [{"text": str(e["text"])[:600], "label": e["label"], "source": e.get("source", "streamlit")}
                 for e in examples if e.get("label") in LABELS and str(e.get("text", "")).strip()]
        for i in range(0, len(clean), 300):
            j = self._call("POST", "/learn", {"examples": clean[i:i + 300]}, timeout=40)
            for k in ("added", "changed", "unchanged", "rejected"):
                tot[k] += int(j.get(k) or 0)
            tot["pending"] = int(j.get("pending") or tot["pending"])
        return tot

    def retrain(self, force=False, only_if_pending=0):
        return self._call("POST", "/retrain", {"force": bool(force), "only_if_pending": int(only_if_pending)}, timeout=90, retry=False)

    def stats(self):
        return self._call("GET", "/stats", timeout=15)

    def health(self):
        return self._call("GET", "/health", timeout=15)

    def flag(self, items):
        """Hand sentences to SwaSent Studio's Review queue (it collects them from the service's inbox). Admin key only."""
        clean = [{"text": str(i["text"])[:600], "pred_label": i.get("label"), "confidence": i.get("confidence"), "source": "streamlit"}
                 for i in items if len(str(i.get("text", "")).strip()) >= 6]
        tot = {"added": 0, "skipped": 0}
        for i in range(0, len(clean), 200):
            j = self._call("POST", "/flag", {"items": clean[i:i + 200]})
            tot["added"] += int(j.get("added") or 0); tot["skipped"] += int(j.get("skipped") or 0)
        return tot

    def role(self):
        """'admin' if the key may use /stats, learn, retrain, flag; otherwise 'client' (predict only)."""
        try:
            self.stats(); return "admin"
        except SwaError as e:
            if "admin" not in str(e):
                raise
        self.my_status = self._call("GET", "/v1/status", timeout=15)  # does not use up a request; fails if the key is wrong
        return "client"
