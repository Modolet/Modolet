#!/usr/bin/env python3
"""Generate Touhou Flandre Scarlet themed trilingual animated SVGs for Modolet's GitHub Profile.

Designed at 1:1 GitHub Profile column scale (860px full-width, 422px half-width cards)
so all typography renders at crisp, native CSS pixel sizes without shrinking.
"""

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

# (JP/EN spell title, line 1 CN/JP, line 2 EN) — sized cleanly for 402px spell box
SPELL_QUOTES = [
    (
        "禁忌「レーヴァテイン」",
        "きゅっとしてドカーン · 绯炎斩断一切异变",
        "Ignite the blade; reduce every bug to ash.",
    ),
    (
        "禁忌「フォーオブアカインド」",
        "一起来玩吧？· 四道幻影撕裂黑夜",
        "Why play alone when four shadows strike as one?",
    ),
    (
        "Q.E.D.「495年の波紋」",
        "此即真理，无可逃逸 · 四百九十五年之证",
        "Four hundred ninety-five years of chaos, proven.",
    ),
    (
        "秘弾「そして誰もいなくなるか？」",
        "之后就一个人都没有了吗？· 终焉之后的寂静",
        "Silence falls after the final crimson purge.",
    ),
    (
        "禁弾「スターボウブレイク」",
        "星弧破碎 · 七彩碎片划破暗夜结界",
        "Seven-colored shards tearing across the dark frame.",
    ),
    (
        "禁弾「カタディオプトリック」",
        "折反射 · 穿透表象，解构每一层逻辑",
        "Reflect every trace, dissect every hidden layer.",
    ),
    (
        "禁忌「カゴメカゴメ」",
        "笼中鸟 · 将世界封入确定性 Flake 结界",
        "Seal the realm inside deterministic Nix flakes.",
    ),
    (
        "禁忌「恋の迷路」",
        "恋之迷宫 · 没有永不破译的底层迷宫",
        "No binary labyrinth stays sealed forever.",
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
    """860x320 native-scale hero banner."""
    bg_path = ASSETS / "flandre-bg.jpg"
    b64 = base64.b64encode(bg_path.read_bytes()).decode("ascii")

    # Floating 7-color crystal shards orbiting the magic circle
    crystal_specs = [
        (414, 54, 0.85, CRYSTALS[0], "0s", "5.2s"),
        (424, 96, 0.68, CRYSTALS[1], "0.8s", "4.8s"),
        (508, 64, 0.72, CRYSTALS[3], "0.4s", "4.5s"),
        (518, 258, 0.78, CRYSTALS[4], "1.1s", "5.4s"),
        (438, 272, 0.68, CRYSTALS[5], "1.9s", "4.9s"),
        (492, 186, 0.76, CRYSTALS[6], "0.6s", "5.8s"),
        (348, 128, 0.58, CRYSTALS[2], "1.5s", "5.6s"),
    ]
    crystals_svg = []
    for cx, cy, scale, color, delay, dur in crystal_specs:
        crystals_svg.append(
            f"""
    <g transform="translate({cx},{cy}) scale({scale})">
      <g class="float" style="animation-delay:{delay};animation-duration:{dur}">
        <polygon points="0,-12 6.5,0 0,12 -6.5,0" fill="{color}" fill-opacity="0.85" stroke="#ffffff" stroke-opacity="0.55" stroke-width="0.7" filter="url(#glow)"/>
        <polygon points="0,-12 3.2,0 0,12 0,-12" fill="#ffffff" fill-opacity="0.28"/>
      </g>
    </g>"""
        )

    shimmer_segs = []
    seg_w = 860 / 7
    for idx, col in enumerate(CRYSTALS):
        shimmer_segs.append(
            f'<rect x="{idx * seg_w:.1f}" y="0" width="{seg_w + 1:.1f}" height="3" fill="{col}" opacity="0.9"/>'
        )

    # 2x2 crisp large tech pills — stays cleanly inside x=40..404 (well before Flandre's wing at x=548)
    pills = [
        ("Rust · GPUI", CRYSTALS[0], 42, 224, 174),
        ("NixOS · niri", CRYSTALS[4], 228, 224, 174),
        ("Reverse &amp; Kernel", CRYSTALS[2], 42, 264, 174),
        ("AI Agents", CRYSTALS[6], 228, 264, 174),
    ]
    pills_svg = []
    for label, col, px, py, pw in pills:
        pills_svg.append(
            f"""
    <g transform="translate({px}, {py})">
      <rect width="{pw}" height="30" rx="15" fill="#181226" fill-opacity="0.90" stroke="{col}" stroke-opacity="0.62" stroke-width="1"/>
      <polygon points="16,10 20,15 16,20 12,15" fill="{col}"/>
      <text x="29" y="19.5" fill="#e6edf3" font-family='{FONT_MONO}' font-size="12.5" font-weight="600">{label}</text>
    </g>"""
        )

    ticks = []
    for i in range(24):
        ang = math.radians(i * 15)
        r1 = 104 if i % 2 == 0 else 108
        r2 = 115
        x1, y1 = math.cos(ang) * r1, math.sin(ang) * r1
        x2, y2 = math.cos(ang) * r2, math.sin(ang) * r2
        ticks.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="#ff3b5c" stroke-width="1.1" opacity="0.58"/>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="860" height="320" viewBox="0 0 860 320" fill="none">
  <defs>
    <clipPath id="bannerClip">
      <rect width="860" height="320" rx="14"/>
    </clipPath>
    <linearGradient id="bgGrad" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#0d1117"/>
      <stop offset="55%" stop-color="#130d19"/>
      <stop offset="100%" stop-color="#1c0b16"/>
    </linearGradient>
    <linearGradient id="imgFade" x1="292" y1="0" x2="530" y2="0" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#0d1117" stop-opacity="1"/>
      <stop offset="48%" stop-color="#110c17" stop-opacity="0.80"/>
      <stop offset="100%" stop-color="#110c17" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="topBottomFade" x1="0" y1="0" x2="0" y2="320" gradientUnits="userSpaceOnUse">
      <stop offset="0%" stop-color="#0d1117" stop-opacity="0.40"/>
      <stop offset="14%" stop-color="#0d1117" stop-opacity="0"/>
      <stop offset="84%" stop-color="#0d1117" stop-opacity="0"/>
      <stop offset="100%" stop-color="#0d1117" stop-opacity="0.68"/>
    </linearGradient>
    <linearGradient id="titleGrad" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#fff0f3"/>
      <stop offset="42%" stop-color="#ff4d79"/>
      <stop offset="100%" stop-color="#ffd166"/>
    </linearGradient>
    <linearGradient id="borderGrad" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#ff3b5c" stop-opacity="0.72"/>
      <stop offset="50%" stop-color="#ffd166" stop-opacity="0.48"/>
      <stop offset="100%" stop-color="#c084fc" stop-opacity="0.72"/>
    </linearGradient>
    <radialGradient id="crimsonAura" cx="0.5" cy="0.5" r="0.5">
      <stop offset="0%" stop-color="#ff1e56" stop-opacity="0.26"/>
      <stop offset="65%" stop-color="#7a1230" stop-opacity="0.06"/>
      <stop offset="100%" stop-color="#0d1117" stop-opacity="0"/>
    </radialGradient>
    <filter id="glow" x="-40%" y="-40%" width="180%" height="180%">
      <feGaussianBlur stdDeviation="3" result="blur"/>
      <feMerge>
        <feMergeNode in="blur"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
    <filter id="softGlow" x="-20%" y="-20%" width="140%" height="140%">
      <feGaussianBlur stdDeviation="5" result="blur"/>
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
      0%, 100% {{ transform: translateY(0px); opacity: 0.74; }}
      50% {{ transform: translateY(-8px); opacity: 1; }}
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
    <rect width="860" height="320" fill="url(#bgGrad)"/>
    <circle cx="442" cy="162" r="185" fill="url(#crimsonAura)"/>

    <!-- Wicked Flandre Scarlet artwork blended seamlessly on right -->
    <image href="data:image/jpeg;base64,{b64}" x="292" y="0" width="568" height="320" preserveAspectRatio="xMaxYMid slice"/>
    <rect x="292" y="0" width="238" height="320" fill="url(#imgFade)"/>
    <rect x="0" y="0" width="860" height="320" fill="url(#topBottomFade)"/>

    <!-- Rotating Scarlet Magic Circle -->
    <g transform="translate(442, 162)" opacity="0.46">
      <g class="spin-cw">
        <circle r="118" stroke="#ff3b5c" stroke-width="1.2" stroke-dasharray="6 5"/>
        <circle r="102" stroke="#ffd166" stroke-width="0.9" opacity="0.72"/>
        {''.join(ticks)}
        <polygon points="0,-99 85.7,49.5 -85.7,49.5" stroke="#ff3b5c" stroke-width="1.1" fill="none" opacity="0.68"/>
        <polygon points="0,99 85.7,-49.5 -85.7,-49.5" stroke="#ffd166" stroke-width="1.1" fill="none" opacity="0.55"/>
      </g>
      <g class="spin-ccw">
        <circle r="70" stroke="#f38ba8" stroke-width="1" stroke-dasharray="2 6"/>
        <rect x="-47" y="-47" width="94" height="94" stroke="#ff3b5c" stroke-width="0.9" opacity="0.55"/>
        <rect x="-47" y="-47" width="94" height="94" transform="rotate(45)" stroke="#ffd166" stroke-width="0.9" opacity="0.45"/>
      </g>
    </g>

    {''.join(crystals_svg)}

    <!-- Vertical Japanese Scarlet Basement Inscription -->
    <g opacity="0.52">
      <line x1="20" y1="36" x2="20" y2="80" stroke="#ffd166" stroke-width="1"/>
      <text x="20" y="102" fill="#f9e2af" font-family='{FONT_SANS}' font-size="11.5" text-anchor="middle">紅</text>
      <text x="20" y="121" fill="#f9e2af" font-family='{FONT_SANS}' font-size="11.5" text-anchor="middle">魔</text>
      <text x="20" y="140" fill="#f9e2af" font-family='{FONT_SANS}' font-size="11.5" text-anchor="middle">館</text>
      <text x="20" y="159" fill="#f9e2af" font-family='{FONT_SANS}' font-size="11.5" text-anchor="middle">地</text>
      <text x="20" y="178" fill="#f9e2af" font-family='{FONT_SANS}' font-size="11.5" text-anchor="middle">下</text>
      <text x="20" y="197" fill="#f9e2af" font-family='{FONT_SANS}' font-size="11.5" text-anchor="middle">室</text>
      <line x1="20" y1="212" x2="20" y2="284" stroke="#ff3b5c" stroke-width="1" opacity="0.65"/>
    </g>

    <!-- Spell Card Declaration Pill -->
    <g transform="translate(42, 28)">
      <rect width="342" height="28" rx="14" fill="#2a0f1a" fill-opacity="0.92" stroke="#ff3b5c" stroke-opacity="0.75" stroke-width="1"/>
      <circle cx="16" cy="14" r="3.5" fill="#ffd166" class="pulse"/>
      <text x="28" y="18.5" fill="#ffd166" font-family='{FONT_MONO}' font-size="12" font-weight="600" letter-spacing="0.6">SPELL CARD · 禁忌「フォーオブアカインド」</text>
    </g>

    <!-- Hero Username -->
    <text x="42" y="122" fill="url(#titleGrad)" font-family='{FONT_SANS}' font-size="56" font-weight="800" letter-spacing="1.2" filter="url(#softGlow)">Modolet</text>

    <!-- English-Primary Subtitle -->
    <text x="42" y="160" fill="#f5e0dc" font-family='{FONT_SANS}' font-size="18" font-weight="700">Systems Alchemist in the Scarlet Basement</text>

    <!-- Trilingual Chuuni Flavor Line -->
    <text x="42" y="192" fill="#cdd6f4" font-family='{FONT_SANS}' font-size="14">「きゅっとしてドカーン」· 摧毁冗余，以 Rust 与 Nix 重构世界</text>

    <line x1="42" y1="210" x2="402" y2="210" stroke="url(#titleGrad)" stroke-width="1.2" opacity="0.48"/>

    <!-- 2x2 Tech Pills -->
    {''.join(pills_svg)}

    {''.join(shimmer_segs)}

    <path d="M12,30 L12,12 L30,12" stroke="#ffd166" stroke-width="1.5" opacity="0.65"/>
    <path d="M848,30 L848,12 L830,12" stroke="#ffd166" stroke-width="1.5" opacity="0.65"/>
    <path d="M12,290 L12,308 L30,308" stroke="#ff3b5c" stroke-width="1.5" opacity="0.65"/>
    <path d="M848,290 L848,308 L830,308" stroke="#c084fc" stroke-width="1.5" opacity="0.65"/>
  </g>

  <rect x="0.75" y="0.75" width="858.5" height="318.5" rx="14" stroke="url(#borderGrad)" stroke-width="1.5"/>
</svg>
"""


def build_hud_svg(langs_pct: list[tuple[str, float]], recent: list[tuple[str, str, str]]) -> str:
    """860x506 native-scale stacked dual full-width cards — zero squishing, 13.5-15px native text."""
    now_cn = dt.datetime.now(dt.timezone(dt.timedelta(hours=8)))
    day_idx = now_cn.timetuple().tm_yday % len(SPELL_QUOTES)
    spell_title, spell_line1, spell_line2 = SPELL_QUOTES[day_idx]
    date_str = now_cn.strftime("%Y-%m-%d")

    header_gems = []
    for idx, col in enumerate(CRYSTALS):
        gx = 24 + idx * 16
        header_gems.append(
            f'<polygon points="{gx},15 {gx+4.5},22 {gx},29 {gx-4.5},22" fill="{col}" opacity="0.94"/>'
        )

    # Top Full-Width Terminal Card: 4 clean high-impact rows at TRUE 15px font!
    term_rows = [
        ("DOMAIN", "Scarlet Devil Mansion · 紅魔館地下室", "#f38ba8"),
        ("REALM", "NixOS · niri · Wayland · DankMaterialShell", "#89dceb"),
        ("BLADE", "xxvim · Rust · GPUI · Reverse Engineering · Silicon", "#a6e3a1"),
        ("OATH", "破界与重构 · Shatter the Eye, Rewrite Reality", "#ff4d79"),
    ]
    term_svg = []
    for i, (k, v, col) in enumerate(term_rows):
        ry = 80 + i * 38
        term_svg.append(
            f"""
    <g transform="translate(28, {ry})">
      <rect x="0" y="-16" width="84" height="25" rx="6" fill="{col}" fill-opacity="0.15" stroke="{col}" stroke-opacity="0.52" stroke-width="1"/>
      <text x="42" y="1" fill="{col}" font-family='{FONT_MONO}' font-size="12.5" font-weight="700" text-anchor="middle">{esc(k)}</text>
      <text x="102" y="2" fill="#eef2f6" font-family='{FONT_SANS}' font-size="15" font-weight="500">{esc(v)}</text>
    </g>"""
        )

    # Bottom Full-Width Grimoire Card (y offset = 244)
    y0 = 244
    bar_x, bar_y, bar_w, bar_h = 28, y0 + 62, 804, 14
    bar_segs = []
    legend_svg = []
    cur_x = float(bar_x)
    total_p = sum(p for _, p in langs_pct) or 100.0
    for idx, (lang, pct) in enumerate(langs_pct[:7]):
        col = CRYSTALS[idx % len(CRYSTALS)]
        seg_w = bar_w * (pct / total_p)
        bar_segs.append(
            f'<rect x="{cur_x:.1f}" y="{bar_y}" width="{max(seg_w, 3.0):.1f}" height="{bar_h}" fill="{col}"/>'
        )
        cur_x += seg_w
        row = idx // 4
        col_i = idx % 4
        lx = 30 + col_i * 202
        ly = y0 + 100 + row * 26
        legend_svg.append(
            f"""
    <g transform="translate({lx}, {ly})">
      <polygon points="5,-6 10,0 5,6 0,0" fill="{col}"/>
      <text x="18" y="4.5" fill="#e6edf3" font-family='{FONT_MONO}' font-size="13.5" font-weight="600">{esc(lang)} <tspan fill="#9399b2" font-weight="400">{pct:.1f}%</tspan></text>
    </g>"""
        )

    # Recent activity rows (left half of bottom section: x=28..408)
    recent_svg = []
    for idx, (rname, rlang, rdate) in enumerate(recent[:3]):
        ry = y0 + 188 + idx * 26
        col = CRYSTALS[(idx * 2) % len(CRYSTALS)]
        recent_svg.append(
            f"""
    <g transform="translate(30, {ry})">
      <circle cx="5" cy="-4.5" r="3.5" fill="{col}"/>
      <text x="18" y="0" fill="#eef2f6" font-family='{FONT_MONO}' font-size="13.5" font-weight="600">{esc(rname)}</text>
      <text x="378" y="0" fill="#9399b2" font-family='{FONT_MONO}' font-size="12.5" text-anchor="end">{esc(rlang)} · {esc(rdate)}</text>
    </g>"""
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="860" height="508" viewBox="0 0 860 508" fill="none">
  <defs>
    <clipPath id="langBarClip">
      <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="7"/>
    </clipPath>
    <linearGradient id="cardBg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#13101c"/>
      <stop offset="100%" stop-color="#191122"/>
    </linearGradient>
    <linearGradient id="accentBorder" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0%" stop-color="#ff3b5c" stop-opacity="0.60"/>
      <stop offset="50%" stop-color="#ffd166" stop-opacity="0.38"/>
      <stop offset="100%" stop-color="#c084fc" stop-opacity="0.60"/>
    </linearGradient>
  </defs>

  <style>
    @keyframes blink {{
      0%, 49% {{ opacity: 1; }}
      50%, 100% {{ opacity: 0.25; }}
    }}
    .blink {{ animation: blink 1.6s ease-in-out infinite; }}
  </style>

  <!-- TOP CARD: Scarlet Terminal (Full Width 860x228) -->
  <rect x="0.75" y="0.75" width="858.5" height="226.5" rx="14" fill="url(#cardBg)" stroke="url(#accentBorder)" stroke-width="1.2"/>
  <path d="M1,44 L859,44" stroke="#31223a" stroke-width="1"/>
  {''.join(header_gems)}
  <text x="150" y="27" fill="#f9e2af" font-family='{FONT_MONO}' font-size="13.5" font-weight="700">modolet@scarlet-mansion ~ $ fastfetch --gensokyo</text>
  <circle cx="836" cy="22" r="4.5" fill="#ff3b5c" class="blink"/>
  {''.join(term_svg)}

  <!-- BOTTOM CARD: Seven-Crystal Grimoire (Full Width 860x262) -->
  <rect x="0.75" y="{y0 + 0.75}" width="858.5" height="262.5" rx="14" fill="url(#cardBg)" stroke="url(#accentBorder)" stroke-width="1.2"/>
  <path d="M1,{y0 + 44} L859,{y0 + 44}" stroke="#31223a" stroke-width="1"/>
  <polygon points="28,{y0 + 15} 34,{y0 + 22} 28,{y0 + 29} 22,{y0 + 22}" fill="#ff3b5c"/>
  <text x="44" y="{y0 + 27}" fill="#f9e2af" font-family='{FONT_MONO}' font-size="13.8" font-weight="700">SEVEN-CRYSTAL GRIMOIRE · 七曜魔力解析</text>
  <text x="832" y="{y0 + 27}" fill="#9399b2" font-family='{FONT_MONO}' font-size="12.5" text-anchor="end">SYNC {esc(date_str)}</text>

  <!-- 7-Color Crystal Language Bar -->
  <rect x="{bar_x}" y="{bar_y}" width="{bar_w}" height="{bar_h}" rx="7" fill="#231c33"/>
  <g clip-path="url(#langBarClip)">
    {''.join(bar_segs)}
  </g>
  {''.join(legend_svg)}

  <line x1="28" y1="{y0 + 144}" x2="832" y2="{y0 + 144}" stroke="#2e213b" stroke-width="1"/>

  <!-- Left sub-panel: Recent Incidents -->
  <text x="30" y="{y0 + 166}" fill="#f38ba8" font-family='{FONT_MONO}' font-size="12.5" font-weight="700">✦ RECENT INCIDENTS · 近期异变轨迹</text>
  {''.join(recent_svg)}

  <!-- Right sub-panel: Daily Trilingual Spell Card -->
  <rect x="430" y="{y0 + 158}" width="402" height="88" rx="10" fill="#26101e" stroke="#ff3b5c" stroke-opacity="0.50" stroke-width="1"/>
  <text x="446" y="{y0 + 183}" fill="#ffd166" font-family='{FONT_SANS}' font-size="14" font-weight="700">✦ {esc(spell_title)}</text>
  <text x="446" y="{y0 + 208}" fill="#f5e0dc" font-family='{FONT_SANS}' font-size="13">{esc(spell_line1)}</text>
  <text x="446" y="{y0 + 230}" fill="#bac2de" font-family='{FONT_SANS}' font-size="12.5">{esc(spell_line2)}</text>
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
    """422x176 native 1:1 half-width card — renders at ~420px CSS width with zero shrink."""
    tags_svg = []
    tx = 22
    for t in tags:
        tw = sum(13 if "\u4e00" <= ch <= "\u9fff" else 7.8 for ch in t) + 20
        tw = max(56, tw)
        tags_svg.append(
            f"""
    <g transform="translate({tx:.0f}, 132)">
      <rect width="{tw:.0f}" height="25" rx="12.5" fill="{accent}" fill-opacity="0.13" stroke="{accent}" stroke-opacity="0.48" stroke-width="1"/>
      <text x="{tw/2:.1f}" y="16.8" fill="#cdd6f4" font-family='{FONT_MONO}' font-size="11.8" font-weight="500" text-anchor="middle">{esc(t)}</text>
    </g>"""
        )
        tx += tw + 8

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="422" height="176" viewBox="0 0 422 176" fill="none">
  <defs>
    <linearGradient id="cbg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#14101e"/>
      <stop offset="100%" stop-color="#1e1224"/>
    </linearGradient>
    <radialGradient id="cornerGlow" cx="0.95" cy="0.15" r="0.58">
      <stop offset="0%" stop-color="{accent}" stop-opacity="0.28"/>
      <stop offset="100%" stop-color="{accent}" stop-opacity="0"/>
    </radialGradient>
  </defs>

  <style>
    @keyframes gemPulse {{
      0%, 100% {{ opacity: 0.72; transform: scale(1); }}
      50% {{ opacity: 1; transform: scale(1.08); }}
    }}
    .gem {{ animation: gemPulse 3.5s ease-in-out infinite; transform-origin: 386px 34px; }}
  </style>

  <rect x="0.75" y="0.75" width="420.5" height="174.5" rx="13" fill="url(#cbg)" stroke="{accent}" stroke-opacity="0.52" stroke-width="1.2"/>
  <rect x="1" y="1" width="420" height="174" rx="13" fill="url(#cornerGlow)"/>
  <rect x="1" y="18" width="4.5" height="140" rx="2.25" fill="{accent}"/>

  <text x="22" y="31" fill="{accent}" font-family='{FONT_MONO}' font-size="12" font-weight="700">SPELL {esc(roman)} · {esc(jp_spell)}</text>

  <g class="gem">
    <polygon points="386,20 395,34 386,48 377,34" fill="{accent}" fill-opacity="0.88" stroke="#ffffff" stroke-opacity="0.5" stroke-width="0.8"/>
    <polygon points="386,20 390.5,34 386,48" fill="#ffffff" fill-opacity="0.25"/>
  </g>

  <text x="22" y="66" fill="#ffffff" font-family='{FONT_MONO}' font-size="22" font-weight="800">{esc(repo_name)}</text>
  <text x="22" y="93" fill="#f5e0dc" font-family='{FONT_SANS}' font-size="13.5" font-weight="500">{esc(en_desc)}</text>
  <text x="22" y="115" fill="#bac2de" font-family='{FONT_SANS}' font-size="13">「{esc(cn_flare)}」</text>

  {''.join(tags_svg)}

  <text x="398" y="149" fill="{accent}" font-family='{FONT_MONO}' font-size="12.5" font-weight="700" text-anchor="end">{esc(lang)} ↗</text>
</svg>
"""


def build_footer_svg() -> str:
    """860x82 native-scale footer."""
    gems = []
    center_x = 430
    spacing = 26
    start_x = center_x - 3 * spacing
    for idx, col in enumerate(CRYSTALS):
        gx = start_x + idx * spacing
        delay = idx * 0.18
        gems.append(
            f"""
    <g transform="translate({gx}, 26)">
      <g class="wave" style="animation-delay:{delay:.2f}s">
        <polygon points="0,-9 5.5,0 0,9 -5.5,0" fill="{col}" stroke="#ffffff" stroke-opacity="0.45" stroke-width="0.6"/>
      </g>
    </g>"""
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="860" height="82" viewBox="0 0 860 82" fill="none">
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

  <line x1="40" y1="26" x2="320" y2="26" stroke="url(#lineL)" stroke-width="1.2"/>
  <line x1="540" y1="26" x2="820" y2="26" stroke="url(#lineR)" stroke-width="1.2"/>
  {''.join(gems)}
  <text x="430" y="62" fill="#bac2de" font-family='{FONT_SANS}' font-size="13.5" text-anchor="middle">✦ 秘弾「そして誰もいなくなるか？」 · And Then Will There Be None? · 紅魔館地下室 · Modolet ✦</text>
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
            "High-frequency real-time plotting engine for GPUI",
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
            "Reusable xterm terminal emulator widget for GPUI",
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
            "Native Linux Computer Use MCP for NixOS & niri",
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
            "Declarative Neovim distro forged with nixvim",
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
    print("Generated 1:1 860px native-scale SVGs in", ASSETS)


if __name__ == "__main__":
    main()
