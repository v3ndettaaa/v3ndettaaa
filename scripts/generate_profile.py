#!/usr/bin/env python3
"""Generate clean dark/light Vendetta SVG assets & auto-sync README.md."""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import re
import urllib.error
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "v3ndettaaa")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
README = ROOT / "README.md"

EXCLUDED_FROM_LIST = {USERNAME.lower(), f"{USERNAME.lower()}.github.io"}
PINNED_FLAGSHIP = "veditor"

SANS_STACK = "-apple-system, BlinkMacSystemFont, 'Segoe UI', 'Helvetica Neue', Arial, sans-serif"
MONO_STACK = "ui-monospace, 'SF Mono', 'JetBrains Mono', Menlo, Consolas, monospace"

THEMES = {
    "dark": {
        "bg": "#000000",
        "surface": "#060609",
        "border": "#1A1A22",
        "inner_border": "#16161D",
        "divider": "#15151C",
        "row_divider": "#121218",
        "accent": "#E11D48",
        "accent_soft": "#FB7185",
        "text": "#FAFAFA",
        "text_sub": "#D4D4D8",
        "muted": "#A1A1AA",
        "dim": "#71717A",
        "faint": "#52525B",
        "deep": "#3F3F46",
        "dot": "#FFFFFF",
        "dot_op": "0.075",
        "trace_rail": "#1E1E24",
        "ring_outer": "#27272A",
        "ring_inner": "#3F3F46",
        "bar_bg": "#16161D",
        "lang_palette": ["#E11D48", "#F4F4F5", "#A1A1AA", "#71717A", "#52525B", "#3F3F46"],
        "lang_colors": {
            "TypeScript": "#E11D48",
            "Python": "#F4F4F5",
            "JavaScript": "#A1A1AA",
            "Kotlin": "#71717A",
        },
        "ring_c0": "#71717A",
        "ring_c1": "#A1A1AA",
        "ring_c2": "#D4D4D8",
        "vignette": True,
        "glow": True,
        "aura_mid": "#9F1239",
        "aura_op0": "0.46",
        "aura_op1": "0.18",
        "v_aura_mid": "#881337",
        "v_aura_op0": "0.26",
        "v_aura_op1": "0.08",
        "sheen_op": "0.15",
        "scan_op": "0.09",
        "shadow_color": "#000000",
        "shadow_op": "0.92",
        "ember_sec": "#FFFFFF",
        "ember_sec_op": "0.7",
        "porcelain_1": "#F2F0EC",
        "porcelain_2": "#D4CFC7",
        "porcelain_3": "#A6A097",
        "rim_shadow_op": "0.34",
        "mask_outline": "#E11D48",
        "mask_outline_w": "1.1",
        "mask_outline_op": "0.35",
    },
    "light": {
        "bg": "#FAFAFA",
        "surface": "#FFFFFF",
        "border": "#E4E4E7",
        "inner_border": "#E4E4E7",
        "divider": "#E4E4E7",
        "row_divider": "#EFEFF2",
        "accent": "#BE123C",
        "accent_soft": "#E11D48",
        "text": "#09090B",
        "text_sub": "#18181B",
        "muted": "#52525B",
        "dim": "#71717A",
        "faint": "#71717A",
        "deep": "#D4D4D8",
        "dot": "#09090B",
        "dot_op": "0.08",
        "trace_rail": "#E4E4E7",
        "ring_outer": "#D4D4D8",
        "ring_inner": "#A1A1AA",
        "bar_bg": "#E4E4E7",
        "lang_palette": ["#BE123C", "#18181B", "#52525B", "#71717A", "#A1A1AA", "#D4D4D8"],
        "lang_colors": {
            "TypeScript": "#BE123C",
            "Python": "#18181B",
            "JavaScript": "#52525B",
            "Kotlin": "#71717A",
        },
        "ring_c0": "#71717A",
        "ring_c1": "#52525B",
        "ring_c2": "#27272A",
        "vignette": False,
        "glow": False,
        "aura_mid": "#FDA4AF",
        "aura_op0": "0.22",
        "aura_op1": "0.14",
        "v_aura_mid": "#FDA4AF",
        "v_aura_op0": "0.14",
        "v_aura_op1": "0.08",
        "sheen_op": "0.09",
        "scan_op": "0.07",
        "shadow_color": "#09090B",
        "shadow_op": "0.18",
        "ember_sec": "#18181B",
        "ember_sec_op": "0.45",
        "porcelain_1": "#F6F4F0",
        "porcelain_2": "#DDD8D0",
        "porcelain_3": "#C4BEB4",
        "rim_shadow_op": "0.22",
        "mask_outline": "#18181B",
        "mask_outline_w": "1.4",
        "mask_outline_op": "0.7",
    },
}


def gh_get(path: str) -> dict | list:
    url = f"https://api.github.com{path}"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "v3ndettaaa-profile-generator",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode("utf-8"))


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def fmt_month_year(iso_str: str | None) -> str:
    if not iso_str:
        return "—"
    try:
        parsed = dt.datetime.fromisoformat(iso_str.replace("Z", "+00:00"))
        return parsed.strftime("%b %Y")
    except ValueError:
        return iso_str[:10]


def trim_one_line(text: str | None, max_len: int = 58) -> str:
    clean = " ".join((text or "").split())
    if not clean:
        return "—"
    if len(clean) <= max_len:
        return clean
    return clean[: max_len - 1].rstrip(" .,;:-") + "…"


def render_hero(theme_name: str, stats: dict) -> str:
    t = THEMES[theme_name]
    stars = stats["total_stars"]
    repos = stats["public_repos"]

    vignette_def = (
        """    <radialGradient id="vignette" cx="50%" cy="50%" r="58%">
      <stop offset="0%" stop-color="#000000" stop-opacity="0" />
      <stop offset="100%" stop-color="#000000" stop-opacity="0.82" />
    </radialGradient>"""
        if t["vignette"]
        else ""
    )
    vignette_rect = '<rect x="0" y="0" width="900" height="300" fill="url(#vignette)" />' if t["vignette"] else ""
    glow_def = (
        """    <filter id="softGlow" x="-50%" y="-50%" width="200%" height="200%">
      <feGaussianBlur stdDeviation="2.2" result="blur" />
      <feMerge>
        <feMergeNode in="blur" />
        <feMergeNode in="SourceGraphic" />
      </feMerge>
    </filter>"""
        if t["glow"]
        else ""
    )
    trace_filter = ' filter="url(#softGlow)"' if t["glow"] else ""
    extra_shadow = (
        '<feDropShadow dx="0" dy="0" stdDeviation="6" flood-color="#E11D48" flood-opacity="0.20" />'
        if t["glow"]
        else ""
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="900" height="300" viewBox="0 0 900 300" fill="none">
  <defs>
    <clipPath id="cardClip">
      <rect x="0.5" y="0.5" width="899" height="299" rx="16" />
    </clipPath>
    <clipPath id="maskClip">
      <path d="M 0,-100 C 28,-100 52,-95 62,-82 C 70,-68 71,-42 74,-12 C 76,14 68,42 54,67 C 39,90 18,104 0,105 C -18,104 -39,90 -54,67 C -68,42 -76,14 -74,-12 C -71,-42 -70,-68 -62,-82 C -52,-95 -28,-100 0,-100 Z" />
    </clipPath>
    <pattern id="dotGrid" width="24" height="24" patternUnits="userSpaceOnUse">
      <circle cx="12" cy="12" r="0.9" fill="{t['dot']}" fill-opacity="{t['dot_op']}" />
    </pattern>
{vignette_def}
    <radialGradient id="crimsonAura" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#E11D48" stop-opacity="{t['aura_op0']}" />
      <stop offset="45%" stop-color="{t['aura_mid']}" stop-opacity="{t['aura_op1']}" />
      <stop offset="100%" stop-color="{t['bg']}" stop-opacity="0" />
    </radialGradient>
    <linearGradient id="scanGrad" x1="0" y1="0" x2="0" y2="1">
      <stop offset="0%" stop-color="{t['accent']}" stop-opacity="0" />
      <stop offset="50%" stop-color="{t['accent']}" stop-opacity="{t['scan_op']}" />
      <stop offset="100%" stop-color="{t['accent']}" stop-opacity="0" />
    </linearGradient>
    <radialGradient id="porcelainBase" cx="50%" cy="32%" r="68%">
      <stop offset="0%" stop-color="#FFFFFF" />
      <stop offset="56%" stop-color="{t['porcelain_1']}" />
      <stop offset="86%" stop-color="{t['porcelain_2']}" />
      <stop offset="100%" stop-color="{t['porcelain_3']}" />
    </radialGradient>
    <radialGradient id="maskRimShadow" cx="50%" cy="46%" r="55%">
      <stop offset="68%" stop-color="#000000" stop-opacity="0" />
      <stop offset="100%" stop-color="#000000" stop-opacity="{t['rim_shadow_op']}" />
    </radialGradient>
    <radialGradient id="cheekGloss" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="0.78" />
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0" />
    </radialGradient>
    <filter id="maskShadow" x="-25%" y="-25%" width="150%" height="150%">
      <feDropShadow dx="0" dy="9" stdDeviation="14" flood-color="{t['shadow_color']}" flood-opacity="{t['shadow_op']}" />
      {extra_shadow}
    </filter>
{glow_def}
  </defs>

  <style><![CDATA[
    .sans {{ font-family: {SANS_STACK}; }}
    .aura {{ transform-box: fill-box; transform-origin: center; animation: auraPulse 6s ease-in-out infinite; }}
    .ring-cw {{ transform-box: fill-box; transform-origin: center; animation: spinCW 44s linear infinite; }}
    .ring-ccw {{ transform-box: fill-box; transform-origin: center; animation: spinCCW 26s linear infinite; }}
    .ripple-1 {{ transform-box: fill-box; transform-origin: center; animation: rippleOut 5.5s ease-out infinite; }}
    .ripple-2 {{ transform-box: fill-box; transform-origin: center; animation: rippleOut 5.5s ease-out 2.75s infinite; }}
    .trace-a {{ stroke-dasharray: 42 360; animation: flowA 4.6s linear infinite; }}
    .trace-b {{ stroke-dasharray: 28 360; animation: flowB 6.2s linear infinite; }}
    .trace-c {{ stroke-dasharray: 34 360; animation: flowA 5.4s linear 1.8s infinite; }}
    .scan-beam {{ animation: scanMove 7.5s ease-in-out infinite; }}
    .ember {{ animation: riseEmber 6s ease-in-out infinite; }}
    .e2 {{ animation-duration: 7.4s; animation-delay: 1.1s; }}
    .e3 {{ animation-duration: 5.2s; animation-delay: 2.3s; }}
    .e4 {{ animation-duration: 6.8s; animation-delay: 0.6s; }}
    .e5 {{ animation-duration: 8.1s; animation-delay: 3.0s; }}
    .e6 {{ animation-duration: 5.9s; animation-delay: 1.7s; }}
    .e7 {{ animation-duration: 7.0s; animation-delay: 3.8s; }}
    .e8 {{ animation-duration: 6.3s; animation-delay: 2.6s; }}
    .mask-float {{ animation: floatMask 6s ease-in-out infinite; }}
    @keyframes auraPulse {{ 0%, 100% {{ transform: scale(0.92); opacity: 0.72; }} 50% {{ transform: scale(1.10); opacity: 1; }} }}
    @keyframes spinCW {{ from {{ transform: rotate(0deg); }} to {{ transform: rotate(360deg); }} }}
    @keyframes spinCCW {{ from {{ transform: rotate(360deg); }} to {{ transform: rotate(0deg); }} }}
    @keyframes rippleOut {{ 0% {{ transform: scale(0.74); opacity: 0.45; }} 100% {{ transform: scale(1.38); opacity: 0; }} }}
    @keyframes flowA {{ from {{ stroke-dashoffset: 402; }} to {{ stroke-dashoffset: 0; }} }}
    @keyframes flowB {{ from {{ stroke-dashoffset: 0; }} to {{ stroke-dashoffset: 388; }} }}
    @keyframes scanMove {{ 0%, 100% {{ transform: translateY(-48px); opacity: 0.3; }} 50% {{ transform: translateY(310px); opacity: 0.9; }} }}
    @keyframes riseEmber {{ 0% {{ transform: translateY(58px); opacity: 0; }} 25% {{ opacity: 0.85; }} 75% {{ opacity: 0.55; }} 100% {{ transform: translateY(-84px); opacity: 0; }} }}
    @keyframes floatMask {{ 0%, 100% {{ transform: translateY(0px); }} 50% {{ transform: translateY(-3.5px); }} }}
  ]]></style>

  <rect x="0.5" y="0.5" width="899" height="299" rx="16" fill="{t['bg']}" />

  <g clip-path="url(#cardClip)">
    <rect x="0" y="0" width="900" height="300" fill="url(#dotGrid)" />
    {vignette_rect}

    <g id="bg-motion">
      <circle class="aura" cx="450" cy="150" r="160" fill="url(#crimsonAura)" />
      <g stroke="{t['trace_rail']}" stroke-width="1">
        <path d="M 0 82 L 220 82 L 258 120 L 380 120" />
        <path d="M 0 150 L 350 150" />
        <path d="M 0 218 L 220 218 L 258 180 L 380 180" />
        <path d="M 900 82 L 680 82 L 642 120 L 520 120" />
        <path d="M 900 150 L 550 150" />
        <path d="M 900 218 L 680 218 L 642 180 L 520 180" />
      </g>
      <g stroke-linecap="round"{trace_filter}>
        <path class="trace-a" d="M 0 82 L 220 82 L 258 120 L 380 120" stroke="{t['accent']}" stroke-width="1.5" />
        <path class="trace-b" d="M 0 150 L 350 150" stroke="{t['accent_soft']}" stroke-width="1.2" stroke-opacity="0.65" />
        <path class="trace-c" d="M 0 218 L 220 218 L 258 180 L 380 180" stroke="{t['accent']}" stroke-width="1.5" />
        <path class="trace-a" d="M 900 82 L 680 82 L 642 120 L 520 120" stroke="{t['accent']}" stroke-width="1.5" />
        <path class="trace-b" d="M 900 150 L 550 150" stroke="{t['accent_soft']}" stroke-width="1.2" stroke-opacity="0.65" />
        <path class="trace-c" d="M 900 218 L 680 218 L 642 180 L 520 180" stroke="{t['accent']}" stroke-width="1.5" />
      </g>
      <circle class="ripple-1" cx="450" cy="150" r="106" stroke="{t['accent']}" stroke-width="1" stroke-opacity="0.4" />
      <circle class="ripple-2" cx="450" cy="150" r="106" stroke="{t['accent_soft']}" stroke-width="0.9" stroke-opacity="0.32" />
      <circle class="ring-cw" cx="450" cy="150" r="126" stroke="{t['ring_outer']}" stroke-width="1" stroke-dasharray="3 9" />
      <circle class="ring-ccw" cx="450" cy="150" r="110" stroke="{t['accent']}" stroke-width="1.4" stroke-opacity="0.56" stroke-dasharray="42 54 14 68 28 60" stroke-linecap="round" />
      <circle class="ring-cw" cx="450" cy="150" r="94" stroke="{t['ring_inner']}" stroke-width="0.8" stroke-dasharray="16 24" />
      <g>
        <circle class="ember e1" cx="372" cy="172" r="1.6" fill="{t['accent_soft']}" />
        <circle class="ember e2" cx="400" cy="196" r="1.2" fill="{t['ember_sec']}" fill-opacity="{t['ember_sec_op']}" />
        <circle class="ember e3" cx="424" cy="162" r="1.8" fill="{t['accent']}" />
        <circle class="ember e4" cx="478" cy="186" r="1.5" fill="{t['accent_soft']}" />
        <circle class="ember e5" cx="504" cy="168" r="1.3" fill="{t['ember_sec']}" fill-opacity="{t['ember_sec_op']}" />
        <circle class="ember e6" cx="528" cy="192" r="1.7" fill="{t['accent']}" />
        <rect class="ember e7" x="388" y="160" width="1.2" height="14" rx="0.6" fill="{t['accent']}" fill-opacity="0.5" />
        <rect class="ember e8" x="514" y="156" width="1.2" height="16" rx="0.6" fill="{t['accent_soft']}" fill-opacity="0.45" />
      </g>
      <rect class="scan-beam" x="0" y="0" width="900" height="44" fill="url(#scanGrad)" />
    </g>

    <g class="mask-float" filter="url(#maskShadow)">
      <g transform="translate(450, 150) scale(1.0)">
        <g clip-path="url(#maskClip)">
          <path d="M 0,-100 C 28,-100 52,-95 62,-82 C 70,-68 71,-42 74,-12 C 76,14 68,42 54,67 C 39,90 18,104 0,105 C -18,104 -39,90 -54,67 C -68,42 -76,14 -74,-12 C -71,-42 -70,-68 -62,-82 C -52,-95 -28,-100 0,-100 Z" fill="url(#porcelainBase)" />
          <rect x="-80" y="-110" width="160" height="220" fill="url(#maskRimShadow)" />
          <ellipse cx="0" cy="-78" rx="34" ry="12" fill="url(#cheekGloss)" />
          <ellipse cx="-44" cy="10" rx="20" ry="13" fill="url(#cheekGloss)" />
          <ellipse cx="44" cy="10" rx="20" ry="13" fill="url(#cheekGloss)" />
          <ellipse cx="0" cy="52" rx="19" ry="5" fill="#FFFFFF" fill-opacity="0.64" />
          <path d="M -60,-34 C -48,-50 -24,-49 -10,-32 C -24,-38 -46,-39 -58,-27 Z" fill="#000000" fill-opacity="0.10" />
          <path d="M 60,-34 C 48,-50 24,-49 10,-32 C 24,-38 46,-39 58,-27 Z" fill="#000000" fill-opacity="0.10" />
          <path d="M -66,-9 C -56,-1 -39,-1 -18,-4" stroke="#000000" stroke-opacity="0.15" stroke-width="1.6" stroke-linecap="round" fill="none" />
          <path d="M 66,-9 C 56,-1 39,-1 18,-4" stroke="#000000" stroke-opacity="0.15" stroke-width="1.6" stroke-linecap="round" fill="none" />
          <path d="M -17,15 C -33,22 -49,26 -62,19" stroke="#000000" stroke-opacity="0.16" stroke-width="2.2" stroke-linecap="round" fill="none" />
          <path d="M 17,15 C 33,22 49,26 62,19" stroke="#000000" stroke-opacity="0.16" stroke-width="2.2" stroke-linecap="round" fill="none" />
          <path d="M -54,48 C -36,61 36,61 54,48" stroke="#000000" stroke-opacity="0.12" stroke-width="1.5" stroke-linecap="round" fill="none" />
          <path d="M -9,-32 C -11,-12 -14,2 -19,12 C -14,15 -9,14 -8,8 C -7,-6 -6,-20 -7,-32 Z" fill="#000000" fill-opacity="0.10" />
          <path d="M 9,-32 C 11,-12 14,2 19,12 C 14,15 9,14 8,8 C 7,-6 6,-20 7,-32 Z" fill="#000000" fill-opacity="0.10" />
          <path d="M -3.5,-28 C -2,-8 -3,5 0,14 C 3,5 2,-8 3.5,-28 Z" fill="#FFFFFF" fill-opacity="0.76" />
          <path d="M -16,13 C -11,21 11,21 16,13 C 9,18 -9,18 -16,13 Z" fill="#000000" fill-opacity="0.21" />
          <path d="M -13,13.5 C -10,16 -7,15.5 -5.5,14" stroke="#000000" stroke-opacity="0.29" stroke-width="1.4" stroke-linecap="round" fill="none" />
          <path d="M 13,13.5 C 10,16 7,15.5 5.5,14" stroke="#000000" stroke-opacity="0.29" stroke-width="1.4" stroke-linecap="round" fill="none" />
          <path d="M -22,57 C -10,61.5 10,61.5 22,57 C 10,59 -10,59 -22,57 Z" fill="#000000" fill-opacity="0.18" />
          <path d="M -8,-38 L -8,-48 C -22,-63 -46,-68 -61,-49 C -63,-45 -64,-40 -63,-36 C -59,-45 -47,-55 -30,-52 C -20,-50 -13,-44 -8,-38 Z" fill="#120C09" />
          <path d="M 8,-38 L 8,-48 C 22,-63 46,-68 61,-49 C 63,-45 64,-40 63,-36 C 59,-45 47,-55 30,-52 C 20,-50 13,-44 8,-38 Z" fill="#120C09" />
          <path d="M -12,-44 C -24,-56 -44,-59 -56,-46" stroke="#6B4A34" stroke-width="1.25" stroke-opacity="0.6" stroke-linecap="round" fill="none" />
          <path d="M 12,-44 C 24,-56 44,-59 56,-46" stroke="#6B4A34" stroke-width="1.25" stroke-opacity="0.6" stroke-linecap="round" fill="none" />
          <path d="M -48,-11 C -43,-22 -24,-23 -15,-13 C -23,-9 -39,-8 -48,-11 Z" fill="#050507" />
          <path d="M 48,-11 C 43,-22 24,-23 15,-13 C 23,-9 39,-8 48,-11 Z" fill="#050507" />
          <path d="M -50,-12 C -44,-24 -23,-25 -14,-14" stroke="#000000" stroke-opacity="0.23" stroke-width="1.15" stroke-linecap="round" fill="none" />
          <path d="M 50,-12 C 44,-24 23,-25 14,-14" stroke="#000000" stroke-opacity="0.23" stroke-width="1.15" stroke-linecap="round" fill="none" />
          <path d="M -1,24 C -7,28 -14,38 -23,41 C -36,44 -50,35 -58,18 L -53,18 C -46,31 -35,36 -25,33 C -17,30 -11,22 -3,19 Z" fill="#120C09" />
          <path d="M 1,24 C 7,28 14,38 23,41 C 36,44 50,35 58,18 L 53,18 C 46,31 35,36 25,33 C 17,30 11,22 3,19 Z" fill="#120C09" />
          <path d="M -8,26 C -16,35 -31,40 -46,32" stroke="#6B4A34" stroke-width="1.15" stroke-opacity="0.55" stroke-linecap="round" fill="none" />
          <path d="M 8,26 C 16,35 31,40 46,32" stroke="#6B4A34" stroke-width="1.15" stroke-opacity="0.55" stroke-linecap="round" fill="none" />
          <path d="M -19,44.5 C -8,45.5 8,45.5 19,44.5 C 8,47 -8,47 -19,44.5 Z" fill="#050507" />
          <path d="M -10.5,59 C -4,60.5 4,60.5 10.5,59 L 6.5,95 C 4,101 -4,101 -6.5,95 Z" fill="#120C09" />
          <path d="M -2.2,62 L -1.2,96 M 2.2,62 L 1.2,96" stroke="#6B4A34" stroke-width="1.1" stroke-opacity="0.5" stroke-linecap="round" fill="none" />
        </g>
        <path d="M 0,-100 C 28,-100 52,-95 62,-82 C 70,-68 71,-42 74,-12 C 76,14 68,42 54,67 C 39,90 18,104 0,105 C -18,104 -39,90 -54,67 C -68,42 -76,14 -74,-12 C -71,-42 -70,-68 -62,-82 C -52,-95 -28,-100 0,-100 Z" fill="none" stroke="{t['mask_outline']}" stroke-width="{t['mask_outline_w']}" stroke-opacity="{t['mask_outline_op']}" />
      </g>
    </g>

    <g transform="translate(40, 126)" stroke-width="2.4" stroke-linecap="square" stroke-linejoin="miter" fill="none">
      <path d="M 0,0 L 7.5,22 L 15,0" stroke="{t['accent']}" />
      <path d="M 24,0 L 38,0 L 38,11 L 27,11 M 38,11 L 38,22 L 24,22" stroke="{t['text']}" />
      <path d="M 48,22 L 48,0 L 63,22 L 63,0" stroke="{t['text']}" />
      <path d="M 73,0 L 82,0 C 86.5,0 88,4 88,11 C 88,18 86.5,22 82,22 L 73,22 Z" stroke="{t['text']}" />
      <path d="M 111,0 L 98,0 L 98,22 L 111,22 M 98,11 L 108,11" stroke="{t['text']}" />
      <path d="M 120,0 L 135,0 M 127.5,0 L 127.5,22" stroke="{t['text']}" />
      <path d="M 143,0 L 158,0 M 150.5,0 L 150.5,22" stroke="{t['text']}" />
      <path d="M 166,22 L 173.5,0 L 181,22 M 169,15 L 178,15" stroke="{t['text']}" />
      <path d="M 190,22 L 197.5,0 L 205,22 M 193,15 L 202,15" stroke="{t['text']}" />
      <path d="M 214,22 L 221.5,0 L 229,22 M 217,15 L 226,15" stroke="{t['text']}" />
    </g>
    <rect x="40" y="160" width="32" height="2" rx="1" fill="{t['accent']}" />
    <text x="40" y="180" class="sans" font-size="12.5" font-weight="500" fill="{t['muted']}" letter-spacing="0.2">Backend · Systems · Security</text>

    <g text-anchor="end" class="sans">
      <text x="860" y="144" font-size="13" font-weight="600" fill="{t['text_sub']}" letter-spacing="0.1"><tspan fill="{t['accent']}">★</tspan> {stars}  <tspan fill="{t['deep']}">·</tspan>  {repos} Repos</text>
      <text x="860" y="166" font-size="12" font-weight="400" fill="{t['dim']}" letter-spacing="0.2">Arch Linux · Hyprland</text>
    </g>
  </g>

  <rect x="0.5" y="0.5" width="899" height="299" rx="16" stroke="{t['border']}" stroke-width="1" />
</svg>
"""


def render_projects(theme_name: str, projects: list[dict], stats: dict) -> str:
    t = THEMES[theme_name]
    glow_filter_def = (
        """    <filter id="vGlow" x="-20%" y="-20%" width="140%" height="140%">
      <feGaussianBlur stdDeviation="1.4" result="blur" />
      <feMerge>
        <feMergeNode in="blur" />
        <feMergeNode in="SourceGraphic" />
      </feMerge>
    </filter>"""
        if t["glow"]
        else ""
    )
    glow_attr = ' filter="url(#vGlow)"' if t["glow"] else ""
    a, a2 = t["accent"], t["accent_soft"]
    r0, r1, r2 = t["ring_c0"], t["ring_c1"], t["ring_c2"]

    rows_svg = []
    shown_list = projects[:5]
    for idx, repo in enumerate(shown_list):
        y_top = 50 + idx * 57
        y_name = y_top + 25
        y_desc = y_top + 43
        y_mid = y_top + 29
        name = esc(repo["name"][:24])
        desc = esc(trim_one_line(repo.get("description"), max_len=58))
        lang = repo.get("language") or "—"
        lang_dot = t["lang_colors"].get(lang, t["dim"])
        stars = repo.get("stargazers_count", 0)
        star_text_color = t["text_sub"] if stars > 0 else t["dim"]

        if idx == 0:
            marker = f'      <rect class="d1" x="320" y="{y_top + 14}" width="2.5" height="30" rx="1.25" fill="{a}" />'
        else:
            dot_fill = a if idx == 1 else t["faint"]
            marker = f'      <circle class="d{idx + 1}" cx="322" cy="{y_mid}" r="2.2" fill="{dot_fill}" />'

        divider = (
            f'\n      <line x1="320" y1="{y_top + 57}" x2="868" y2="{y_top + 57}" stroke="{t["row_divider"]}" stroke-width="1" />'
            if idx < len(shown_list) - 1
            else ""
        )

        rows_svg.append(
            f'{marker}\n'
            f'      <text x="334" y="{y_name}" font-size="14.5" font-weight="600" fill="{t["text"]}" letter-spacing="-0.2">{name}</text>\n'
            f'      <text x="334" y="{y_desc}" font-size="11.5" font-weight="400" fill="{t["dim"]}">{desc}</text>\n'
            f'      <circle cx="722" cy="{y_mid}" r="3" fill="{lang_dot}" />\n'
            f'      <text x="732" y="{y_mid + 4}" font-size="11.5" font-weight="500" fill="{t["muted"]}">{esc(lang[:12])}</text>\n'
            f'      <text x="868" y="{y_mid + 4}" text-anchor="end" class="mono" font-size="11.5" fill="{star_text_color}"><tspan fill="{a}">★</tspan> {stars}</text>{divider}'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="900" height="356" viewBox="0 0 900 356" fill="none">
  <defs>
    <clipPath id="panelClip">
      <rect x="0.5" y="0.5" width="899" height="355" rx="16" />
    </clipPath>
    <clipPath id="leftClip">
      <rect x="1" y="1" width="286" height="354" />
    </clipPath>
    <radialGradient id="vAura" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#E11D48" stop-opacity="{t['v_aura_op0']}" />
      <stop offset="55%" stop-color="{t['v_aura_mid']}" stop-opacity="{t['v_aura_op1']}" />
      <stop offset="100%" stop-color="{t['bg']}" stop-opacity="0" />
    </radialGradient>
    <linearGradient id="sheenGrad" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="{a}" stop-opacity="0" />
      <stop offset="50%" stop-color="{a2}" stop-opacity="{t['sheen_op']}" />
      <stop offset="100%" stop-color="{a}" stop-opacity="0" />
    </linearGradient>
{glow_filter_def}
  </defs>

  <style><![CDATA[
    .sans {{ font-family: {SANS_STACK}; }}
    .mono {{ font-family: {MONO_STACK}; }}
    .art {{ font-family: {MONO_STACK}; font-size: 11.2px; white-space: pre; }}
    .aura {{ transform-box: fill-box; transform-origin: center; animation: auraBreath 6s ease-in-out infinite; }}
    .sheen {{ animation: sheenSlide 7s ease-in-out infinite; }}
    .v0 {{ animation: vWave 4.2s ease-in-out 0.00s infinite; }}
    .v1 {{ animation: vWave 4.2s ease-in-out 0.16s infinite; }}
    .v2 {{ animation: vWave 4.2s ease-in-out 0.32s infinite; }}
    .v3 {{ animation: vWave 4.2s ease-in-out 0.48s infinite; }}
    .v4 {{ animation: vWave 4.2s ease-in-out 0.64s infinite; }}
    .v5 {{ animation: vWave 4.2s ease-in-out 0.80s infinite; }}
    .v6 {{ animation: vWave 4.2s ease-in-out 0.96s infinite; }}
    .v7 {{ animation: vWave 4.2s ease-in-out 1.12s infinite; }}
    .r0 {{ animation: ringWave 5.4s ease-in-out 0.0s infinite; }}
    .r1 {{ animation: ringWave 5.4s ease-in-out 0.9s infinite; }}
    .r2 {{ animation: ringWave 5.4s ease-in-out 1.8s infinite; }}
    .d1 {{ animation: dotPulse 3.6s ease-in-out 0.00s infinite; }}
    .d2 {{ animation: dotPulse 3.6s ease-in-out 0.45s infinite; }}
    .d3 {{ animation: dotPulse 3.6s ease-in-out 0.90s infinite; }}
    .d4 {{ animation: dotPulse 3.6s ease-in-out 1.35s infinite; }}
    .d5 {{ animation: dotPulse 3.6s ease-in-out 1.80s infinite; }}
    @keyframes auraBreath {{ 0%, 100% {{ transform: scale(0.92); opacity: 0.7; }} 50% {{ transform: scale(1.08); opacity: 1; }} }}
    @keyframes sheenSlide {{ 0%, 100% {{ transform: translateX(-140px); opacity: 0.35; }} 50% {{ transform: translateX(300px); opacity: 0.95; }} }}
    @keyframes vWave {{ 0%, 100% {{ fill: {a}; opacity: 0.84; }} 45% {{ fill: {a2}; opacity: 1; }} }}
    @keyframes ringWave {{ 0%, 100% {{ opacity: 0.44; }} 50% {{ opacity: 0.9; }} }}
    @keyframes dotPulse {{ 0%, 100% {{ opacity: 0.4; }} 50% {{ opacity: 1; }} }}
  ]]></style>

  <rect x="0.5" y="0.5" width="899" height="355" rx="16" fill="{t['bg']}" />

  <g clip-path="url(#panelClip)">
    <g clip-path="url(#leftClip)">
      <circle class="aura" cx="144" cy="178" r="118" fill="url(#vAura)" />
      <rect class="sheen" x="0" y="0" width="96" height="356" fill="url(#sheenGrad)" />

      <g text-anchor="middle"{glow_attr}>
        <text x="144" y="79"  class="art" xml:space="preserve"><tspan class="v0" fill="{a}">▀███</tspan>                 <tspan class="v0" fill="{a}">███▀</tspan></text>
        <text x="144" y="94"  class="art" xml:space="preserve"><tspan class="v1" fill="{a}">███</tspan>    <tspan class="r0" fill="{r0}">░▒▓▓▓▓▓▒░</tspan>    <tspan class="v1" fill="{a}">███</tspan></text>
        <text x="144" y="109" class="art" xml:space="preserve"><tspan class="v1" fill="{a}">███</tspan> <tspan class="r0" fill="{r0}">░▒▓</tspan>       <tspan class="r0" fill="{r0}">▓▒░</tspan> <tspan class="v1" fill="{a}">███</tspan></text>
        <text x="144" y="124" class="art" xml:space="preserve"><tspan class="v2" fill="{a}">███</tspan><tspan class="r1" fill="{r1}">▓░</tspan>         <tspan class="r1" fill="{r1}">░▓</tspan><tspan class="v2" fill="{a}">███</tspan></text>
        <text x="144" y="139" class="art" xml:space="preserve"><tspan class="r1" fill="{r0}">░▓</tspan> <tspan class="v2" fill="{a}">███</tspan>           <tspan class="v2" fill="{a}">███</tspan> <tspan class="r1" fill="{r0}">▓░</tspan></text>
        <text x="144" y="154" class="art" xml:space="preserve"><tspan class="r1" fill="{r1}">░▓</tspan>   <tspan class="v3" fill="{a}">███</tspan>         <tspan class="v3" fill="{a}">███</tspan>   <tspan class="r1" fill="{r1}">▓░</tspan></text>
        <text x="144" y="169" class="art" xml:space="preserve"><tspan class="r2" fill="{r2}">▒▓</tspan>    <tspan class="v3" fill="{a}">███</tspan>       <tspan class="v3" fill="{a}">███</tspan>    <tspan class="r2" fill="{r2}">▓▒</tspan></text>
        <text x="144" y="184" class="art" xml:space="preserve"><tspan class="r2" fill="{r2}">▒▓</tspan>     <tspan class="v4" fill="{a}">███</tspan>     <tspan class="v4" fill="{a}">███</tspan>     <tspan class="r2" fill="{r2}">▓▒</tspan></text>
        <text x="144" y="199" class="art" xml:space="preserve"><tspan class="r1" fill="{r1}">░▓</tspan>      <tspan class="v4" fill="{a}">███</tspan>   <tspan class="v4" fill="{a}">███</tspan>      <tspan class="r1" fill="{r1}">▓░</tspan></text>
        <text x="144" y="214" class="art" xml:space="preserve"><tspan class="r1" fill="{r0}">░▓</tspan>      <tspan class="v5" fill="{a}">███</tspan> <tspan class="v5" fill="{a}">███</tspan>      <tspan class="r1" fill="{r0}">▓░</tspan></text>
        <text x="144" y="229" class="art" xml:space="preserve"><tspan class="r0" fill="{r0}">░▒▓</tspan>     <tspan class="v5" fill="{a}">█████</tspan>     <tspan class="r0" fill="{r0}">▓▒░</tspan></text>
        <text x="144" y="244" class="art" xml:space="preserve"><tspan class="r0" fill="{r0}">░▒▓</tspan>    <tspan class="v6" fill="{a}">███</tspan>    <tspan class="r0" fill="{r0}">▓▒░</tspan></text>
        <text x="144" y="259" class="art" xml:space="preserve"><tspan class="r2" fill="{r1}">░▒▓▓</tspan><tspan class="v6" fill="{a}">███</tspan><tspan class="r2" fill="{r1}">▓▓▒░</tspan></text>
        <text x="144" y="274" class="art" xml:space="preserve"><tspan class="v7" fill="{a2}">▀█▀</tspan></text>
        <text x="144" y="289" class="art" xml:space="preserve"><tspan class="v7" fill="{a2}">▀</tspan></text>
      </g>
    </g>

    <line x1="288" y1="24" x2="288" y2="332" stroke="{t['divider']}" stroke-width="1" />

    <g class="sans">
      <text x="320" y="34" font-size="10" font-weight="600" fill="{t['dim']}" letter-spacing="1.8">PROJECTS</text>
      <text x="868" y="34" text-anchor="end" font-size="11" font-weight="500" fill="{t['faint']}">{len(shown_list)} of {stats['public_repos']}</text>
      <line x1="320" y1="50" x2="868" y2="50" stroke="{t['divider']}" stroke-width="1" />

{chr(10).join(rows_svg)}
    </g>
  </g>

  <rect x="0.5" y="0.5" width="899" height="355" rx="16" stroke="{t['border']}" stroke-width="1" />
</svg>
"""


def render_stats(theme_name: str, stats: dict) -> str:
    t = THEMES[theme_name]
    latest_repo = esc(stats["latest_repo"])
    latest_month = esc(stats["latest_month"])
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="442" height="168" viewBox="0 0 442 168" fill="none">
  <style><![CDATA[
    .sans {{ font-family: {SANS_STACK}; }}
  ]]></style>
  <rect x="0.5" y="0.5" width="441" height="167" rx="16" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1" />
  <text x="24" y="30" class="sans" font-size="10" font-weight="600" fill="{t['dim']}" letter-spacing="1.6">OVERVIEW</text>
  <text x="418" y="30" text-anchor="end" class="sans" font-size="11" fill="{t['faint']}">{latest_repo} · {latest_month}</text>

  <g class="sans">
    <rect x="24" y="44" width="190" height="48" rx="10" fill="{t['surface']}" stroke="{t['inner_border']}" stroke-width="1" />
    <text x="38" y="62" font-size="10.5" font-weight="500" fill="{t['dim']}">Stars</text>
    <text x="38" y="82" font-size="18" font-weight="700" fill="{t['text']}" letter-spacing="-0.3">{stats['total_stars']}</text>

    <rect x="228" y="44" width="190" height="48" rx="10" fill="{t['surface']}" stroke="{t['inner_border']}" stroke-width="1" />
    <text x="242" y="62" font-size="10.5" font-weight="500" fill="{t['dim']}">Public Repos</text>
    <text x="242" y="82" font-size="18" font-weight="700" fill="{t['text']}" letter-spacing="-0.3">{stats['public_repos']}</text>

    <rect x="24" y="102" width="190" height="48" rx="10" fill="{t['surface']}" stroke="{t['inner_border']}" stroke-width="1" />
    <text x="38" y="120" font-size="10.5" font-weight="500" fill="{t['dim']}">Followers</text>
    <text x="38" y="140" font-size="18" font-weight="700" fill="{t['text']}" letter-spacing="-0.3">{stats['followers']}</text>

    <rect x="228" y="102" width="190" height="48" rx="10" fill="{t['surface']}" stroke="{t['inner_border']}" stroke-width="1" />
    <text x="242" y="120" font-size="10.5" font-weight="500" fill="{t['dim']}">Active Since</text>
    <text x="242" y="140" font-size="18" font-weight="700" fill="{t['text']}" letter-spacing="-0.3">{esc(stats['since'])}</text>
  </g>
</svg>
"""


def render_langs(theme_name: str, lang_items: list[tuple[str, float]]) -> str:
    t = THEMES[theme_name]
    palette = t["lang_palette"]
    total_w = 394
    gap = 2
    n = len(lang_items)
    usable_w = total_w - gap * max(0, n - 1)

    bars = []
    x = 24.0
    for idx, (_, pct) in enumerate(lang_items):
        w = max(6.0, usable_w * (pct / 100.0))
        if idx == n - 1:
            w = max(4.0, (24 + total_w) - x)
        color = palette[idx % len(palette)]
        bars.append(f'    <rect x="{x:.1f}" y="46" width="{w:.1f}" height="7" fill="{color}" />')
        x += w + gap

    legend = []
    for idx, (name, pct) in enumerate(lang_items[:6]):
        col = idx % 2
        row = idx // 2
        cx = 28 if col == 0 else 236
        tx = 40 if col == 0 else 248
        px = 206 if col == 0 else 418
        cy = 80 + row * 30
        ty = cy + 4
        color = palette[idx % len(palette)]
        legend.append(
            f'    <circle cx="{cx}" cy="{cy}" r="3.5" fill="{color}" />\n'
            f'    <text x="{tx}" y="{ty}" font-weight="500" fill="{t["text_sub"]}">{esc(name[:14])}</text>\n'
            f'    <text x="{px}" y="{ty}" text-anchor="end" class="mono" font-size="11" fill="{t["dim"]}">{pct:.1f}%</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="442" height="168" viewBox="0 0 442 168" fill="none">
  <defs>
    <clipPath id="barClip">
      <rect x="24" y="46" width="394" height="7" rx="3.5" />
    </clipPath>
  </defs>
  <style><![CDATA[
    .sans {{ font-family: {SANS_STACK}; }}
    .mono {{ font-family: {MONO_STACK}; }}
  ]]></style>
  <rect x="0.5" y="0.5" width="441" height="167" rx="16" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1" />
  <text x="24" y="30" class="sans" font-size="10" font-weight="600" fill="{t['dim']}" letter-spacing="1.6">LANGUAGES</text>

  <rect x="24" y="46" width="394" height="7" rx="3.5" fill="{t['bar_bg']}" />
  <g clip-path="url(#barClip)">
{chr(10).join(bars)}
  </g>

  <g class="sans" font-size="12">
{chr(10).join(legend)}
  </g>
</svg>
"""


def select_projects(repos: list[dict]) -> list[dict]:
    candidates = [
        r for r in repos
        if not r.get("fork") and not r.get("archived") and r["name"].lower() not in EXCLUDED_FROM_LIST
    ]
    if not candidates:
        candidates = [r for r in repos if not r.get("fork")]

    selected: list[dict] = []
    flagship = next((r for r in candidates if r["name"].lower() == PINNED_FLAGSHIP.lower()), None)
    if flagship is not None:
        selected.append(flagship)

    remaining = [r for r in candidates if r not in selected]
    if remaining:
        latest = max(remaining, key=lambda r: (r.get("created_at", ""), r.get("pushed_at", "")))
        selected.append(latest)
        remaining = [r for r in remaining if r["name"] != latest["name"]]

    remaining.sort(key=lambda r: (r.get("stargazers_count", 0), r.get("pushed_at", "")), reverse=True)
    selected.extend(remaining[: max(0, 5 - len(selected))])
    return selected[:5]


def build_archive_markdown(repos: list[dict]) -> str:
    visible = [
        r for r in repos
        if not r.get("fork") and r["name"].lower() != USERNAME.lower()
    ]
    visible.sort(key=lambda r: (r.get("pushed_at") or ""), reverse=True)

    rows = [
        "| Repo | Description | Lang | Stars | Updated |",
        "| :--- | :--- | :--- | :---: | :---: |",
    ]
    for r in visible:
        desc = (r.get("description") or "—").replace("|", "\\|")
        if len(desc) > 80:
            desc = desc[:79].rstrip() + "…"
        lang = r.get("language") or "—"
        stars = r.get("stargazers_count", 0)
        updated = fmt_month_year(r.get("pushed_at"))
        rows.append(f'| **[{r["name"]}]({r["html_url"]})** | {desc} | `{lang}` | ★ {stars} | {updated} |')
    return "\n".join(rows)


def replace_section(content: str, marker: str, replacement: str) -> str:
    pattern = re.compile(rf"(<!-- {marker}:START -->)(.*?)(<!-- {marker}:END -->)", re.DOTALL)
    return pattern.sub(rf"\1\n{replacement}\n\3", content)


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    for pattern in ("project-*.svg", "projects-fetch-*.svg"):
        for stale in ASSETS.glob(pattern):
            stale.unlink(missing_ok=True)

    user = gh_get(f"/users/{USERNAME}")
    repos = gh_get(f"/users/{USERNAME}/repos?per_page=100&type=owner&sort=pushed")

    non_fork = [r for r in repos if not r.get("fork")]
    total_stars = sum(r.get("stargazers_count", 0) for r in repos)
    latest_repo_obj = max(
        (r for r in non_fork if r["name"].lower() != USERNAME.lower()),
        key=lambda r: r.get("pushed_at") or "",
        default=non_fork[0] if non_fork else {"name": USERNAME, "pushed_at": ""},
    )

    stats = {
        "total_stars": total_stars,
        "public_repos": user.get("public_repos", len(repos)),
        "followers": user.get("followers", 0),
        "since": (user.get("created_at") or "2023")[:4],
        "latest_repo": latest_repo_obj["name"],
        "latest_month": fmt_month_year(latest_repo_obj.get("pushed_at")),
    }

    lang_bytes: dict[str, int] = {}
    for r in non_fork:
        if r["name"].lower() == USERNAME.lower():
            continue
        try:
            langs = gh_get(f"/repos/{USERNAME}/{r['name']}/languages")
            for k, v in langs.items():
                lang_bytes[k] = lang_bytes.get(k, 0) + int(v)
        except (urllib.error.URLError, KeyError, ValueError):
            lang = r.get("language")
            if lang:
                lang_bytes[lang] = lang_bytes.get(lang, 0) + max(1, int(r.get("size", 1)))

    total_bytes = sum(lang_bytes.values()) or 1
    sorted_langs = sorted(lang_bytes.items(), key=lambda item: item[1], reverse=True)
    top_langs = [(k, (v / total_bytes) * 100.0) for k, v in sorted_langs[:5]]
    if len(sorted_langs) > 5:
        other_pct = sum(v for _, v in sorted_langs[5:]) / total_bytes * 100.0
        if other_pct >= 0.5:
            top_langs.append(("Other", other_pct))
    if not top_langs:
        top_langs = [("TypeScript", 50.0), ("Python", 50.0)]

    featured_projects = select_projects(repos)

    for theme_name in ("dark", "light"):
        (ASSETS / f"hero-{theme_name}.svg").write_text(render_hero(theme_name, stats), encoding="utf-8")
        (ASSETS / f"projects-{theme_name}.svg").write_text(
            render_projects(theme_name, featured_projects, stats), encoding="utf-8"
        )
        (ASSETS / f"stats-{theme_name}.svg").write_text(render_stats(theme_name, stats), encoding="utf-8")
        (ASSETS / f"langs-{theme_name}.svg").write_text(render_langs(theme_name, top_langs), encoding="utf-8")

    if README.exists():
        md = README.read_text(encoding="utf-8")
        md = replace_section(md, "ARCHIVE", build_archive_markdown(repos))
        README.write_text(md, encoding="utf-8")


if __name__ == "__main__":
    main()
