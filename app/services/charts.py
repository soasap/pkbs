"""Tiny chart helpers that draw with plain SVG (no outside libraries, works offline and in every browser).

pie(parts)  -> the same parts with an SVG path "d" for each slice of a donut, plus its share in percent.
Each part is a dict with at least "n" (the count). Empty parts get no slice.
"""
import math

R_OUT, R_IN = 100, 58          # donut: outer and inner radius, centre at (0, 0)


def _pt(r, a):
    return r * math.sin(a), -r * math.cos(a)


def pie(parts: list) -> list:
    total = sum(p["n"] for p in parts) or 0
    start = 0.0
    out = []
    for p in parts:
        q = dict(p, pct=round(100 * p["n"] / total) if total else 0, d="")
        if total and p["n"]:
            sweep = 2 * math.pi * p["n"] / total
            if sweep >= 2 * math.pi - 1e-6:                # one part is everything: two half rings
                sweep = 2 * math.pi - 1e-4
            end = start + sweep
            big = 1 if sweep > math.pi else 0
            x1, y1 = _pt(R_OUT, start); x2, y2 = _pt(R_OUT, end)
            x3, y3 = _pt(R_IN, end); x4, y4 = _pt(R_IN, start)
            q["d"] = (f"M{x1:.2f},{y1:.2f} A{R_OUT},{R_OUT} 0 {big} 1 {x2:.2f},{y2:.2f} "
                      f"L{x3:.2f},{y3:.2f} A{R_IN},{R_IN} 0 {big} 0 {x4:.2f},{y4:.2f} Z")
            start = end
        out.append(q)
    return out
