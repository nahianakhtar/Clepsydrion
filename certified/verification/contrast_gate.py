"""Contrast gate for app.css: every text token on every surface it is drawn on must reach WCAG 2.2 >= 7:1
and APCA |Lc| >= 75 (APCA 0.0.98G-4g constants). Colours are parsed from the OKLCH custom properties.
Usage: python -B verification/contrast_gate.py app/app.css"""

from __future__ import annotations

import math
import re
import sys


def oklch_to_srgb(L: float, C: float, h: float) -> tuple[float, float, float]:
    a, b = C * math.cos(math.radians(h)), C * math.sin(math.radians(h))
    l_, m_, s_ = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3, (L - 0.1055613458 * a - 0.0638541728 * b) ** 3, \
        (L - 0.0894841775 * a - 1.2914855480 * b) ** 3
    lin = (4.0767416621 * l_ - 3.3077115913 * m_ + 0.2309699292 * s_, -1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_,
           -0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076147010 * s_)
    enc = lambda v: 12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055  # noqa: E731
    return tuple(round(255 * min(1.0, max(0.0, enc(v)))) / 255 for v in lin)  # type: ignore[return-value]


def wcag(fg: tuple[float, ...], bg: tuple[float, ...]) -> float:
    lum = lambda c: sum(k * (v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4) for k, v in zip((0.2126, 0.7152, 0.0722), c))  # noqa: E731
    a, b = sorted((lum(fg), lum(bg)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def apca(fg: tuple[float, ...], bg: tuple[float, ...]) -> float:
    y = lambda c: sum(k * v ** 2.4 for k, v in zip((0.2126729, 0.7151522, 0.0721750), c))  # noqa: E731
    clamp = lambda v: v if v > 0.022 else v + (0.022 - v) ** 1.414  # noqa: E731
    yt, yb = clamp(y(fg)), clamp(y(bg))
    if abs(yb - yt) < 0.0005:
        return 0.0
    if yb > yt:
        s = (yb ** 0.56 - yt ** 0.57) * 1.14
        return 0.0 if s < 0.1 else (s - 0.027) * 100
    s = (yb ** 0.65 - yt ** 0.62) * 1.14
    return 0.0 if s > -0.1 else (s + 0.027) * 100


def tokens(block: str) -> dict[str, tuple[float, float, float]]:
    out = {}
    for name, L, C, h in re.findall(r"--([a-z0-9-]+):\s*oklch\(([\d.]+) ([\d.]+) ([\d.]+)\)", block):
        out[name] = oklch_to_srgb(float(L), float(C), float(h))
    return out


def main(path: str) -> int:
    css = open(path).read()
    dark = tokens(css[css.index(":root {"): css.index("@media (prefers-color-scheme: light)")])
    light = {**dark, **tokens(css[css.index("@media (prefers-color-scheme: light)"): css.index("* { box-sizing")])}
    texts = ["text", "text-2", "accent-text", "gold-text"]
    surfaces = ["bg", "surface", "surface-2", "selected"]
    ok = True
    for scheme, t in (("dark", dark), ("light", light)):
        for fg in texts:
            for bg in surfaces:
                w, lc = wcag(t[fg], t[bg]), apca(t[fg], t[bg])
                good = w >= 7.0 and abs(lc) >= 75
                ok &= good
                print(f"{scheme:5} {fg:11} on {bg:9} WCAG {w:5.2f}  APCA {lc:6.1f}  {'pass' if good else 'FAIL'}")
        w = wcag(t["on-accent"], t["accent-fill"])
        print(f"{scheme:5} on-accent   on fill      WCAG {w:5.2f}  APCA {apca(t['on-accent'], t['accent-fill']):6.1f}  "
              f"{'pass' if w >= 7 and abs(apca(t['on-accent'], t['accent-fill'])) >= 75 else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1] if len(sys.argv) > 1 else "app/app.css"))
