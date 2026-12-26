"""Care check: plain word rules (not the model). A sentiment model cannot tell that a person is in danger.
Kept in sync with CARE_RX in swa_core.py on the model service; used here as a fallback when the service is older."""
import re
CARE_RX = re.compile(r"(kujiua|najiua|nijiue|nitajiua|kujitoa uhai|kujidhuru|nataka (kufa|nife)|natamani (kufa|nife)|sitaki (tena )?kuishi|nimechoka kuishi|"
                     r"(bora|afadhali) nife|sioni sababu ya (kuendelea )?kuishi|sitaki kuamka|maisha hayana maana|nisiwepo kabisa|"
                     r"want to die|kill myself|end my life|suicid)", re.I)
TEXT = {
    "EN": "If this is about you: you are not alone, and what you feel matters. Please talk to someone you trust today, or go to the nearest clinic or hospital. "
          "If you are in danger right now, ask someone near you to stay with you and get help immediately.",
    "SW": "Kama sentensi hii inakuhusu: hauko peke yako, na unachohisi ni cha muhimu. Tafadhali ongea leo na mtu unayemwamini, au nenda kituo cha afya au hospitali iliyo karibu nawe. "
          "Ukiwa hatarini sasa hivi, mwombe mtu aliye karibu abaki nawe na tafuta msaada haraka.",
}

def care_check(text):
    return bool(CARE_RX.search(re.sub(r"\s+", " ", str(text).lower())))
