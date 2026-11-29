#!/usr/bin/env python3
"""Generate dark/light AMOLED Vendetta SVGs & update README.md."""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import re
import textwrap
import urllib.error
import urllib.request
from pathlib import Path

USERNAME = os.environ.get("GITHUB_USERNAME", "v3ndettaaa")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
README = ROOT / "README.md"

EXCLUDED_FROM_BENTO = {USERNAME.lower(), f"{USERNAME.lower()}.github.io"}
PINNED_FLAGSHIP = "veditor"

MONO_STACK = "'Geist Mono', 'JetBrains Mono', 'Fira Code', 'SF Mono', 'Cascadia Code', ui-monospace, Menlo, Consolas, monospace"

THEMES = {
    "dark": {
        "bg": "#000000",
        "stage": "#050507",
        "surface": "#060608",
        "border": "#1F1F26",
        "inner_border": "#18181B",
        "chrome_dot": "#27272A",
        "accent": "#E11D48",
        "accent_soft": "#FB7185",
        "text": "#FAFAFA",
        "text_sub": "#D4D4D8",
        "muted": "#A1A1AA",
        "dim": "#71717A",
        "faint": "#52525B",
        "ghost": "#3F3F46",
        "bar_bg": "#18181B",
        "track": "#27272A",
        "dot": "#FFFFFF",
        "dot_op": "0.075",
        "trace_rail": "#1E1E24",
        "ring_outer": "#27272A",
        "ring_inner": "#3F3F46",
        "lang_palette": ["#E11D48", "#F4F4F5", "#A1A1AA", "#71717A", "#52525B", "#3F3F46"],
        "vignette": True,
        "glow": True,
        "aura_mid": "#9F1239",
        "aura_op0": "0.46",
        "aura_op1": "0.18",
        "scan_op": "0.09",
        "sweep_op": "0.13",
        "shadow_color": "#000000",
        "shadow_op": "0.92",
        "ember_sec": "#FFFFFF",
        "ember_sec_op": "0.7",
        "porcelain_1": "#F2F0EC",
        "porcelain_2": "#D4CFC7",
        "porcelain_3": "#A6A097",
        "rim_op": "0.34",
        "gloss_op": "0.72",
        "mask_outline": "#E11D48",
        "mask_outline_w": "1.1",
        "mask_outline_op": "0.35",
    },
    "light": {
        "bg": "#FAFAFA",
        "stage": "#FFFFFF",
        "surface": "#FFFFFF",
        "border": "#E4E4E7",
        "inner_border": "#E4E4E7",
        "chrome_dot": "#D4D4D8",
        "accent": "#BE123C",
        "accent_soft": "#E11D48",
        "text": "#09090B",
        "text_sub": "#27272A",
        "muted": "#52525B",
        "dim": "#71717A",
        "faint": "#71717A",
        "ghost": "#D4D4D8",
        "bar_bg": "#E4E4E7",
        "track": "#E4E4E7",
        "dot": "#09090B",
        "dot_op": "0.08",
        "trace_rail": "#E4E4E7",
        "ring_outer": "#D4D4D8",
        "ring_inner": "#A1A1AA",
        "lang_palette": ["#BE123C", "#18181B", "#52525B", "#71717A", "#A1A1AA", "#D4D4D8"],
        "vignette": False,
        "glow": False,
        "aura_mid": "#FDA4AF",
        "aura_op0": "0.22",
        "aura_op1": "0.14",
        "scan_op": "0.07",
        "sweep_op": "0.09",
        "shadow_color": "#09090B",
        "shadow_op": "0.18",
        "ember_sec": "#18181B",
        "ember_sec_op": "0.45",
        "porcelain_1": "#F6F4F0",
        "porcelain_2": "#DDD8D0",
        "porcelain_3": "#C4BEB4",
        "rim_op": "0.22",
        "gloss_op": "0.85",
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


def wrap_lines(text: str, width: int, max_lines: int = 2) -> list[str]:
    clean = " ".join((text or "").split())
    if not clean:
        return [""]
    lines = textwrap.wrap(clean, width=width)
    if len(lines) > max_lines:
        trimmed = lines[max_lines - 1]
        if len(trimmed) > width - 1:
            trimmed = trimmed[: width - 1].rstrip(" .,;:-")
        lines = lines[: max_lines - 1] + [trimmed + "…"]
    return lines


def get_description(repo: dict) -> str:
    return (repo.get("description") or "").strip()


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
      <stop offset="58%" stop-color="{t['porcelain_1']}" />
      <stop offset="88%" stop-color="{t['porcelain_2']}" />
      <stop offset="100%" stop-color="{t['porcelain_3']}" />
    </radialGradient>
    <radialGradient id="maskRimShadow" cx="50%" cy="46%" r="55%">
      <stop offset="68%" stop-color="#000000" stop-opacity="0" />
      <stop offset="100%" stop-color="#000000" stop-opacity="{t['rim_op']}" />
    </radialGradient>
    <radialGradient id="cheekGloss" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#FFFFFF" stop-opacity="{t['gloss_op']}" />
      <stop offset="100%" stop-color="#FFFFFF" stop-opacity="0" />
    </radialGradient>
    <filter id="maskShadow" x="-25%" y="-25%" width="150%" height="150%">
      <feDropShadow dx="0" dy="10" stdDeviation="14" flood-color="{t['shadow_color']}" flood-opacity="{t['shadow_op']}" />
      {extra_shadow}
    </filter>
{glow_def}
  </defs>

  <style><![CDATA[
    .mono {{ font-family: {MONO_STACK}; }}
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
          <ellipse cx="0" cy="52" rx="19" ry="5" fill="#FFFFFF" fill-opacity="0.62" />
          <path d="M -60,-34 C -48,-50 -24,-49 -10,-32 C -24,-38 -46,-39 -58,-27 Z" fill="#000000" fill-opacity="0.10" />
          <path d="M 60,-34 C 48,-50 24,-49 10,-32 C 24,-38 46,-39 58,-27 Z" fill="#000000" fill-opacity="0.10" />
          <path d="M -66,-9 C -56,-1 -39,-1 -18,-4" stroke="#000000" stroke-opacity="0.15" stroke-width="1.6" stroke-linecap="round" fill="none" />
          <path d="M 66,-9 C 56,-1 39,-1 18,-4" stroke="#000000" stroke-opacity="0.15" stroke-width="1.6" stroke-linecap="round" fill="none" />
          <path d="M -17,15 C -33,22 -49,26 -62,19" stroke="#000000" stroke-opacity="0.16" stroke-width="2.2" stroke-linecap="round" fill="none" />
          <path d="M 17,15 C 33,22 49,26 62,19" stroke="#000000" stroke-opacity="0.16" stroke-width="2.2" stroke-linecap="round" fill="none" />
          <path d="M -54,48 C -36,61 36,61 54,48" stroke="#000000" stroke-opacity="0.12" stroke-width="1.5" stroke-linecap="round" fill="none" />
          <path d="M -9,-32 C -11,-12 -14,2 -19,12 C -14,15 -9,14 -8,8 C -7,-6 -6,-20 -7,-32 Z" fill="#000000" fill-opacity="0.10" />
          <path d="M 9,-32 C 11,-12 14,2 19,12 C 14,15 9,14 8,8 C 7,-6 6,-20 7,-32 Z" fill="#000000" fill-opacity="0.10" />
          <path d="M -3.5,-28 C -2,-8 -3,5 0,14 C 3,5 2,-8 3.5,-28 Z" fill="#FFFFFF" fill-opacity="0.75" />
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

    <g transform="translate(38, 128)" stroke-width="2.4" stroke-linecap="square" stroke-linejoin="miter" fill="none">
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
    <rect x="38" y="164" width="38" height="2" rx="1" fill="{t['accent']}" />
    <text x="38" y="185" class="mono" font-size="11.5" fill="{t['muted']}" letter-spacing="1.2">backend · systems · security</text>

    <g text-anchor="end" class="mono">
      <text x="862" y="146" font-size="11.5" fill="{t['text_sub']}" letter-spacing="1"><tspan fill="{t['accent']}">★</tspan> {stars}   <tspan fill="{t['ghost']}">/</tspan>   {repos} repos</text>
      <text x="862" y="170" font-size="10.5" fill="{t['dim']}" letter-spacing="1.2">arch · hyprland</text>
    </g>
  </g>

  <rect x="0.5" y="0.5" width="899" height="299" rx="16" stroke="{t['border']}" stroke-width="1" />
</svg>
"""


def ascii_scene_for_repo(repo: dict, t: dict) -> list[str]:
    """Return 5 SVG <text> lines of themed animated ASCII art for a bento modal."""
    name = repo["name"].lower()
    lang = (repo.get("language") or "code").lower()
    ac = t["accent"]
    acs = t["accent_soft"]
    tx = t["text"]
    ts = t["text_sub"]
    mu = t["muted"]
    dm = t["dim"]
    fn = t["faint"]
    tr = t["track"]

    if name == "vmd":
        return [
            f'<text x="32" y="64" class="art" fill="{fn}" xml:space="preserve">┌─ source.md ───────┬─ preview ───────────┐</text>',
            f'<text x="32" y="80" class="art" fill="{mu}" xml:space="preserve">│ <tspan fill="{ac}">#</tspan> <tspan fill="{tx}">notes</tspan>           │ <tspan class="p1" fill="{tx}">▓▓▓▓▓▓▓▓▓</tspan>           │</text>',
            f'<text x="32" y="96" class="art" fill="{dm}" xml:space="preserve">│ <tspan fill="{acs}">&gt;</tspan> rtl · offline   │ <tspan fill="{ac}">┃</tspan> <tspan class="p2" fill="{mu}">▒▒▒▒▒▒▒▒▒▒▒▒</tspan>      │</text>',
            f'<text x="32" y="112" class="art" fill="{dm}" xml:space="preserve">│ - split mode<tspan class="blink" fill="{ac}">█</tspan>     │ <tspan fill="{ac}">•</tspan> <tspan class="p3" fill="{dm}">░░░░░░░░░</tspan>         │</text>',
            f'<text x="32" y="128" class="art" fill="{fn}" xml:space="preserve">└───────────────────┴─────────────────────┘</text>',
        ]

    if name in {"haveall", "serverflow", "tgproxbot"}:
        return [
            f'<text x="32" y="64" class="art" fill="{fn}" xml:space="preserve">            <tspan class="p3" fill="{fn}">╭───────╮</tspan>            <tspan fill="{dm}">[node]</tspan></text>',
            f'<text x="32" y="80" class="art" fill="{dm}" xml:space="preserve">       <tspan class="p3" fill="{dm}">((</tspan>  <tspan class="p2" fill="{acs}">╭─┴─╮</tspan>   <tspan class="p3" fill="{dm}">))</tspan>   <tspan class="p1" fill="{ac}">───►</tspan>  <tspan fill="{ts}">relay</tspan></text>',
            f'<text x="32" y="96" class="art" fill="{mu}" xml:space="preserve">      <tspan class="p3" fill="{dm}">(((</tspan>  <tspan class="p2" fill="{ac}">│</tspan> <tspan class="p1" fill="{tx}">●</tspan> <tspan class="p2" fill="{ac}">│</tspan>  <tspan class="p3" fill="{dm}">)))</tspan>  <tspan class="p2" fill="{acs}">◄───</tspan>  <tspan fill="{mu}">client</tspan></text>',
            f'<text x="32" y="112" class="art" fill="{dm}" xml:space="preserve">       <tspan class="p3" fill="{dm}">((</tspan>  <tspan class="p2" fill="{acs}">╰─┬─╯</tspan>   <tspan class="p3" fill="{dm}">))</tspan>   <tspan class="p3" fill="{fn}">────</tspan>  <tspan fill="{dm}">bot</tspan></text>',
            f'<text x="32" y="128" class="art" fill="{fn}" xml:space="preserve">            <tspan class="p3" fill="{fn}">╰───────╯</tspan>            <tspan class="p1" fill="{ac}">●</tspan> <tspan fill="{fn}">up</tspan></text>',
        ]

    if name == "getridofthem":
        return [
            f'<text x="32" y="64" class="art" fill="{fn}" xml:space="preserve">  <tspan class="p3" fill="{fn}">░#@%$!*</tspan>  <tspan fill="{tr}">╲</tspan>   <tspan class="p1" fill="{ac}">┃</tspan>   <tspan fill="{dm}">clean feed</tspan></text>',
            f'<text x="32" y="80" class="art" fill="{dm}" xml:space="preserve">  <tspan class="p3" fill="{dm}">▒noise!&amp;</tspan>  <tspan class="p1" fill="{ac}">──►</tspan> <tspan class="p1" fill="{ac}">┃</tspan> <tspan class="p2" fill="{tx}">───────────</tspan></text>',
            f'<text x="32" y="96" class="art" fill="{fn}" xml:space="preserve">  <tspan class="p3" fill="{fn}">▓spam?#@</tspan>  <tspan class="p2" fill="{acs}">──►</tspan> <tspan class="p1" fill="{ac}">┃</tspan> <tspan fill="{ts}">───────────</tspan></text>',
            f'<text x="32" y="112" class="art" fill="{fn}" xml:space="preserve">  <tspan class="p3" fill="{tr}">░bot*!%$</tspan>  <tspan fill="{tr}">╱</tspan>   <tspan class="p1" fill="{ac}">┃</tspan>   <tspan fill="{fn}">filtered ✓</tspan></text>',
            f'<text x="32" y="128" class="art" fill="{fn}" xml:space="preserve">  [raw]        [shield]    [quiet]</text>',
        ]

    if name == "konkur-helper":
        return [
            f'<text x="32" y="64" class="art" fill="{fn}" xml:space="preserve">┌─ plan ──────────────────────────────┐</text>',
            f'<text x="32" y="80" class="art" fill="{mu}" xml:space="preserve">│ <tspan fill="{ac}">[✓]</tspan> math     <tspan class="p1" fill="{tx}">████████████</tspan><tspan fill="{tr}">░░</tspan>  86%  │</text>',
            f'<text x="32" y="96" class="art" fill="{mu}" xml:space="preserve">│ <tspan fill="{ac}">[✓]</tspan> physics  <tspan class="p2" fill="{acs}">██████████</tspan><tspan fill="{tr}">░░░░</tspan>  72%  │</text>',
            f'<text x="32" y="112" class="art" fill="{dm}" xml:space="preserve">│ <tspan class="p3" fill="{ac}">[●]</tspan> exams    <tspan class="p3" fill="{ac}">████████</tspan><tspan fill="{tr}">░░░░░░</tspan>  58%  │</text>',
            f'<text x="32" y="128" class="art" fill="{fn}" xml:space="preserve">└─────────────────────────────────────┘</text>',
        ]

    if "scan" in name or "net" in name or "whois" in name:
        return [
            f'<text x="32" y="64" class="art" fill="{fn}" xml:space="preserve">  <tspan class="p1" fill="{ac}">●</tspan> probe  <tspan fill="{ts}">0.0.0.0/24</tspan>          <tspan fill="{dm}">[ok]</tspan></text>',
            f'<text x="32" y="80" class="art" fill="{dm}" xml:space="preserve">  ├─ latency  <tspan class="p1" fill="{tx}">▂▄▆█▆▄</tspan>         18ms</text>',
            f'<text x="32" y="96" class="art" fill="{dm}" xml:space="preserve">  ├─ route    <tspan class="p2" fill="{acs}">──►──►──►</tspan>      clean</text>',
            f'<text x="32" y="112" class="art" fill="{dm}" xml:space="preserve">  └─ packets  <tspan class="p3" fill="{ac}">▓▓▓▓▓▓▓▓</tspan><tspan fill="{tr}">░░</tspan>     live</text>',
            f'<text x="32" y="128" class="art" fill="{fn}" xml:space="preserve">  $ <tspan fill="{mu}">{esc(repo["name"][:22])}</tspan><tspan class="blink" fill="{ac}">█</tspan></text>',
        ]

    # Clean animated terminal scene for any newly created repository
    short_name = esc(repo["name"][:20])
    short_lang = esc(lang[:10])
    return [
        f'<text x="32" y="64" class="art" fill="{fn}" xml:space="preserve">┌─ {short_name.ljust(22, "─")}─ [{short_lang}] ─┐</text>',
        f'<text x="32" y="80" class="art" fill="{mu}" xml:space="preserve">│ <tspan fill="{ac}">$</tspan> <tspan fill="{tx}">git clone</tspan> {short_name.ljust(22)} │</text>',
        f'<text x="32" y="96" class="art" fill="{dm}" xml:space="preserve">│   <tspan class="p1" fill="{ac}">▸</tspan> build   <tspan class="p2" fill="{tx}">██████████</tspan><tspan fill="{tr}">░░░░</tspan>  <tspan fill="{mu}">ok</tspan>  │</text>',
        f'<text x="32" y="112" class="art" fill="{dm}" xml:space="preserve">│   <tspan class="p2" fill="{acs}">▸</tspan> status  <tspan class="p3" fill="{ac}">●</tspan> active<tspan class="blink" fill="{ac}">█</tspan>             │</text>',
        f'<text x="32" y="128" class="art" fill="{fn}" xml:space="preserve">└───────────────────────────────────────┘</text>',
    ]


def render_featured_card(theme_name: str, repo: dict) -> str:
    t = THEMES[theme_name]
    desc_lines = wrap_lines(get_description(repo), width=44, max_lines=3)
    while len(desc_lines) < 3:
        desc_lines.append("")
    lang = esc(repo.get("language") or "Repository")
    stars = repo.get("stargazers_count", 0)
    updated = esc(fmt_month_year(repo.get("pushed_at")))

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="900" height="214" viewBox="0 0 900 214" fill="none">
  <defs>
    <clipPath id="asciiClip">
      <rect x="468" y="48" width="412" height="148" rx="10" />
    </clipPath>
    <linearGradient id="sweep" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{t['accent']}" stop-opacity="0" />
      <stop offset="50%" stop-color="{t['accent']}" stop-opacity="{t['sweep_op']}" />
      <stop offset="100%" stop-color="{t['accent']}" stop-opacity="0" />
    </linearGradient>
  </defs>
  <style><![CDATA[
    .mono {{ font-family: {MONO_STACK}; }}
    .art {{ font-family: {MONO_STACK}; font-size: 11px; white-space: pre; }}
    .sweep {{ animation: sweepX 5.5s ease-in-out infinite; }}
    .p1 {{ animation: pulseA 3.2s ease-in-out infinite; }}
    .p2 {{ animation: pulseA 3.2s ease-in-out 0.6s infinite; }}
    .p3 {{ animation: pulseA 3.2s ease-in-out 1.2s infinite; }}
    .blink {{ animation: curBlink 1.1s step-end infinite; }}
    @keyframes sweepX {{ 0%, 100% {{ transform: translateX(-140px); }} 50% {{ transform: translateX(420px); }} }}
    @keyframes pulseA {{ 0%, 100% {{ opacity: 0.42; }} 50% {{ opacity: 1; }} }}
    @keyframes curBlink {{ 0%, 49% {{ opacity: 1; }} 50%, 100% {{ opacity: 0; }} }}
  ]]></style>

  <rect x="0.5" y="0.5" width="899" height="213" rx="14" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1" />
  <line x1="1" y1="34" x2="899" y2="34" stroke="{t['inner_border']}" stroke-width="1" />
  <circle cx="20" cy="17" r="3.5" fill="{t['accent']}" />
  <circle cx="33" cy="17" r="3.5" fill="{t['chrome_dot']}" />
  <circle cx="46" cy="17" r="3.5" fill="{t['chrome_dot']}" />
  <text x="64" y="21" class="mono" font-size="11" fill="{t['muted']}">~/{esc(repo['name'])}</text>
  <text x="880" y="21" text-anchor="end" class="mono" font-size="11" fill="{t['dim']}"><tspan fill="{t['accent']}">★</tspan> {stars}  ·  {lang}  ↗</text>

  <text x="28" y="84" class="mono" font-size="24" font-weight="700" fill="{t['text']}" letter-spacing="0.5">{esc(repo['name'])}</text>
  <rect x="28" y="96" width="32" height="2" rx="1" fill="{t['accent']}" />
  <text x="28" y="122" class="mono" font-size="11.5" fill="{t['muted']}">{esc(desc_lines[0])}</text>
  <text x="28" y="140" class="mono" font-size="11.5" fill="{t['muted']}">{esc(desc_lines[1])}</text>
  <text x="28" y="158" class="mono" font-size="11.5" fill="{t['muted']}">{esc(desc_lines[2])}</text>

  <g class="mono" font-size="10.5">
    <circle cx="33" cy="186" r="3.5" fill="{t['accent']}" />
    <text x="44" y="190" fill="{t['text_sub']}">{lang}</text>
    <text x="444" y="190" text-anchor="end" fill="{t['faint']}">{updated}</text>
  </g>

  <rect x="468" y="48" width="412" height="148" rx="10" fill="{t['stage']}" stroke="{t['inner_border']}" stroke-width="1" />
  <g clip-path="url(#asciiClip)">
    <rect class="sweep" x="468" y="48" width="120" height="148" fill="url(#sweep)" />
    <text x="486" y="72" class="art" fill="{t['faint']}" xml:space="preserve">┌──────────────────────────────┐  [pdf]</text>
    <text x="486" y="88" class="art" fill="{t['muted']}" xml:space="preserve">│ <tspan fill="{t['text']}">page 01</tspan>   <tspan class="p1" fill="{t['accent']}">▄▄▄</tspan>  ink · shapes    │  <tspan fill="{t['dim']}">rtl ✓</tspan></text>
    <text x="486" y="104" class="art" fill="{t['ghost']}" xml:space="preserve">│ ──────────────────────────── │</text>
    <text x="486" y="120" class="art" fill="{t['dim']}" xml:space="preserve">│   <tspan class="p2" fill="{t['accent_soft']}">╱╲</tspan>    ╭───────────╮        │  <tspan class="p1" fill="{t['accent']}">●</tspan> pen</text>
    <text x="486" y="136" class="art" fill="{t['dim']}" xml:space="preserve">│  <tspan class="p2" fill="{t['accent']}">╱  ╲───╯</tspan>  <tspan fill="{t['text_sub']}">annotate</tspan> │        │  <tspan fill="{t['faint']}">○</tspan> box</text>
    <text x="486" y="152" class="art" fill="{t['dim']}" xml:space="preserve">│      <tspan class="p3" fill="{t['accent_soft']}">╲____________╯</tspan> <tspan class="blink" fill="{t['accent']}">█</tspan>        │  <tspan fill="{t['faint']}">◇</tspan> note</text>
    <text x="486" y="168" class="art" fill="{t['ghost']}" xml:space="preserve">│  <tspan class="p1" fill="{t['faint']}">░░░░</tspan><tspan class="p2" fill="{t['muted']}">▒▒▒▒</tspan><tspan class="p3" fill="{t['accent']}">▓▓▓▓████</tspan>            │</text>
    <text x="486" y="184" class="art" fill="{t['faint']}" xml:space="preserve">└──────────────────────────────┘  native</text>
  </g>
</svg>
"""


def render_bento_card(theme_name: str, repo: dict, slot: int) -> str:
    t = THEMES[theme_name]
    lines = wrap_lines(get_description(repo), width=48, max_lines=2)
    line1 = esc(lines[0])
    line2 = esc(lines[1]) if len(lines) > 1 else ""
    lang = esc(repo.get("language") or "Repository")
    stars = repo.get("stargazers_count", 0)
    updated = esc(fmt_month_year(repo.get("pushed_at")))
    dot_color = t["lang_palette"][(slot - 1) % len(t["lang_palette"])]
    scene = "\n    ".join(ascii_scene_for_repo(repo, t))

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="442" height="220" viewBox="0 0 442 220" fill="none">
  <defs>
    <clipPath id="stageClip">
      <rect x="16" y="42" width="410" height="104" rx="9" />
    </clipPath>
    <linearGradient id="sweep" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="{t['accent']}" stop-opacity="0" />
      <stop offset="50%" stop-color="{t['accent']}" stop-opacity="{t['sweep_op']}" />
      <stop offset="100%" stop-color="{t['accent']}" stop-opacity="0" />
    </linearGradient>
  </defs>
  <style><![CDATA[
    .mono {{ font-family: {MONO_STACK}; }}
    .art {{ font-family: {MONO_STACK}; font-size: 10.5px; white-space: pre; }}
    .sweep {{ animation: sweepX 5.8s ease-in-out infinite; }}
    .p1 {{ animation: pulseA 3.0s ease-in-out infinite; }}
    .p2 {{ animation: pulseA 3.0s ease-in-out 0.65s infinite; }}
    .p3 {{ animation: pulseA 3.0s ease-in-out 1.3s infinite; }}
    .blink {{ animation: curBlink 1.1s step-end infinite; }}
    @keyframes sweepX {{ 0%, 100% {{ transform: translateX(-110px); }} 50% {{ transform: translateX(420px); }} }}
    @keyframes pulseA {{ 0%, 100% {{ opacity: 0.35; }} 50% {{ opacity: 1; }} }}
    @keyframes curBlink {{ 0%, 49% {{ opacity: 1; }} 50%, 100% {{ opacity: 0; }} }}
  ]]></style>
  <rect x="0.5" y="0.5" width="441" height="219" rx="14" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1" />
  <line x1="1" y1="32" x2="441" y2="32" stroke="{t['inner_border']}" stroke-width="1" />
  <circle cx="18" cy="16" r="3.2" fill="{t['accent']}" />
  <circle cx="30" cy="16" r="3.2" fill="{t['chrome_dot']}" />
  <circle cx="42" cy="16" r="3.2" fill="{t['chrome_dot']}" />
  <text x="58" y="20" class="mono" font-size="11" font-weight="600" fill="{t['text']}">{esc(repo['name'])}</text>
  <text x="424" y="20" text-anchor="end" class="mono" font-size="10.5" fill="{t['dim']}"><tspan fill="{t['accent']}">★</tspan> {stars}  ↗</text>

  <rect x="16" y="42" width="410" height="104" rx="9" fill="{t['stage']}" stroke="{t['inner_border']}" stroke-width="1" />
  <g clip-path="url(#stageClip)">
    <rect class="sweep" x="16" y="42" width="100" height="104" fill="url(#sweep)" />
    {scene}
  </g>

  <text x="18" y="168" class="mono" font-size="11" fill="{t['muted']}">{line1}</text>
  <text x="18" y="184" class="mono" font-size="11" fill="{t['dim']}">{line2}</text>

  <g class="mono" font-size="10.5">
    <circle cx="22" cy="204" r="3.4" fill="{dot_color}" />
    <text x="32" y="207.5" fill="{t['text_sub']}">{lang}</text>
    <text x="424" y="207.5" text-anchor="end" fill="{t['faint']}">{updated}</text>
  </g>
</svg>
"""


def render_stats(theme_name: str, stats: dict) -> str:
    t = THEMES[theme_name]
    latest_repo = esc(stats["latest_repo"])
    latest_date = esc(stats["latest_date"])
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="442" height="162" viewBox="0 0 442 162" fill="none">
  <style><![CDATA[
    .mono {{ font-family: {MONO_STACK}; }}
  ]]></style>
  <rect x="0.5" y="0.5" width="441" height="161" rx="14" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1" />
  <text x="22" y="28" class="mono" font-size="10.5" fill="{t['dim']}">stats</text>
  <text x="420" y="28" text-anchor="end" class="mono" font-size="10" fill="{t['faint']}">{latest_repo} · {latest_date}</text>

  <g class="mono">
    <rect x="22" y="42" width="192" height="48" rx="8" fill="{t['surface']}" stroke="{t['inner_border']}" stroke-width="1" />
    <text x="34" y="60" font-size="9.5" fill="{t['dim']}">stars</text>
    <text x="34" y="80" font-size="16" font-weight="700" fill="{t['text']}">{stats['total_stars']}</text>

    <rect x="228" y="42" width="192" height="48" rx="8" fill="{t['surface']}" stroke="{t['inner_border']}" stroke-width="1" />
    <text x="240" y="60" font-size="9.5" fill="{t['dim']}">repos</text>
    <text x="240" y="80" font-size="16" font-weight="700" fill="{t['text']}">{stats['public_repos']}</text>

    <rect x="22" y="98" width="192" height="48" rx="8" fill="{t['surface']}" stroke="{t['inner_border']}" stroke-width="1" />
    <text x="34" y="116" font-size="9.5" fill="{t['dim']}">followers</text>
    <text x="34" y="136" font-size="16" font-weight="700" fill="{t['text']}">{stats['followers']}</text>

    <rect x="228" y="98" width="192" height="48" rx="8" fill="{t['surface']}" stroke="{t['inner_border']}" stroke-width="1" />
    <text x="240" y="116" font-size="9.5" fill="{t['dim']}">since</text>
    <text x="240" y="136" font-size="16" font-weight="700" fill="{t['text']}">{esc(stats['since'])}</text>
  </g>
</svg>
"""


def render_langs(theme_name: str, lang_items: list[tuple[str, float]]) -> str:
    t = THEMES[theme_name]
    palette = t["lang_palette"]
    total_w = 398
    gap = 2
    n = len(lang_items)
    usable_w = total_w - gap * max(0, n - 1)

    bars = []
    x = 22.0
    for idx, (_, pct) in enumerate(lang_items):
        w = max(6.0, usable_w * (pct / 100.0))
        if idx == n - 1:
            w = max(4.0, (22 + total_w) - x)
        color = palette[idx % len(palette)]
        bars.append(f'    <rect x="{x:.1f}" y="44" width="{w:.1f}" height="8" fill="{color}" />')
        x += w + gap

    legend = []
    for idx, (name, pct) in enumerate(lang_items[:6]):
        col = idx % 2
        row = idx // 2
        cx = 28 if col == 0 else 234
        tx = 40 if col == 0 else 246
        px = 204 if col == 0 else 420
        cy = 78 + row * 30
        ty = cy + 4
        color = palette[idx % len(palette)]
        legend.append(
            f'    <circle cx="{cx}" cy="{cy}" r="3.6" fill="{color}" />\n'
            f'    <text x="{tx}" y="{ty}" fill="{t["text_sub"]}">{esc(name[:14])}</text>\n'
            f'    <text x="{px}" y="{ty}" text-anchor="end" fill="{t["dim"]}">{pct:.1f}%</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="442" height="162" viewBox="0 0 442 162" fill="none">
  <defs>
    <clipPath id="barClip">
      <rect x="22" y="44" width="398" height="8" rx="4" />
    </clipPath>
  </defs>
  <style><![CDATA[
    .mono {{ font-family: {MONO_STACK}; }}
  ]]></style>
  <rect x="0.5" y="0.5" width="441" height="161" rx="14" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1" />
  <text x="22" y="28" class="mono" font-size="10.5" fill="{t['dim']}">languages</text>

  <rect x="22" y="44" width="398" height="8" rx="4" fill="{t['bar_bg']}" />
  <g clip-path="url(#barClip)">
{chr(10).join(bars)}
  </g>

  <g class="mono" font-size="11">
{chr(10).join(legend)}
  </g>
</svg>
"""


def select_bento_projects(repos: list[dict]) -> tuple[dict, list[dict]]:
    candidates = [
        r for r in repos
        if not r.get("fork") and not r.get("archived") and r["name"].lower() not in EXCLUDED_FROM_BENTO
    ]
    if not candidates:
        candidates = [r for r in repos if not r.get("fork")]

    flagship = next((r for r in candidates if r["name"].lower() == PINNED_FLAGSHIP.lower()), None)
    if flagship is None:
        flagship = max(candidates, key=lambda r: (r.get("stargazers_count", 0), r.get("pushed_at", "")))

    remaining = [r for r in candidates if r["name"] != flagship["name"]]
    latest = max(remaining, key=lambda r: (r.get("created_at", ""), r.get("pushed_at", ""))) if remaining else None
    others = [r for r in remaining if latest is None or r["name"] != latest["name"]]
    others.sort(key=lambda r: (r.get("stargazers_count", 0), r.get("pushed_at", "")), reverse=True)

    grid: list[dict] = []
    if latest is not None:
        grid.append(latest)
    grid.extend(others[:3])
    return flagship, grid[:4]


def build_bento_markdown(flagship: dict, grid: list[dict]) -> str:
    def pic(prefix: str, alt: str, width: str) -> str:
        return (
            f'<picture>'
            f'<source media="(prefers-color-scheme: dark)" srcset="./assets/{prefix}-dark.svg" />'
            f'<source media="(prefers-color-scheme: light)" srcset="./assets/{prefix}-light.svg" />'
            f'<img alt="{esc(alt)}" src="./assets/{prefix}-dark.svg" width="{width}" />'
            f'</picture>'
        )

    lines = [
        '<p align="center">',
        f'  <a href="{flagship["html_url"]}">{pic("project-featured", flagship["name"], "100%")}</a>',
        '</p>',
    ]
    for row_start in (0, 2):
        row = grid[row_start : row_start + 2]
        if not row:
            continue
        lines.append('<p align="center">')
        lines.extend(
            f'  <a href="{repo["html_url"]}">{pic(f"project-{idx}", repo["name"], "49.2%")}</a>'
            for idx, repo in enumerate(row, start=row_start + 1)
        )
        lines.append('</p>')
    return "\n".join(lines)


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
        desc = (get_description(r) or "—").replace("|", "\\|")
        if len(desc) > 84:
            desc = desc[:83].rstrip() + "…"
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
        "latest_date": (latest_repo_obj.get("pushed_at") or "")[:10] or dt.date.today().isoformat(),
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

    flagship, grid = select_bento_projects(repos)

    for theme_name in ("dark", "light"):
        (ASSETS / f"hero-{theme_name}.svg").write_text(render_hero(theme_name, stats), encoding="utf-8")
        (ASSETS / f"stats-{theme_name}.svg").write_text(render_stats(theme_name, stats), encoding="utf-8")
        (ASSETS / f"langs-{theme_name}.svg").write_text(render_langs(theme_name, top_langs), encoding="utf-8")
        (ASSETS / f"project-featured-{theme_name}.svg").write_text(
            render_featured_card(theme_name, flagship), encoding="utf-8"
        )
        for idx, repo in enumerate(grid, start=1):
            (ASSETS / f"project-{idx}-{theme_name}.svg").write_text(
                render_bento_card(theme_name, repo, slot=idx),
                encoding="utf-8",
            )

    if README.exists():
        md = README.read_text(encoding="utf-8")
        md = replace_section(md, "BENTO", build_bento_markdown(flagship, grid))
        md = replace_section(md, "ARCHIVE", build_archive_markdown(repos))
        README.write_text(md, encoding="utf-8")


if __name__ == "__main__":
    main()
