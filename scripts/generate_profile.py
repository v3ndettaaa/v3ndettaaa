#!/usr/bin/env python3
"""Generate dark/light AMOLED Vendetta SVG dashboard & update README.md."""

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

CURATED_DESCRIPTIONS = {
    "HaveAll": "A connectivity toolkit with a Telegram bot and an Android client — built for fast, reliable access.",
    "GetRidOfThem": "A quieter Twitter / X timeline. Lightweight browser extension that filters unwanted posts cleanly.",
    "Konkur-Helper": "Android study planner with calendars, daily tasks, and structured exam tracking built in Kotlin.",
}

THEMES = {
    "dark": {
        "bg": "#000000",
        "surface": "#09090B",
        "border": "#1F1F26",
        "inner_border": "#18181B",
        "pill_bg": "#1F0810",
        "pill_border": "#881337",
        "pill_text": "#FB7185",
        "accent": "#E11D48",
        "accent_soft": "#FB7185",
        "text": "#FAFAFA",
        "text_sub": "#D4D4D8",
        "muted": "#A1A1AA",
        "dim": "#71717A",
        "faint": "#52525B",
        "dot": "#FFFFFF",
        "dot_op": "0.075",
        "trace_rail": "#1E1E24",
        "ring_outer": "#27272A",
        "ring_inner": "#3F3F46",
        "bar_bg": "#18181B",
        "lang_palette": ["#E11D48", "#F4F4F5", "#A1A1AA", "#71717A", "#52525B", "#3F3F46"],
        "mask_stroke": "none",
        "mask_stroke_w": "0",
        "mask_halo": True,
        "vignette": True,
        "aura_mid": "#9F1239",
        "aura_op0": "0.48",
        "aura_op1": "0.20",
        "scan_op": "0.10",
        "shadow_color": "#000000",
        "shadow_op": "0.88",
        "cheek_op": "0.46",
        "ember_sec": "#FFFFFF",
        "ember_sec_op": "0.7",
        "mask_c1": "#E4E4E7",
        "mask_c2": "#A1A1AA",
    },
    "light": {
        "bg": "#FAFAFA",
        "surface": "#FFFFFF",
        "border": "#E4E4E7",
        "inner_border": "#E4E4E7",
        "pill_bg": "#FFF1F2",
        "pill_border": "#FECDD3",
        "pill_text": "#BE123C",
        "accent": "#BE123C",
        "accent_soft": "#E11D48",
        "text": "#09090B",
        "text_sub": "#27272A",
        "muted": "#52525B",
        "dim": "#71717A",
        "faint": "#71717A",
        "dot": "#09090B",
        "dot_op": "0.08",
        "trace_rail": "#E4E4E7",
        "ring_outer": "#D4D4D8",
        "ring_inner": "#A1A1AA",
        "bar_bg": "#E4E4E7",
        "lang_palette": ["#BE123C", "#18181B", "#52525B", "#71717A", "#A1A1AA", "#D4D4D8"],
        "mask_stroke": "#18181B",
        "mask_stroke_w": "1.7",
        "mask_halo": False,
        "vignette": False,
        "aura_mid": "#FDA4AF",
        "aura_op0": "0.22",
        "aura_op1": "0.14",
        "scan_op": "0.07",
        "shadow_color": "#09090B",
        "shadow_op": "0.18",
        "cheek_op": "0.34",
        "ember_sec": "#18181B",
        "ember_sec_op": "0.45",
        "mask_c1": "#F4F4F5",
        "mask_c2": "#D4D4D8",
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
        return ["Explore source code and documentation on GitHub."]
    lines = textwrap.wrap(clean, width=width)
    if len(lines) > max_lines:
        trimmed = lines[max_lines - 1]
        if len(trimmed) > width - 1:
            trimmed = trimmed[: width - 1].rstrip(" .,;:-")
        lines = lines[: max_lines - 1] + [trimmed + "…"]
    return lines


def get_description(repo: dict) -> str:
    name = repo["name"]
    if name in CURATED_DESCRIPTIONS:
        return CURATED_DESCRIPTIONS[name]
    desc = (repo.get("description") or "").strip()
    return desc if desc else "Open-source project — explore source code and releases on GitHub."


def render_hero(theme_name: str, stats: dict) -> str:
    t = THEMES[theme_name]
    synced = stats["synced_date"]
    stars = stats["total_stars"]
    repos = stats["public_repos"]

    vignette_def = (
        """    <radialGradient id="vignette" cx="50%" cy="50%" r="58%">
      <stop offset="0%" stop-color="#000000" stop-opacity="0" />
      <stop offset="100%" stop-color="#000000" stop-opacity="0.78" />
    </radialGradient>"""
        if t["vignette"]
        else ""
    )
    vignette_rect = '<rect x="0" y="0" width="900" height="300" fill="url(#vignette)" />' if t["vignette"] else ""
    glow_filter = (
        """    <filter id="softGlow" x="-50%" y="-50%" width="200%" height="200%">
      <feGaussianBlur stdDeviation="2.2" result="blur" />
      <feMerge>
        <feMergeNode in="blur" />
        <feMergeNode in="SourceGraphic" />
      </feMerge>
    </filter>"""
        if t["mask_halo"]
        else ""
    )
    trace_filter_attr = ' filter="url(#softGlow)"' if t["mask_halo"] else ""
    halo_path = (
        '<path d="M 0,-91 C 35,-91 61,-69 63,-32 C 65,-6 59,21 47,45 C 35,69 17,85 0,93 C -17,85 -35,69 -47,45 C -59,21 -65,-6 -63,-32 C -61,-69 -35,-91 0,-91 Z" fill="none" stroke="#E11D48" stroke-width="1.6" stroke-opacity="0.45" />'
        if t["mask_halo"]
        else ""
    )
    extra_shadow = (
        '<feDropShadow dx="0" dy="0" stdDeviation="6" flood-color="#E11D48" flood-opacity="0.22" />'
        if t["mask_halo"]
        else ""
    )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="900" height="300" viewBox="0 0 900 300" fill="none">
  <defs>
    <clipPath id="cardClip">
      <rect x="0.5" y="0.5" width="899" height="299" rx="16" />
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
    <radialGradient id="maskPorcelain" cx="50%" cy="38%" r="64%">
      <stop offset="0%" stop-color="#FFFFFF" />
      <stop offset="70%" stop-color="{t['mask_c1']}" />
      <stop offset="100%" stop-color="{t['mask_c2']}" />
    </radialGradient>
    <radialGradient id="cheekBlush" cx="50%" cy="50%" r="50%">
      <stop offset="0%" stop-color="#E11D48" stop-opacity="{t['cheek_op']}" />
      <stop offset="100%" stop-color="#E11D48" stop-opacity="0" />
    </radialGradient>
    <filter id="maskShadow" x="-25%" y="-25%" width="150%" height="150%">
      <feDropShadow dx="0" dy="8" stdDeviation="13" flood-color="{t['shadow_color']}" flood-opacity="{t['shadow_op']}" />
      {extra_shadow}
    </filter>
{glow_filter}
  </defs>

  <style><![CDATA[
    .sans {{ font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif; }}
    .mono {{ font-family: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; }}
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
    .status-dot {{ animation: blinkDot 2.2s ease-in-out infinite; }}
    @keyframes auraPulse {{ 0%, 100% {{ transform: scale(0.92); opacity: 0.72; }} 50% {{ transform: scale(1.10); opacity: 1; }} }}
    @keyframes spinCW {{ from {{ transform: rotate(0deg); }} to {{ transform: rotate(360deg); }} }}
    @keyframes spinCCW {{ from {{ transform: rotate(360deg); }} to {{ transform: rotate(0deg); }} }}
    @keyframes rippleOut {{ 0% {{ transform: scale(0.74); opacity: 0.45; }} 100% {{ transform: scale(1.38); opacity: 0; }} }}
    @keyframes flowA {{ from {{ stroke-dashoffset: 402; }} to {{ stroke-dashoffset: 0; }} }}
    @keyframes flowB {{ from {{ stroke-dashoffset: 0; }} to {{ stroke-dashoffset: 388; }} }}
    @keyframes scanMove {{ 0%, 100% {{ transform: translateY(-48px); opacity: 0.3; }} 50% {{ transform: translateY(310px); opacity: 0.9; }} }}
    @keyframes riseEmber {{ 0% {{ transform: translateY(58px); opacity: 0; }} 25% {{ opacity: 0.85; }} 75% {{ opacity: 0.55; }} 100% {{ transform: translateY(-84px); opacity: 0; }} }}
    @keyframes floatMask {{ 0%, 100% {{ transform: translateY(0px); }} 50% {{ transform: translateY(-3.5px); }} }}
    @keyframes blinkDot {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.3; }} }}
  ]]></style>

  <rect x="0.5" y="0.5" width="899" height="299" rx="16" fill="{t['bg']}" />

  <g clip-path="url(#cardClip)">
    <rect x="0" y="0" width="900" height="300" fill="url(#dotGrid)" />
    {vignette_rect}

    <g id="bg-motion">
      <circle class="aura" cx="450" cy="150" r="158" fill="url(#crimsonAura)" />

      <g stroke="{t['trace_rail']}" stroke-width="1">
        <path d="M 0 82 L 220 82 L 258 120 L 380 120" />
        <path d="M 0 150 L 350 150" />
        <path d="M 0 218 L 220 218 L 258 180 L 380 180" />
        <path d="M 900 82 L 680 82 L 642 120 L 520 120" />
        <path d="M 900 150 L 550 150" />
        <path d="M 900 218 L 680 218 L 642 180 L 520 180" />
      </g>

      <g stroke-linecap="round"{trace_filter_attr}>
        <path class="trace-a" d="M 0 82 L 220 82 L 258 120 L 380 120" stroke="{t['accent']}" stroke-width="1.5" />
        <path class="trace-b" d="M 0 150 L 350 150" stroke="{t['accent_soft']}" stroke-width="1.2" stroke-opacity="0.65" />
        <path class="trace-c" d="M 0 218 L 220 218 L 258 180 L 380 180" stroke="{t['accent']}" stroke-width="1.5" />
        <path class="trace-a" d="M 900 82 L 680 82 L 642 120 L 520 120" stroke="{t['accent']}" stroke-width="1.5" />
        <path class="trace-b" d="M 900 150 L 550 150" stroke="{t['accent_soft']}" stroke-width="1.2" stroke-opacity="0.65" />
        <path class="trace-c" d="M 900 218 L 680 218 L 642 180 L 520 180" stroke="{t['accent']}" stroke-width="1.5" />
      </g>

      <circle class="ripple-1" cx="450" cy="150" r="102" stroke="{t['accent']}" stroke-width="1" stroke-opacity="0.4" />
      <circle class="ripple-2" cx="450" cy="150" r="102" stroke="{t['accent_soft']}" stroke-width="0.9" stroke-opacity="0.32" />

      <circle class="ring-cw" cx="450" cy="150" r="122" stroke="{t['ring_outer']}" stroke-width="1" stroke-dasharray="3 9" />
      <circle class="ring-ccw" cx="450" cy="150" r="106" stroke="{t['accent']}" stroke-width="1.4" stroke-opacity="0.56" stroke-dasharray="42 54 14 68 28 60" stroke-linecap="round" />
      <circle class="ring-cw" cx="450" cy="150" r="90" stroke="{t['ring_inner']}" stroke-width="0.8" stroke-dasharray="16 24" />

      <g>
        <circle class="ember e1" cx="378" cy="172" r="1.6" fill="{t['accent_soft']}" />
        <circle class="ember e2" cx="404" cy="196" r="1.2" fill="{t['ember_sec']}" fill-opacity="{t['ember_sec_op']}" />
        <circle class="ember e3" cx="426" cy="162" r="1.8" fill="{t['accent']}" />
        <circle class="ember e4" cx="476" cy="186" r="1.5" fill="{t['accent_soft']}" />
        <circle class="ember e5" cx="502" cy="168" r="1.3" fill="{t['ember_sec']}" fill-opacity="{t['ember_sec_op']}" />
        <circle class="ember e6" cx="524" cy="192" r="1.7" fill="{t['accent']}" />
        <rect class="ember e7" x="392" y="160" width="1.2" height="14" rx="0.6" fill="{t['accent']}" fill-opacity="0.5" />
        <rect class="ember e8" x="510" y="156" width="1.2" height="16" rx="0.6" fill="{t['accent_soft']}" fill-opacity="0.45" />
      </g>

      <rect class="scan-beam" x="0" y="0" width="900" height="44" fill="url(#scanGrad)" />
    </g>

    <g class="mask-float" filter="url(#maskShadow)">
      <g transform="translate(450, 150) scale(1.03)">
        {halo_path}
        <path d="M 0,-90 C 34,-90 60,-68 62,-32 C 64,-6 58,20 46,44 C 34,68 17,84 0,92 C -17,84 -34,68 -46,44 C -58,20 -64,-6 -62,-32 C -60,-68 -34,-90 0,-90 Z" fill="url(#maskPorcelain)" stroke="{t['mask_stroke']}" stroke-width="{t['mask_stroke_w']}" />
        <path d="M -56,-34 C -54,-62 -32,-83 0,-84 C -24,-78 -44,-58 -48,-30 C -50,-8 -46,16 -36,38 C -26,58 -13,74 0,83 C -16,75 -31,60 -42,39 C -53,18 -58,-8 -56,-34 Z" fill="#000000" fill-opacity="0.08" />
        <path d="M 56,-34 C 54,-62 32,-83 0,-84 C 24,-78 44,-58 48,-30 C 50,-8 46,16 36,38 C 26,58 13,74 0,83 C 16,75 31,60 42,39 C 53,18 58,-8 56,-34 Z" fill="#000000" fill-opacity="0.08" />
        <ellipse cx="-34" cy="9" rx="14" ry="8.5" fill="url(#cheekBlush)" />
        <ellipse cx="34" cy="9" rx="14" ry="8.5" fill="url(#cheekBlush)" />
        <path d="M -8,-28 C -20,-37 -39,-38 -51,-24 C -39,-31 -22,-29 -9,-22 Z" fill="#09090B" />
        <path d="M 8,-28 C 20,-37 39,-38 51,-24 C 39,-31 22,-29 9,-22 Z" fill="#09090B" />
        <path d="M -45,-14 C -36,-22 -20,-21 -11,-12 C -21,-7 -36,-7 -45,-14 Z" fill="#09090B" />
        <path d="M 45,-14 C 36,-22 20,-21 11,-12 C 21,-7 36,-7 45,-14 Z" fill="#09090B" />
        <g stroke="#27272A" stroke-width="1.25" stroke-linecap="round" fill="none" stroke-opacity="0.65">
          <path d="M -46,-17 C -36,-26 -19,-25 -10,-15" />
          <path d="M 46,-17 C 36,-26 19,-25 10,-15" />
          <path d="M -42,-8 C -33,-4 -21,-4 -14,-7" />
          <path d="M 42,-8 C 33,-4 21,-4 14,-7" />
          <path d="M -23,5 C -33,11 -41,21 -43,31" />
          <path d="M 23,5 C 33,11 41,21 43,31" />
        </g>
        <g stroke="#3F3F46" stroke-width="1.3" stroke-linecap="round" fill="none" stroke-opacity="0.58">
          <path d="M -6,-15 C -5,-2 -7,6 -11,11 C -7,14 -3,15 0,15" />
          <path d="M 6,-15 C 5,-2 7,6 11,11 C 7,14 3,15 0,15" />
        </g>
        <path d="M -9,11 C -6,13.5 -3.5,12.5 -2.5,11" stroke="#18181B" stroke-width="1.3" stroke-linecap="round" fill="none" />
        <path d="M 9,11 C 6,13.5 3.5,12.5 2.5,11" stroke="#18181B" stroke-width="1.3" stroke-linecap="round" fill="none" />
        <path d="M -1,22 C -10,19 -24,25 -37,27.5 C -44,28.5 -50,24 -51,16 C -47,20.5 -41,22 -34,21 C -21,18 -10,15 -1,19 Z" fill="#09090B" />
        <path d="M 1,22 C 10,19 24,25 37,27.5 C 44,28.5 50,24 51,16 C 47,20.5 41,22 34,21 C 21,18 10,15 1,19 Z" fill="#09090B" />
        <path d="M -39,31 C -22,47 22,47 39,31 C 22,42.5 -22,42.5 -39,31 Z" fill="#09090B" />
        <path d="M -13,46 C -4,49.5 4,49.5 13,46" stroke="#27272A" stroke-width="1.2" stroke-linecap="round" fill="none" stroke-opacity="0.65" />
        <path d="M -3,50 L 3,50 L 0,58 Z" fill="#09090B" />
        <path d="M -11,60 C -5,63 5,63 11,60 L 6.5,79 L 0,92 L -6.5,79 Z" fill="#09090B" />
      </g>
    </g>

    <g>
      <circle class="status-dot" cx="40" cy="36" r="3.5" fill="{t['accent']}" />
      <text x="52" y="40" class="mono" font-size="10.5" fill="{t['muted']}" letter-spacing="1.4">ONLINE // BUILDING IN THE OPEN</text>

      <text x="36" y="132" class="sans" font-size="33" font-weight="800" fill="{t['text']}" letter-spacing="2.2">V3NDETTAAA</text>
      <rect x="36" y="146" width="44" height="2.5" rx="1.25" fill="{t['accent']}" />

      <text x="36" y="175" class="mono" font-size="12.5" font-weight="500" fill="{t['text_sub']}" letter-spacing="0.4">Backend · Systems · CyberSec</text>
      <text x="36" y="197" class="sans" font-size="12.5" fill="{t['dim']}">Small tools. Real-world problems.</text>

      <text x="36" y="266" class="mono" font-size="10" fill="{t['faint']}" letter-spacing="1.2">ARCH LINUX · HYPRLAND · OPEN SOURCE</text>
    </g>

    <g text-anchor="end">
      <text x="864" y="40" class="mono" font-size="10.5" fill="{t['dim']}" letter-spacing="1.2">SYNCED · {esc(synced)}</text>

      <text x="864" y="114" class="mono" font-size="11" fill="{t['muted']}" letter-spacing="1"><tspan fill="{t['accent']}" font-weight="700">01 </tspan>OFFLINE-FIRST APPS</text>
      <text x="864" y="138" class="mono" font-size="11" fill="{t['muted']}" letter-spacing="1"><tspan fill="{t['accent']}" font-weight="700">02 </tspan>NETWORK &amp; PRIVACY</text>
      <text x="864" y="162" class="mono" font-size="11" fill="{t['muted']}" letter-spacing="1"><tspan fill="{t['accent']}" font-weight="700">03 </tspan>DESKTOP &amp; ANDROID</text>

      <rect x="692" y="182" width="172" height="26" rx="6" fill="{t['surface']}" stroke="{t['border']}" stroke-width="1" />
      <text x="778" y="199" text-anchor="middle" class="mono" font-size="10.5" fill="{t['text_sub']}" letter-spacing="0.6"><tspan fill="{t['accent']}">★</tspan> {stars} STARS · {repos} REPOS</text>

      <text x="864" y="266" class="mono" font-size="10" fill="{t['faint']}" letter-spacing="1.5">"IDEAS ARE BULLETPROOF."</text>
    </g>
  </g>

  <rect x="0.5" y="0.5" width="899" height="299" rx="16" stroke="{t['border']}" stroke-width="1" />
</svg>
"""


def render_stats(theme_name: str, stats: dict) -> str:
    t = THEMES[theme_name]
    latest_repo = esc(stats["latest_repo"])
    latest_date = esc(stats["latest_date"])
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="442" height="176" viewBox="0 0 442 176" fill="none">
  <style><![CDATA[
    .sans {{ font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif; }}
    .mono {{ font-family: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; }}
    .pulse {{ animation: blink 2.4s ease-in-out infinite; }}
    @keyframes blink {{ 0%, 100% {{ opacity: 1; }} 50% {{ opacity: 0.35; }} }}
  ]]></style>
  <rect x="0.5" y="0.5" width="441" height="175" rx="14" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1" />
  <text x="24" y="32" class="mono" font-size="10.5" font-weight="600" fill="{t['accent']}" letter-spacing="1.4">TELEMETRY // LIVE</text>
  <circle class="pulse" cx="414" cy="28" r="3.5" fill="{t['accent']}" />

  <g>
    <rect x="24" y="48" width="190" height="44" rx="8" fill="{t['surface']}" stroke="{t['inner_border']}" stroke-width="1" />
    <text x="36" y="66" class="mono" font-size="9.5" fill="{t['dim']}" letter-spacing="0.8">TOTAL STARS</text>
    <text x="36" y="84" class="sans" font-size="16" font-weight="700" fill="{t['text']}">{stats['total_stars']}</text>

    <rect x="228" y="48" width="190" height="44" rx="8" fill="{t['surface']}" stroke="{t['inner_border']}" stroke-width="1" />
    <text x="240" y="66" class="mono" font-size="9.5" fill="{t['dim']}" letter-spacing="0.8">PUBLIC REPOS</text>
    <text x="240" y="84" class="sans" font-size="16" font-weight="700" fill="{t['text']}">{stats['public_repos']}</text>

    <rect x="24" y="100" width="190" height="44" rx="8" fill="{t['surface']}" stroke="{t['inner_border']}" stroke-width="1" />
    <text x="36" y="118" class="mono" font-size="9.5" fill="{t['dim']}" letter-spacing="0.8">FOLLOWERS</text>
    <text x="36" y="136" class="sans" font-size="16" font-weight="700" fill="{t['text']}">{stats['followers']}</text>

    <rect x="228" y="100" width="190" height="44" rx="8" fill="{t['surface']}" stroke="{t['inner_border']}" stroke-width="1" />
    <text x="240" y="118" class="mono" font-size="9.5" fill="{t['dim']}" letter-spacing="0.8">ACTIVE SINCE</text>
    <text x="240" y="136" class="sans" font-size="16" font-weight="700" fill="{t['text']}">{esc(stats['since'])}</text>
  </g>

  <text x="24" y="162" class="mono" font-size="10" fill="{t['dim']}">LATEST PUSH <tspan fill="{t['text_sub']}">{latest_repo}</tspan> · {latest_date}</text>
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
        bars.append(f'    <rect x="{x:.1f}" y="48" width="{w:.1f}" height="10" fill="{color}" />')
        x += w + gap

    legend = []
    for idx, (name, pct) in enumerate(lang_items[:6]):
        col = idx % 2
        row = idx // 2
        cx = 30 if col == 0 else 234
        tx = 42 if col == 0 else 246
        px = 204 if col == 0 else 418
        cy = 84 + row * 28
        ty = cy + 4
        color = palette[idx % len(palette)]
        legend.append(
            f'    <circle cx="{cx}" cy="{cy}" r="4" fill="{color}" />\n'
            f'    <text x="{tx}" y="{ty}" fill="{t["text_sub"]}">{esc(name[:14])}</text>\n'
            f'    <text x="{px}" y="{ty}" text-anchor="end" fill="{t["dim"]}">{pct:.1f}%</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="442" height="176" viewBox="0 0 442 176" fill="none">
  <defs>
    <clipPath id="barClip">
      <rect x="24" y="48" width="394" height="10" rx="5" />
    </clipPath>
  </defs>
  <style><![CDATA[
    .sans {{ font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif; }}
    .mono {{ font-family: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; }}
  ]]></style>
  <rect x="0.5" y="0.5" width="441" height="175" rx="14" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1" />
  <text x="24" y="32" class="mono" font-size="10.5" font-weight="600" fill="{t['accent']}" letter-spacing="1.4">LANGUAGES // PUBLIC</text>
  <text x="418" y="32" text-anchor="end" class="mono" font-size="10" fill="{t['faint']}">AUTO-SYNCED</text>

  <rect x="24" y="48" width="394" height="10" rx="5" fill="{t['bar_bg']}" />
  <g clip-path="url(#barClip)">
{chr(10).join(bars)}
  </g>

  <g class="mono" font-size="11">
{chr(10).join(legend)}
  </g>

  <text x="24" y="164" class="mono" font-size="9.5" fill="{t['faint']}">WEIGHTED BY CODEBASE BYTES</text>
</svg>
"""


def render_featured_card(theme_name: str, repo: dict) -> str:
    t = THEMES[theme_name]
    lines = wrap_lines(get_description(repo), width=92, max_lines=2)
    line1 = esc(lines[0])
    line2 = esc(lines[1]) if len(lines) > 1 else ""
    lang = esc(repo.get("language") or "Repository")
    stars = repo.get("stargazers_count", 0)
    updated = esc(fmt_month_year(repo.get("pushed_at")))

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="900" height="136" viewBox="0 0 900 136" fill="none">
  <style><![CDATA[
    .sans {{ font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif; }}
    .mono {{ font-family: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; }}
  ]]></style>
  <rect x="0.5" y="0.5" width="899" height="135" rx="14" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1" />
  <rect x="0.5" y="20" width="3" height="96" rx="1.5" fill="{t['accent']}" />

  <text x="28" y="34" class="mono" font-size="10" font-weight="600" fill="{t['accent']}" letter-spacing="1.4">FLAGSHIP // FEATURED REPOSITORY</text>
  <text x="872" y="34" text-anchor="end" class="mono" font-size="14" fill="{t['dim']}">↗</text>

  <text x="28" y="64" class="sans" font-size="22" font-weight="700" fill="{t['text']}">{esc(repo['name'])}</text>
  <text x="28" y="88" class="sans" font-size="13" fill="{t['muted']}">{line1}</text>
  <text x="28" y="106" class="sans" font-size="13" fill="{t['muted']}">{line2}</text>

  <g class="mono" font-size="11">
    <circle cx="678" cy="112" r="4" fill="{t['accent']}" />
    <text x="688" y="116" fill="{t['text_sub']}">{lang}</text>
    <text x="794" y="116" fill="{t['text_sub']}"><tspan fill="{t['accent']}">★</tspan> {stars}</text>
    <text x="872" y="116" text-anchor="end" fill="{t['faint']}">{updated}</text>
  </g>
</svg>
"""


def render_bento_card(theme_name: str, repo: dict, slot: int, is_latest: bool = False) -> str:
    t = THEMES[theme_name]
    lines = wrap_lines(get_description(repo), width=52, max_lines=2)
    line1 = esc(lines[0])
    line2 = esc(lines[1]) if len(lines) > 1 else ""
    lang = esc(repo.get("language") or "Repository")
    stars = repo.get("stargazers_count", 0)
    updated = esc(fmt_month_year(repo.get("pushed_at")))
    dot_color = t["lang_palette"][(slot - 1) % len(t["lang_palette"])]

    if is_latest:
        badge = (
            f'  <rect x="24" y="20" width="60" height="20" rx="5" fill="{t["pill_bg"]}" stroke="{t["pill_border"]}" stroke-width="1" />\n'
            f'  <text x="54" y="33.5" text-anchor="middle" class="mono" font-size="9.5" font-weight="600" fill="{t["pill_text"]}" letter-spacing="1">LATEST</text>'
        )
    else:
        badge = f'  <text x="24" y="33" class="mono" font-size="9.5" font-weight="600" fill="{t["dim"]}" letter-spacing="1.2">0{slot} // REPOSITORY</text>'

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="442" height="154" viewBox="0 0 442 154" fill="none">
  <style><![CDATA[
    .sans {{ font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Helvetica, Arial, sans-serif; }}
    .mono {{ font-family: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace; }}
  ]]></style>
  <rect x="0.5" y="0.5" width="441" height="153" rx="14" fill="{t['bg']}" stroke="{t['border']}" stroke-width="1" />

{badge}
  <text x="418" y="34" text-anchor="end" class="mono" font-size="13" fill="{t['dim']}">↗</text>

  <text x="24" y="64" class="sans" font-size="18" font-weight="700" fill="{t['text']}">{esc(repo['name'])}</text>
  <text x="24" y="88" class="sans" font-size="12.5" fill="{t['muted']}">{line1}</text>
  <text x="24" y="106" class="sans" font-size="12.5" fill="{t['muted']}">{line2}</text>

  <g class="mono" font-size="11">
    <circle cx="29" cy="132" r="3.8" fill="{dot_color}" />
    <text x="40" y="136" fill="{t['text_sub']}">{lang}</text>
    <text x="338" y="136" text-anchor="end" fill="{t['text_sub']}"><tspan fill="{t['accent']}">★</tspan> {stars}</text>
    <text x="418" y="136" text-anchor="end" fill="{t['faint']}">{updated}</text>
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
        row_links = []
        for idx, repo in enumerate(row, start=row_start + 1):
            row_links.append(f'  <a href="{repo["html_url"]}">{pic(f"project-{idx}", repo["name"], "49.2%")}</a>')
        lines.append("\n".join(row_links))
        lines.append('</p>')

    return "\n".join(lines)


def build_archive_markdown(repos: list[dict]) -> str:
    visible = [
        r for r in repos
        if not r.get("fork") and r["name"].lower() != USERNAME.lower()
    ]
    visible.sort(key=lambda r: (r.get("pushed_at") or ""), reverse=True)

    rows = [
        "| Repository | Description | Language | Stars | Updated |",
        "| :--- | :--- | :--- | :---: | :---: |",
    ]
    for r in visible:
        desc = get_description(r).replace("|", "\\|")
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
        "synced_date": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d"),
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
                render_bento_card(theme_name, repo, slot=idx, is_latest=(idx == 1)),
                encoding="utf-8",
            )

    if README.exists():
        md = README.read_text(encoding="utf-8")
        md = replace_section(md, "BENTO", build_bento_markdown(flagship, grid))
        md = replace_section(md, "ARCHIVE", build_archive_markdown(repos))
        README.write_text(md, encoding="utf-8")


if __name__ == "__main__":
    main()
