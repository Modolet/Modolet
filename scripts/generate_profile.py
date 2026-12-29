#!/usr/bin/env python3
"""Generate Touhou Flandre Scarlet themed trilingual animated SVGs for Modolet's GitHub Profile."""

from __future__ import annotations

import base64
import datetime as dt
import html
import json
import math
import os
import urllib.request
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
USERNAME = os.environ.get("GITHUB_USERNAME", "Modolet")
TOKEN = os.environ.get("GITHUB_TOKEN", "")

# Flandre Scarlet 7-Crystal Wing Palette
CRYSTALS = [
    "#ff3b5c",  # 1. Ruby Red
    "#ff8c42",  # 2. Amber Orange
    "#ffd93d",  # 3. Sun Gold
    "#4ade80",  # 4. Emerald Green
    "#38bdf8",  # 5. Sky Cyan
    "#6366f1",  # 6. Sapphire Blue
    "#c084fc",  # 7. Amethyst Purple
]

FONT_SANS = (
    '"Inter", "PingFang SC", "Noto Sans SC", "Hiragino Sans", "Microsoft YaHei", '
    '-apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif'
)
FONT_MONO = (
    '"JetBrains Mono", "Fira Code", "Cascadia Code", ui-monospace, '
    'SFMono-Regular, Menlo, Consolas, monospace'
)

SPELL_QUOTES = [
    (
        '禁忌「レーヴァテイン」 · Taboo "Laevateinn"',
        "きゅっとしてドカーン — Ignite the blade; reduce every anomaly to ash.",
    ),
    (
        '禁忌「フォーオブアカインド」 · Taboo "Four of a Kind"',
        "一起来玩吧？— Why play alone when four shadows can shatter the sky?",
    ),
    (
        'Q.E.D.「495年の波紋」 · Ripples of 495 Years',
        "此即真理，无可逃逸 — Four hundred ninety-five years of chaos, proven.",
    ),
    (
        '秘弾「そして誰もいなくなるか？」 · And Then Will There Be None?',
        "之后就一个人都没有了吗？— Silence falls after the final purge.",
    ),
    (
        '禁弾「スターボウブレイク」 · Starbow Break',
        "星弧破碎 — Seven-colored shards tearing across the dark frame.",
    ),
    (
        '禁弾「カタディオプトリック」 · Catadioptric',
        "折反射 — Reflect every trace, dissect every hidden layer.",
    ),
    (
        '禁忌「カゴメカゴメ」 · Kagome, Kagome',
        "笼中鸟 — Seal the world inside deterministic Nix flakes.",
    ),
    (
        '禁忌「恋の迷路」 · Maze of Love',
        "恋之迷宫 — No binary labyrinth stays sealed forever.",
    ),
]

FALLBACK_LANGS = [
    ("Rust", 54.2),
    ("C++", 23.1),
    ("C", 9.2),
    ("Python", 5.5),
    ("QML", 4.4),
    ("Nix", 2.0),
    ("Java", 1.6),
]
FALLBACK_RECENT = [
    ("xxvim", "Nix", "2026-12-29"),
    ("nix-packages", "Nix", "2026-12-29"),
    ("dms-quota", "QML", "2026-12-23"),
]

IGNORED_LANGS = {"Makefile", "Shell", "Dockerfile", "HTML", "CSS", "SCSS"}


def gh_get(path: str):
    url = f"https://api.github.com/{path}"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"{USERNAME}-profile-generator",
    }
    if TOKEN:
        headers["Authorization"] = f"Bearer {TOKEN}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_live_data():
    try:
        repos = gh_get(f"users/{USERNAME}/repos?type=owner&per_page=100&sort=pushed")
        public_own = [
            r
            for r in repos
            if not r.get("fork")
            and not r.get("archived")
            and not r.get("private")
            and r.get("name", "").lower() != USERNAME.lower()
        ]
        lang_bytes: Counter[str] = Counter()
        for r in public_own:
            try:
                langs = gh_get(f"repos/{r['full_name']}/languages")
                for k, v in langs.items():
                    if k not in IGNORED_LANGS:
                        lang_bytes[k] += v
            except Exception:
                pass

        total = sum(lang_bytes.values())
        if total > 0:
            top7 = lang_bytes.most_common(7)
            top_sum = sum(v for _, v in top7)
            langs_pct = [(k, round(v / top_sum * 100, 1)) for k, v in top7]
        else:
            langs_pct = FALLBACK_LANGS

        recent = []
        for r in sorted(public_own, key=lambda x: x.get("pushed_at") or "", reverse=True)[:3]:
            recent.append(
                (
                    r["name"],
                    r.get("language") or "Code",
                    (r.get("pushed_at") or "")[:10],
                )
            )
        if not recent:
            recent = FALLBACK_RECENT

        return langs_pct, recent
    except Exception as exc:
        print(f"[warn] GitHub API fallback ({exc})")
        return FALLBACK_LANGS, FALLBACK_RECENT


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def build_banner_svg() -> str:
    bg_path = ASSETS / "flandre-bg.jpg"
    b64 = base64.b64encode(bg_path.read_bytes()).decode("ascii")

    # Floating 7-color crystal shards orbiting the magic circle
    crystal_specs = [
        (468, 72, 0.95, CRYSTALS[0], "0s", "5.2s"),
        (528, 122, 0.72, CRYSTALS[1], "0.8s", "4.8s"),
        (442, 165, 0.62, CRYSTALS[2], "1.5s", "5.6s"),
        (648, 86, 0.78, CRYSTALS[3], "0.4s", "4.5s"),
        (692, 342, 0.85, CRYSTALS[4], "1.1s", "5.4s"),
        (560, 356, 0.70, CRYSTALS[5], "1.9s", "4.9s"),
        (658, 248, 0.82, CRYSTALS[6], "0.6s", "5.8s"),
    ]
    crystals_svg = []
    for cx, cy, scale, color, delay, dur in crystal_specs:
        crystals_svg.append(
            f"""
    <g transform="translate({cx},{cy}) scale({scale})">
      <g class="float" style="animation-delay:{delay};animation-duration:{dur}">
        <polygon points="0,-13 7,0 0,13 -7,0" fill="{color}" fill-opacity="0.82" stroke="#ffffff" stroke-opacity="0.55" stroke-width="0.7" filter="url(#glow)"/>
        <polygon points="0,-13 3.5,0 0,13 0,-13" fill="#ffffff" fill-opacity="0.28"/>
      </g>
    </g>"""
        )

    shimmer_segs = []
    seg_w = 1200 / 7
    for idx, col in enumerate(CRYSTALS):
        shimmer_segs.append(
            f'<rect x="{idx * seg_w:.1f}" y="0" width="{seg_w + 1:.1f}" height="3" fill="{col}" opacity="0.88"/>'
        )

    # Tech stack pills (English primary, crisp & sharp)
    pills = [
        ("Rust · GPUI", CRYSTALS[0], 56, 124),
        ("NixOS · niri", CRYSTALS[4], 192, 128),
        ("Reverse &amp; Kernel", CRYSTALS[2], 332, 164),
        ("AI Agents", CRYSTALS[6], 508, 114),
    ]
    pills_svg = []
    for label, col, px, pw in pills:
        pills_svg.append(
            f"""
    <g transform="translate({px}, 296)">
      <rect width="{pw}" height="32" rx="16" fill="#181326" fill-opacity="0.88" stroke="{col}" stroke-opacity="0.58" stroke-width="1"/>
      <polygon points="16,11 20,16 16,21 12,16" fill="{col}"/>
      <text x="29" y="20.5" fill="#e6edf3" font-family='{FONT_MONO}' font-size="12" font-weight="500">{label}</text>
    </g>"""
        )

    ticks = []
    for i in range(24):
        ang = math.radians(i * 15)
        r1 = 138 if i % 2 == 0 else 142
        r2 = 150
        x1, y1 = math.cos(ang) * r1, math.sin(ang) * r1
        x2, y2 = math.cos(ang) * r2, math.sin(ang) * r2
        ticks.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#ff3b5c" stroke-width="1.1" opacity="0.58"/>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="420" viewBox="0 0 1200 420" fill="none">
  <defs>
    <clipPath id="bannerClip">
      <rect width="1200" height="420" rx="16"/>
    </clipPath>
    <linearGradient id="bgGrad" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#0d1117"/>
      <stop offset="55%" stop-color="#130d19"/>
      <stop offset="100%" stop-color="#1c0b16"/>
    </linearGradient>
    <linearGradient id="imgFade" x1="450" y1="0" x2="740" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#0d1117" stop-opacity="1"/>
      <stop offset="45%" stop-color="#110c17" stop-opacity="0.80"/>
      <stop offset="100%" stop-color="#110c17" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="topBottomFade" x1="0" y1="0" x2="0" y2="420" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#0d1117" stop-opacity="0.45"/>
      <stop offset="15%" stop-color="#0d1117" stop-opacity="0"/>
      <stop offset="82%" stop-color="#0d1117" stop-opacity="0"/>
      <stop offset="100%" stop-color="#0d1117" stop-opacity="0.72"/>
    </linearGradient>
    <linearGradient id="titleGrad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#fff0f3"/>
      <stop offset="42%" stop-color="#ff4d79"/>
      <stop offset="100%" stop-color="#ffd166"/>
    </linearGradient>
    <linearGradient id="borderGrad" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#ff3b5c" stop-opacity="0.70"/>
      <stop offset="50%" stop-color="#ffd166" stop-opacity="0.45"/>
      <stop offset="100%" stop-color="#c084fc" stop-opacity="0.70"/>
    </linearGradient>
    <radialGradient id="crimsonAura" cx="0.5" cy="0.5" r="0.5">
      <stop offset="0%" stop-color="#ff1e56" stop-opacity="0.25"/>
      <stop offset="65%" stop-color="#7a1230" stop-opacity="0.06"/>
      <stop offset="100%" stop-color="#0d1117" stop-opacity="0"/>
    </radialGradient>
    <filter id="glow" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="3.5" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
    <filter id="softGlow" x="-20%" y="-20%" width="140%" height="140%">
      <feGaussianBlur stdDeviation="6" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
  </defs>

  <style>
    @keyframes spinCW {{
      from {{ transform: rotate(0deg); }}
      to {{ transform: rotate(360deg); }}
    }}
    @keyframes spinCCW {{
      from {{ transform: rotate(360deg); }}
      to {{ transform: rotate(0deg); }}
    }}
    @keyframes floatY {{
      0%, 100% {{ transform: translateY(0px); opacity: 0.72; }}
      50% {{ transform: translateY(-9px); opacity: 1; }}
    }}
    @keyframes pulseSoft {{
      0%, 100% {{ opacity: 0.55; }}
      50% {{ opacity: 1; }}
    }}
    .spin-cw {{ animation: spinCW 56s linear infinite; }}
    .spin-ccw {{ animation: spinCCW 38s linear infinite; }}
    .float {{ animation: floatY 5s ease-in-out infinite; }}
    .pulse {{ animation: pulseSoft 3.2s ease-in-out infinite; }}
  </style>

  <g clip-path="url(#bannerClip)">
    <rect width="1200" height="420" fill="url(#bgGrad)"/>
    <circle cx="570" cy="215" r="240" fill="url(#crimsonAura)"/>

    <!-- Wicked Flandre Scarlet artwork blended seamlessly on right -->
    <image href="data:image/jpeg;base64,{b64}" x="450" y="0" width="750" height="422" preserveAspectRatio="xMaxYMid slice"/>
    <rect x="450" y="0" width="290" height="420" fill="url(#imgFade)"/>
    <rect x="0" y="0" width="1200" height="420" fill="url(#topBottomFade)"/>

    <!-- Rotating Scarlet Magic Circle -->
    <g transform="translate(578, 212)" opacity="0.48">
      <g class="spin-cw">
        <circle r="152" stroke="#ff3b5c" stroke-width="1.2" stroke-dasharray="6 5"/>
        <circle r="134" stroke="#ffd166" stroke-width="0.9" opacity="0.7"/>
        {''.join(ticks)}
        <polygon points="0,-130 112.6,65 -112.6,65" stroke="#ff3b5c" stroke-width="1.1" fill="none" opacity="0.68"/>
        <polygon points="0,130 112.6,-65 -112.6,-65" stroke="#ffd166" stroke-width="1.1" fill="none" opacity="0.55"/>
      </g>
      <g class="spin-ccw">
        <circle r="92" stroke="#f38ba8" stroke-width="1" stroke-dasharray="2 6"/>
        <rect x="-62" y="-62" width="124" height="124" stroke="#ff3b5c" stroke-width="0.9" opacity="0.55"/>
        <rect x="-62" y="-62" width="124" height="124" transform="rotate(45)" stroke="#ffd166" stroke-width="0.9" opacity="0.45"/>
      </g>
    </g>

    {''.join(crystals_svg)}

    <!-- Vertical Japanese Scarlet Basement Inscription -->
    <g opacity="0.48">
      <line x1="25" y1="54" x2="25" y2="112" stroke="#ffd166" stroke-width="1"/>
      <text x="25" y="136" fill="#f9e2af" font-family='{FONT_SANS}' font-size="12" text-anchor="middle">紅</text>
      <text x="25" y="156" fill="#f9e2af" font-family='{FONT_SANS}' font-size="12" text-anchor="middle">魔</text>
      <text x="25" y="176" fill="#f9e2af" font-family='{FONT_SANS}' font-size="12" text-anchor="middle">館</text>
      <text x="25" y="196" fill="#f9e2af" font-family='{FONT_SANS}' font-size="12" text-anchor="middle">地</text>
      <text x="25" y="216" fill="#f9e2af" font-family='{FONT_SANS}' font-size="12" text-anchor="middle">下</text>
      <text x="25" y="236" fill="#f9e2af" font-family='{FONT_SANS}' font-size="12" text-anchor="middle">室</text>
      <line x1="25" y1="252" x2="25" y2="366" stroke="#ff3b5c" stroke-width="1" opacity="0.65"/>
    </g>

    <!-- Spell Card Declaration Pill -->
    <g transform="translate(56, 56)">
      <rect width="340" height="28" rx="14" fill="#2a0f1a" fill-opacity="0.90" stroke="#ff3b5c" stroke-opacity="0.72" stroke-width="1"/>
      <circle cx="16" cy="14" r="3.5" fill="#ffd166" class="pulse"/>
      <text x="28" y="18.5" fill="#ffd166" font-family='{FONT_MONO}' font-size="11.5" letter-spacing="1.0">SPELL CARD · 禁忌「フォーオブアカインド」</text>
    </g>

    <!-- Hero Username -->
    <text x="56" y="168" fill="url(#titleGrad)" font-family='{FONT_SANS}' font-size="66" font-weight="800" letter-spacing="1.5" filter="url(#softGlow)">Modolet</text>

    <!-- English-Primary Subtitle -->
    <text x="56" y="212" fill="#f5e0dc" font-family='{FONT_SANS}' font-size="21" font-weight="600" letter-spacing="0.4">Systems Alchemist in the Scarlet Basement</text>

    <!-- Trilingual Chuuni Flavor Line -->
    <text x="56" y="250" fill="#bac2de" font-family='{FONT_SANS}' font-size="13.8" opacity="0.92">「きゅっとしてドカーン」· 摧毁冗余，以 Rust 与 Nix 重构世界</text>

    <line x1="56" y1="274" x2="450" y2="274" stroke="url(#titleGrad)" stroke-width="1.2" opacity="0.45"/>

    {''.join(pills_svg)}

    <text x="56" y="376" fill="#9399b2" font-family='{FONT_MONO}' font-size="11.2" letter-spacing="0.8">495 YEARS IN THE BASEMENT // DESTROY THE EYE · REBUILD THE WORLD</text>

    {''.join(shimmer_segs)}

    <path d="M14,34 L14,14 L34,14" stroke="#ffd166" stroke-width="1.5" opacity="0.65"/>
    <path d="M1186,34 L1186,14 L1166,14" stroke="#ffd166" stroke-width="1.5" opacity="0.65"/>
    <path d="M14,386 L14,406 L34,406" stroke="#ff3b5c" stroke-width="1.5" opacity="0.65"/>
    <path d="M1186,386 L1186,406 L1166,406" stroke="#c084fc" stroke-width="1.5" opacity="0.65"/>
  </g>

  <rect x="0.75" y="0.75" width="1198.5" height="418.5" rx="16" stroke="url(#borderGrad)" stroke-width="1.5"/>
</svg>
"""


def build_hud_svg(langs_pct: list[tuple[str, float]], recent: list[tuple[str, str, str]]) -> str:
    now_cn = dt.datetime.now(dt.timezone(dt.timedelta(hours=8)))
    day_idx = now_cn.timetuple().tm_yday % len(SPELL_QUOTES)
    spell_name, spell_quote = SPELL_QUOTES[day_idx]
    date_str = now_cn.strftime("%Y-%m-%d")

    header_gems = []
    for idx, col in enumerate(CRYSTALS):
        gx = 24 + idx * 14
        header_gems.append(
            f'<polygon points="{gx},15 {gx+4},21 {gx},27 {gx-4},21" fill="{col}" opacity="0.92"/>'
        )

    # Trilingual chuuni terminal specs — ZERO parenthetical explanations
    term_rows = [
        ("DOMAIN", "Scarlet Devil Mansion · 紅魔館地下室", "#f38ba8"),
        ("REALM", "NixOS · niri · Wayland", "#89dceb"),
        ("SHELL", "DankMaterialShell · Catppuccin", "#cba6f7"),
        ("BLADE", "xxvim · Laevateinn of Nix", "#a6e3a1"),
        ("MAGIC", "Rust · GPUI · Reverse Engineering · Silicon", "#f9e2af"),
        ("OATH", "破界与重构 · Shatter the Eye, Rewrite Reality", "#ff4d79"),
    ]
    term_svg = []
    for i, (k, v, col) in enumerate(term_rows):
        ry = 82 + i * 37
        term_svg.append(
            f"""
    <g transform="translate(26, {ry})">
      <rect x="0" y="-13" width="72" height="21" rx="5" fill="{col}" fill-opacity="0.14" stroke="{col}" stroke-opacity="0.48" stroke-width="0.8"/>
      <text x="36" y="2" fill="{col}" font-family='{FONT_MONO}' font-size="11.2" font-weight="700" text-anchor="middle">{esc(k)}</text>
      <text x="88" y="2" fill="#e6edf3" font-family='{FONT_SANS}' font-size="13.2">{esc(v)}</text>
    </g>"""
        )

    bar_x, bar_y, bar_w, bar_h = 640, 68, 534, 12
    bar_segs = []
    legend_svg = []
    cur_x = float(bar_x)
    total_p = sum(p for _, p in langs_pct) or 100.0
    for idx, (lang, pct) in enumerate(langs_pct[:7]):
        col = CRYSTALS[idx % len(CRYSTALS)]
        seg_w = bar_w * (pct / total_p)
        bar_segs.append(
            f'<rect x="{cur_x:.1f}" y="{bar_y}" width="{max(seg_w, 2.0):.1f}" height="{bar_h}" fill="{col}"/>'
        )
        cur_x += seg_w
        row = idx // 4
        col_i = idx % 4
        lx = 642 + col_i * 134
        ly = 104 + row * 22
        legend_svg.append(
            f"""
    <g transform="translate({lx}, {ly})">
      <polygon points="5,-5 9,0 5,5 1,0" fill="{col}"/>
      <text x="15" y="4" fill="#cdd6f4" font-family='{FONT_MONO}' font-size="11.5">{esc(lang)} <tspan fill="#9399b2">{pct:.1f}%</tspan></text>
    </g>"""
        )

    recent_svg = []
    for idx, (rname, rlang, rdate) in enumerate(recent[:3]):
        ry = 178 + idx * 24
        col = CRYSTALS[(idx * 2) % len(CRYSTALS)]
        recent_svg.append(
            f"""
    <g transform="translate(642, {ry})">
      <circle cx="4" cy="-4" r="3" fill="{col}"/>
      <text x="16" y="0" fill="#e6edf3" font-family='{FONT_MONO}' font-size="12.5" font-weight="600">{esc(rname)}</text>
      <text x="530" y="0" fill="#9399b2" font-family='{FONT_MONO}' font-size="11.5" text-anchor="end">{esc(rlang)} · {esc(rdate)}</text>
    </g>"""
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="320" viewBox="0 0 1200 320" fill="none">
  <defs>
    <clipPath id="langBarClip">
      <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="6"/>
    </clipPath>
    <linearGradient id="cardBg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#13101c"/>
      <stop offset="100%" stop-color="#191122"/>
    </linearGradient>
    <linearGradient id="accentBorder" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#ff3b5c" stop-opacity="0.58"/>
      <stop offset="50%" stop-color="#ffd166" stop-opacity="0.35"/>
      <stop offset="100%" stop-color="#c084fc" stop-opacity="0.58"/>
    </linearGradient>
  </defs>

  <style>
    @keyframes blink {{
      0%, 49% {{ opacity: 1; }}
      50%, 100% {{ opacity: 0.25; }}
    }}
    .blink {{ animation: blink 1.6s ease-in-out infinite; }}
  </style>

  <!-- LEFT CARD: Scarlet Terminal -->
  <rect x="0.75" y="0.75" width="584.5" height="318.5" rx="14" fill="url(#cardBg)" stroke="url(#accentBorder)" stroke-width="1.2"/>
  <path d="M1,42 L585,42" stroke="#31223a" stroke-width="1"/>
  {''.join(header_gems)}
  <text x="134" y="25" fill="#f9e2af" font-family='{FONT_MONO}' font-size="12" font-weight="600">modolet@scarlet-mansion ~ $ fastfetch --gensokyo</text>
  <circle cx="566" cy="21" r="4" fill="#ff3b5c" class="blink"/>
  {''.join(term_svg)}
  <text x="26" y="302" fill="#9399b2" font-family='{FONT_MONO}' font-size="11">▸ "Will you play with me? Don't break too easily." · 一起玩吧</text>

  <!-- RIGHT CARD: Seven-Crystal Grimoire -->
  <rect x="614.75" y="0.75" width="584.5" height="318.5" rx="14" fill="url(#cardBg)" stroke="url(#accentBorder)" stroke-width="1.2"/>
  <path d="M615,42 L1199,42" stroke="#31223a" stroke-width="1"/>
  <polygon points="638,15 643,21 638,27 633,21" fill="#ff3b5c"/>
  <text x="652" y="25" fill="#f9e2af" font-family='{FONT_MONO}' font-size="12.2" font-weight="700">SEVEN-CRYSTAL GRIMOIRE · 七曜魔力解析</text>
  <text x="1174" y="25" fill="#7f849c" font-family='{FONT_MONO}' font-size="11" text-anchor="end">SYNC {esc(date_str)}</text>

  <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="6" fill="#231c33"/>
  <g clip-path="url(#langBarClip)">
    {''.join(bar_segs)}
  </g>
  {''.join(legend_svg)}

  <line x1="640" y1="142" x2="1174" y2="142" stroke="#2c2038" stroke-width="1"/>
  <text x="642" y="159" fill="#f38ba8" font-family='{FONT_MONO}' font-size="11.5" font-weight="700">✦ RECENT INCIDENTS · 近期异变轨迹</text>
  {''.join(recent_svg)}

  <!-- Daily Trilingual Spell Card Box -->
  <rect x="640" y="246" width="534" height="54" rx="10" fill="#26101e" stroke="#ff3b5c" stroke-opacity="0.48" stroke-width="1"/>
  <text x="656" y="268" fill="#ffd166" font-family='{FONT_SANS}' font-size="12.2" font-weight="700">✦ {esc(spell_name)}</text>
  <text x="656" y="289" fill="#f5e0dc" font-family='{FONT_SANS}' font-size="11.8">{esc(spell_quote)}</text>
</svg>
"""


def build_spell_card_svg(
    roman: str,
    jp_spell: str,
    repo_name: str,
    en_desc: str,
    cn_flare: str,
    tags: list[str],
    accent: str,
    lang: str,
) -> str:
    tags_svg = []
    tx = 26
    for t in tags:
        tw = sum(13 if "\u4e00" <= ch <= "\u9fff" else 7.6 for ch in t) + 22
        tw = max(56, tw)
        tags_svg.append(
            f"""
    <g transform="translate({tx:.0f}, 126)">
      <rect width="{tw:.0f}" height="24" rx="12" fill="{accent}" fill-opacity="0.12" stroke="{accent}" stroke-opacity="0.45" stroke-width="0.9"/>
      <text x="{tw/2:.1f}" y="16" fill="#cdd6f4" font-family='{FONT_MONO}' font-size="11" text-anchor="middle">{esc(t)}</text>
    </g>"""
        )
        tx += tw + 10

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="584" height="172" viewBox="0 0 584 172" fill="none">
  <defs>
    <linearGradient id="cbg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#14101e"/>
      <stop offset="100%" stop-color="#1e1224"/>
    </linearGradient>
    <radialGradient id="cornerGlow" cx="0.95" cy="0.15" r="0.55">
      <stop offset="0%" stop-color="{accent}" stop-opacity="0.26"/>
      <stop offset="100%" stop-color="{accent}" stop-opacity="0"/>
    </radialGradient>
  </defs>

  <style>
    @keyframes gemPulse {{
      0%, 100% {{ opacity: 0.72; transform: scale(1); }}
      50% {{ opacity: 1; transform: scale(1.08); }}
    }}
    .gem {{ animation: gemPulse 3.5s ease-in-out infinite; transform-origin: 544px 36px; }}
  </style>

  <rect x="0.75" y="0.75" width="582.5" height="170.5" rx="14" fill="url(#cbg)" stroke="{accent}" stroke-opacity="0.50" stroke-width="1.2"/>
  <rect x="1" y="1" width="582" height="170" rx="14" fill="url(#cornerGlow)"/>
  <rect x="1" y="20" width="4.5" height="132" rx="2.25" fill="{accent}"/>

  <text x="26" y="32" fill="{accent}" font-family='{FONT_MONO}' font-size="11.5" font-weight="700" letter-spacing="0.6">SPELL {esc(roman)} · {esc(jp_spell)}</text>

  <g class="gem">
    <polygon points="544,21 554,36 544,51 534,36" fill="{accent}" fill-opacity="0.85" stroke="#ffffff" stroke-opacity="0.5" stroke-width="0.8"/>
    <polygon points="544,21 549,36 544,51" fill="#ffffff" fill-opacity="0.25"/>
  </g>

  <text x="26" y="66" fill="#ffffff" font-family='{FONT_MONO}' font-size="22" font-weight="700">{esc(repo_name)}</text>
  <text x="26" y="92" fill="#f5e0dc" font-family='{FONT_SANS}' font-size="13.2" font-weight="500">{esc(en_desc)}</text>
  <text x="26" y="112" fill="#a6adc8" font-family='{FONT_SANS}' font-size="12">「{esc(cn_flare)}」</text>

  {''.join(tags_svg)}

  <text x="556" y="143" fill="{accent}" font-family='{FONT_MONO}' font-size="11.5" font-weight="600" text-anchor="end">{esc(lang)} ↗</text>
</svg>
"""


def build_footer_svg() -> str:
    gems = []
    center_x = 600
    spacing = 28
    start_x = center_x - 3 * spacing
    for idx, col in enumerate(CRYSTALS):
        gx = start_x + idx * spacing
        delay = idx * 0.18
        gems.append(
            f"""
    <g transform="translate({gx}, 28)">
      <g class="wave" style="animation-delay:{delay:.2f}s">
        <polygon points="0,-10 6,0 0,10 -6,0" fill="{col}" stroke="#ffffff" stroke-opacity="0.45" stroke-width="0.6"/>
      </g>
    </g>"""
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="86" viewBox="0 0 1200 86" fill="none">
  <defs>
    <linearGradient id="lineL" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#ff3b5c" stop-opacity="0"/>
      <stop offset="100%" stop-color="#ff3b5c" stop-opacity="0.72"/>
    </linearGradient>
    <linearGradient id="lineR" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#c084fc" stop-opacity="0.72"/>
      <stop offset="100%" stop-color="#c084fc" stop-opacity="0"/>
    </linearGradient>
  </defs>
  <style>
    @keyframes crystalWave {{
      0%, 100% {{ transform: translateY(0px); opacity: 0.65; }}
      50% {{ transform: translateY(-5px); opacity: 1; }}
    }}
    .wave {{ animation: crystalWave 2.8s ease-in-out infinite; }}
  </style>

  <line x1="80" y1="28" x2="480" y2="28" stroke="url(#lineL)" stroke-width="1.2"/>
  <line x1="720" y1="28" x2="1120" y2="28" stroke="url(#lineR)" stroke-width="1.2"/>
  {''.join(gems)}
  <text x="600" y="64" fill="#9399b2" font-family='{FONT_SANS}' font-size="12.2" text-anchor="middle">✦ 秘弾「そして誰もいなくなるか？」 · And Then Will There Be None? · 紅魔館地下室 · Modolet ✦</text>
</svg>
"""


def main():
    ASSETS.mkdir(parents=True, exist_ok=True)
    langs_pct, recent = fetch_live_data()
    print("Languages:", langs_pct)
    print("Recent:", recent)

    (ASSETS / "banner.svg").write_text(build_banner_svg(), encoding="utf-8")
    (ASSETS / "hud.svg").write_text(build_hud_svg(langs_pct, recent), encoding="utf-8")

    cards = [
        (
            "card-1.svg",
            "I",
            "禁忌「フォーオブアカインド」",
            "gpui-liveplot",
            "High-frequency real-time waveform engine built for GPUI",
            "疾风骤雨般的流式波形渲染与无极缩放",
            ["GPUI", "Real-Time", "Streaming"],
            CRYSTALS[0],
            "Rust",
        ),
        (
            "card-2.svg",
            "II",
            "禁忌「レーヴァテイン」",
            "gpui_xterm",
            "Reusable xterm-grade terminal emulator widget for GPUI",
            "嵌入图形结界的原生终端之刃",
            ["GPUI", "alacritty", "Terminal"],
            CRYSTALS[1],
            "Rust",
        ),
        (
            "card-3.svg",
            "III",
            "禁弾「スターボウブレイク」",
            "computer-use-linux",
            "Native Linux Computer Use MCP crafted for NixOS & niri",
            "以幻影之手直触 Wayland 桌面结界",
            ["MCP", "Wayland", "niri"],
            CRYSTALS[4],
            "Rust",
        ),
        (
            "card-4.svg",
            "IV",
            "Q.E.D.「495年の波紋」",
            "xxvim",
            "Declarative Neovim distribution forged with nixvim & Flakes",
            "红魔馆专属的声明式魔导编辑器",
            ["nixvim", "Flakes", "Catppuccin"],
            CRYSTALS[6],
            "Nix",
        ),
    ]
    for fname, roman, jp_spell, repo, en_desc, cn_flare, tags, accent, lang in cards:
        (ASSETS / fname).write_text(
            build_spell_card_svg(roman, jp_spell, repo, en_desc, cn_flare, tags, accent, lang),
            encoding="utf-8",
        )

    (ASSETS / "footer.svg").write_text(build_footer_svg(), encoding="utf-8")
    print("Generated all trilingual profile SVGs in", ASSETS)


if __name__ == "__main__":
    main()
