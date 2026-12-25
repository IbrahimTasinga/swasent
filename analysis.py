"""Local analysis of SwaSent dataset exports (CSV with id, text, label, status, source_label). No network, no heavy libraries."""
import re
from collections import Counter
import pandas as pd

LABELS = ["positive", "negative", "neutral"]
# a short list of very common Swahili / English filler words so the "top words" view is useful
STOP = set("""na ya wa kwa ni la za katika kuwa hii hiyo huo hizo yake wake yao wao sana kama lakini pia au ili kwamba bado
sasa hapa pale huu hili haya ile yule mimi wewe yeye sisi nyinyi wao si hana ana nina una tuna mna wana hakuna kuna
the a an is are was to of and in it this that for on with i you we they be have has not no yes""".split())


def load(file):
    df = pd.read_csv(file, encoding="utf-8-sig")
    df.columns = [c.strip().lower() for c in df.columns]
    if "text" not in df.columns:
        raise ValueError("The file needs a 'text' column.")
    df["text"] = df["text"].astype(str)
    if "label" in df.columns:
        df["label"] = df["label"].fillna("").astype(str).str.strip().str.lower()
    return df


def label_counts(df, col="label"):
    c = df[col].replace("", pd.NA).dropna().value_counts()
    return c.reindex([l for l in LABELS if l in c.index] + [l for l in c.index if l not in LABELS])


def top_words(df, label, n=15):
    words = Counter()
    for t in df.loc[df["label"] == label, "text"]:
        for w in re.findall(r"[a-zA-Z']{3,}", t.lower()):
            if w not in STOP:
                words[w] += 1
    return pd.DataFrame(words.most_common(n), columns=["word", "count"])


def cohen_kappa(a, b):
    pairs = [(x, y) for x, y in zip(a, b) if x and y]
    n = len(pairs)
    if n == 0:
        return None, 0, None
    po = sum(1 for x, y in pairs if x == y) / n
    ca, cb = Counter(x for x, _ in pairs), Counter(y for _, y in pairs)
    pe = sum((ca[l] / n) * (cb[l] / n) for l in set(ca) | set(cb))
    kappa = 1.0 if pe == 1 else (po - pe) / (1 - pe)
    return kappa, n, po


def confusion(truth, pred):
    m = pd.crosstab(pd.Series(truth, name="label (you)"), pd.Series(pred, name="model"))
    return m.reindex(index=[l for l in LABELS if l in m.index], columns=[l for l in LABELS if l in m.columns], fill_value=0)


def macro_f1(truth, pred):
    f = []
    for l in LABELS:
        tp = sum(1 for t, p in zip(truth, pred) if t == l and p == l)
        fp = sum(1 for t, p in zip(truth, pred) if t != l and p == l)
        fn = sum(1 for t, p in zip(truth, pred) if t == l and p != l)
        if tp + fp + fn == 0:
            continue
        pr = tp / (tp + fp) if tp + fp else 0
        rc = tp / (tp + fn) if tp + fn else 0
        f.append(2 * pr * rc / (pr + rc) if pr + rc else 0)
    return sum(f) / len(f) if f else None
