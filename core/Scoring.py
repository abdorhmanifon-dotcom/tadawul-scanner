
import numpy as np


def score_event(df, e, tf_pts):
    i, kind = e["i"], e["kind"]

    bullish = ("صاعد" in kind) or kind.startswith("اختراق")

    pts = tf_pts.get(e["tf"], 1)

    pts += 1 if (
        df["_up"].values[i] if bullish else df["_dn"].values[i]
    ) else 0

    b = df["_body"].values[i]
    pts += 1 if (not np.isnan(b) and b >= 0.5) else 0

    vr = df["_vr"].values[i]
    if not np.isnan(vr):
        pts += 2 if vr >= 2.5 else 1 if vr >= 1.5 else 0

    if kind in ("اختراق قمة", "كسر قاع"):
        a = df["_atr"].values[i]
        if not np.isnan(a) and abs(
            df["close"].values[i] - e["level"]
        ) >= 0.25 * a:
            pts += 1

    if "مكتمل" in kind:
        pts += 1

    return pts
