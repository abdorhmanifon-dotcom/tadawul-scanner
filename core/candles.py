
import numpy as np


def marubozu_flags(o, h, l, c, maru_body=0.85):
    body = np.abs(c - o)
    rng = h - l

    upper = h - np.maximum(o, c)
    lower = np.minimum(o, c) - l

    base = (
        (body > rng * maru_body)
        & (upper < body * 0.2)
        & (lower < body * 0.2)
    )

    return base & (c > o), base & (c < o)
