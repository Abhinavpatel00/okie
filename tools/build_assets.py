#!/usr/bin/env python3
"""
Sunlit Storybook Valley SVG -> premultiplied RGBA atlas + paper tooth + AdwaitaSans ExtraBold font
for Bounce Up Mobile.
"""
import os
import subprocess
import tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

OUT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "art")
os.makedirs(OUT_DIR, exist_ok=True)

INK = "#261C38"

# Row 6 (wearables) of the Mochi Adventure sheet: scarf, goggles, wizard hat,
# flower crown, earmuffs, halo, right wing, left wing, butterfly wings,
# backpack, straw hat, beanie, cape. Sliced automatically from its alpha row.
SHEET_PATH = os.environ.get(
    "BOUNCE_SPRITESHEET",
    os.path.expanduser("~/games/Bounce Up Mochi Adventure Spritesheet.png"),
)
COSMETIC_NAMES = [
    "cos_scarf", "cos_goggles", "cos_wizhat", "cos_flower", "cos_earmuffs",
    "cos_halo", "cos_wing_r", "cos_wing_l", "cos_bfly", "cos_backpack",
    "cos_strawhat", "cos_beanie", "cos_cape",
]


def svg_to_pil(svg_body: str, w: int, h: int, scale: int = 3) -> Image.Image:
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w * scale}" height="{h * scale}" '
        f'viewBox="0 0 {w} {h}">{svg_body}</svg>'
    )
    with tempfile.NamedTemporaryFile("w", suffix=".svg", delete=False) as tf:
        tf.write(svg)
        svg_path = tf.name
    png_path = svg_path + ".png"
    try:
        subprocess.run(
            ["rsvg-convert", "-w", str(w * scale), "-h", str(h * scale), svg_path, "-o", png_path],
            check=True,
        )
        im = Image.open(png_path).convert("RGBA")
        if scale > 1:
            im = im.resize((w, h), Image.Resampling.LANCZOS)
        return im
    finally:
        if os.path.exists(svg_path):
            os.remove(svg_path)
        if os.path.exists(png_path):
            os.remove(png_path)


def lin_grad(gid: str, x1: str, y1: str, x2: str, y2: str, stops):
    s = "".join(f'<stop offset="{o}" stop-color="{c}" stop-opacity="{a}"/>' for o, c, a in stops)
    return f'<linearGradient id="{gid}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}">{s}</linearGradient>'


def rad_grad(gid: str, cx: str, cy: str, r: str, stops):
    s = "".join(f'<stop offset="{o}" stop-color="{c}" stop-opacity="{a}"/>' for o, c, a in stops)
    return f'<radialGradient id="{gid}" cx="{cx}" cy="{cy}" r="{r}">{s}</radialGradient>'


def build_sprites():
    sprites = {}

    # 1a. Organic Floating Moss Island A (168x58) — anchor y=0.22 aligns top grass surface with p->y
    sprites["plat_solid_a"] = (
        svg_to_pil(
            f"""<defs>
            {lin_grad("rockA", "0%", "0%", "0%", "100%", [(0, "#8B6F5C", 1), (0.55, "#6E5446", 1), (1, "#4E3A33", 1)])}
            {lin_grad("grassA", "0%", "0%", "0%", "100%", [(0, "#97EB86", 1), (0.45, "#5AC76E", 1), (1, "#339958", 1)])}
            </defs>
            <!-- soft air shadow -->
            <ellipse cx="84" cy="44" rx="68" ry="10" fill="{INK}" opacity="0.16"/>
            <!-- dangling rootlet -->
            <path d="M56 38 C53 45, 58 49, 55 54" fill="none" stroke="#5A4236" stroke-width="2.4" stroke-linecap="round"/>
            <path d="M114 36 C117 42, 113 46, 116 50" fill="none" stroke="#5A4236" stroke-width="2" stroke-linecap="round"/>
            <!-- asymmetric faceted rocky belly -->
            <path d="M14 19 L154 19 C152 28, 140 37, 124 41 C106 46, 94 49, 76 46 C54 42, 42 44, 28 36 C18 30, 15 24, 14 19 Z"
                  fill="url(#rockA)" stroke="{INK}" stroke-width="2.6" stroke-linejoin="round"/>
            <!-- warm underside rock facet highlights -->
            <path d="M30 27 L52 38 L78 34 L106 41 L132 31" fill="none" stroke="#45332C" stroke-width="1.8" stroke-linecap="round" opacity="0.55"/>
            <ellipse cx="44" cy="31" rx="5.5" ry="3.2" fill="#A58873" opacity="0.5"/>
            <ellipse cx="118" cy="33" rx="6.5" ry="3.4" fill="#A58873" opacity="0.45"/>
            <!-- overhanging grassy turf with soft scallops -->
            <path d="M8 17 C8 10, 18 7, 36 7 L132 7 C150 7, 160 10, 160 17
                     C159 23, 150 25, 143 22 C136 19, 131 27, 121 25 C112 23, 107 20, 99 24
                     C90 28, 81 24, 73 21 C65 18, 57 27, 46 25 C36 23, 32 19, 24 22 C15 25, 8 22, 8 17 Z"
                  fill="url(#grassA)" stroke="{INK}" stroke-width="2.6" stroke-linejoin="round"/>
            <!-- sunlit meadow top rim -->
            <path d="M18 11.5 C52 10, 116 10, 150 11.5" fill="none" stroke="#EAFFCC" stroke-width="2.6" stroke-linecap="round" opacity="0.88"/>
            <!-- tiny grass blade & clover accents -->
            <path d="M26 7 L23 2 M30 7 L31 3" fill="none" stroke="#5AC76E" stroke-width="2.2" stroke-linecap="round"/>
            <circle cx="42" cy="14" r="2.2" fill="#FFF4B8"/>
            <circle cx="128" cy="15" r="2.0" fill="#FFB8C9"/>
            <circle cx="133" cy="13" r="1.6" fill="#FFF4B8"/>
            """,
            168, 58,
        ),
        0.5, 0.22,
    )

    # 1b. Organic Floating Moss Island B (168x58) — distinct silhouette & pebbles
    sprites["plat_solid_b"] = (
        svg_to_pil(
            f"""<defs>
            {lin_grad("rockB", "0%", "0%", "0%", "100%", [(0, "#947763", 1), (0.6, "#725748", 1), (1, "#4E3A33", 1)])}
            {lin_grad("grassB", "0%", "0%", "0%", "100%", [(0, "#A4EE8A", 1), (0.48, "#5ECC72", 1), (1, "#32995A", 1)])}
            </defs>
            <ellipse cx="84" cy="44" rx="66" ry="9.5" fill="{INK}" opacity="0.16"/>
            <path d="M84 44 C82 49, 86 52, 83 56" fill="none" stroke="#5A4236" stroke-width="2.4" stroke-linecap="round"/>
            <path d="M16 19 L152 19 C150 27, 143 34, 130 37 C116 40, 108 47, 88 47 C68 47, 56 40, 40 39 C26 38, 17 29, 16 19 Z"
                  fill="url(#rockB)" stroke="{INK}" stroke-width="2.6" stroke-linejoin="round"/>
            <path d="M34 29 L64 36 L92 31 L122 36" fill="none" stroke="#45332C" stroke-width="1.8" stroke-linecap="round" opacity="0.5"/>
            <circle cx="90" cy="38" r="3.4" fill="#AA8E79" opacity="0.5"/>
            <path d="M9 17 C9 10, 19 7, 36 7 L132 7 C149 7, 159 10, 159 17
                     C159 23, 148 24, 140 21 C132 18, 124 25, 114 23 C104 21, 98 27, 86 25
                     C75 23, 69 19, 60 23 C50 27, 40 24, 32 21 C22 18, 11 24, 9 17 Z"
                  fill="url(#grassB)" stroke="{INK}" stroke-width="2.6" stroke-linejoin="round"/>
            <path d="M20 11.5 C58 10, 112 10, 148 11.5" fill="none" stroke="#EAFFCC" stroke-width="2.6" stroke-linecap="round" opacity="0.88"/>
            <path d="M138 7 L141 2.5" fill="none" stroke="#5ECC72" stroke-width="2.2" stroke-linecap="round"/>
            <circle cx="64" cy="14" r="2.2" fill="#FFF4B8"/>
            <circle cx="96" cy="13.5" r="2.0" fill="#B5E8FF"/>
            """,
            168, 58,
        ),
        0.5, 0.22,
    )

    # 2. Moving Platform (168x52) — Sculpted Cloud-Raft with warm golden wind-ribbons
    sprites["plat_moving"] = (
        svg_to_pil(
            f"""<defs>
            {lin_grad("cloud", "0%", "0%", "0%", "100%", [(0, "#FFFFFF", 1), (0.58, "#E6F3FF", 1), (1, "#B2D5F8", 1)])}
            </defs>
            <ellipse cx="84" cy="39" rx="68" ry="9" fill="#2A4A7A" opacity="0.18"/>
            <!-- golden breeze pennants on left and right -->
            <path d="M18 19 L4 15 L9 21 L3 25 L18 25 Z" fill="#FFD166" stroke="{INK}" stroke-width="2.0" stroke-linejoin="round"/>
            <path d="M150 19 L164 15 L159 21 L165 25 L150 25 Z" fill="#FFD166" stroke="{INK}" stroke-width="2.0" stroke-linejoin="round"/>
            <!-- fluffy sculpted cloud body -->
            <path d="M16 24 C10 22, 10 13, 19 11 C24 6, 36 6, 44 10 C54 4, 72 4, 84 9 C96 4, 114 4, 124 10 C132 6, 144 6, 149 11 C158 13, 158 22, 152 24
                     C155 31, 146 37, 134 35 C124 39, 108 38, 98 35 C89 39, 79 39, 70 35 C60 38, 44 39, 34 35 C22 37, 13 31, 16 24 Z"
                  fill="url(#cloud)" stroke="{INK}" stroke-width="2.5" stroke-linejoin="round"/>
            <!-- soft top crest highlights -->
            <path d="M26 13 C42 9, 64 9, 80 12" fill="none" stroke="#FFFFFF" stroke-width="2.6" stroke-linecap="round"/>
            <path d="M92 12 C110 9, 132 9, 144 13" fill="none" stroke="#FFFFFF" stroke-width="2.6" stroke-linecap="round"/>
            <!-- subtle sky-blue directional chevron dots -->
            <path d="M52 22 L47 25.5 L52 29" fill="none" stroke="#5590D9" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
            <path d="M116 22 L121 25.5 L116 29" fill="none" stroke="#5590D9" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
            <circle cx="84" cy="25.5" r="2.6" fill="#FFD166" stroke="{INK}" stroke-width="1.3"/>
            """,
            168, 52,
        ),
        0.5, 0.22,
    )

    # 3. Crumble Platform (168x54) — Fissured Terracotta Sandstone Ledge
    sprites["plat_crumble"] = (
        svg_to_pil(
            f"""<defs>
            {lin_grad("terra", "0%", "0%", "0%", "100%", [(0, "#F7C39B", 1), (0.48, "#DE8763", 1), (1, "#9B4E3C", 1)])}
            </defs>
            <ellipse cx="84" cy="42" rx="64" ry="8.5" fill="{INK}" opacity="0.16"/>
            <!-- falling tiny pebble accents below -->
            <circle cx="52" cy="44" r="2.8" fill="#C46B50" stroke="{INK}" stroke-width="1.6"/>
            <circle cx="114" cy="46" r="2.2" fill="#DE8763" stroke="{INK}" stroke-width="1.5"/>
            <!-- jagged weathered sandstone slab -->
            <path d="M10 15 C11 9, 20 7, 34 7 L79 7 L75 15 L84 19 L89 7 L134 7 C148 7, 157 9, 158 15
                     C159 23, 152 31, 140 34 C126 37, 114 40, 96 38 L86 35 L78 40 C60 40, 44 37, 28 34 C16 31, 9 23, 10 15 Z"
                  fill="url(#terra)" stroke="{INK}" stroke-width="2.6" stroke-linejoin="round"/>
            <!-- sunlit sandstone top edge broken at fault -->
            <path d="M18 11 L70 11 M93 11 L150 11" fill="none" stroke="#FFE9D6" stroke-width="2.4" stroke-linecap="round" opacity="0.86"/>
            <!-- deep jagged central fault crack -->
            <path d="M81 7 L75 16 L85 21 L78 30 L82 37" fill="none" stroke="{INK}" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"/>
            <path d="M44 8 L47 16 L41 22" fill="none" stroke="{INK}" stroke-width="1.8" stroke-linecap="round" opacity="0.65"/>
            <path d="M124 35 L120 26 L127 21" fill="none" stroke="{INK}" stroke-width="1.8" stroke-linecap="round" opacity="0.65"/>
            """,
            168, 54,
        ),
        0.5, 0.22,
    )

    # 4. Spring Base Platform (168x54) — Warm Hand-Carved Timber & Brass Deck
    sprites["plat_spring"] = (
        svg_to_pil(
            f"""<defs>
            {lin_grad("wood", "0%", "0%", "0%", "100%", [(0, "#F0B46B", 1), (0.48, "#C77D3E", 1), (1, "#824926", 1)])}
            </defs>
            <ellipse cx="84" cy="42" rx="66" ry="8.5" fill="{INK}" opacity="0.16"/>
            <!-- timber plank island -->
            <path d="M11 16 C11 9, 20 7, 36 7 L132 7 C148 7, 157 9, 157 16
                     C157 25, 148 34, 130 36 C106 39, 62 39, 38 36 C20 34, 11 25, 11 16 Z"
                  fill="url(#wood)" stroke="{INK}" stroke-width="2.6" stroke-linejoin="round"/>
            <!-- sunlit wood rim & grain -->
            <path d="M20 11.5 L148 11.5" fill="none" stroke="#FFF0C4" stroke-width="2.4" stroke-linecap="round" opacity="0.82"/>
            <path d="M28 21 C54 19, 88 22, 118 20" fill="none" stroke="#8F5129" stroke-width="1.6" stroke-linecap="round" opacity="0.55"/>
            <path d="M42 29 C72 31, 108 28, 136 30" fill="none" stroke="#8F5129" stroke-width="1.6" stroke-linecap="round" opacity="0.55"/>
            <!-- brass corner rivets -->
            <circle cx="24" cy="21" r="3" fill="#FFD166" stroke="{INK}" stroke-width="1.6"/>
            <circle cx="144" cy="21" r="3" fill="#FFD166" stroke="{INK}" stroke-width="1.6"/>
            """,
            168, 54,
        ),
        0.5, 0.22,
    )

    # 5. Spring Coil & Cozy Coral-Gold Bounce Cushion
    sprites["spring_coil"] = (
        svg_to_pil(
            f"""<path d="M14 29 L42 24 L14 19 L42 14 L14 9 L42 4" fill="none" stroke="{INK}" stroke-width="7.8" stroke-linecap="round" stroke-linejoin="round"/>
            <path d="M14 29 L42 24 L14 19 L42 14 L14 9 L42 4" fill="none" stroke="#F4D37E" stroke-width="3.8" stroke-linecap="round" stroke-linejoin="round"/>
            """,
            56, 32,
        ),
        0.5, 1.0,
    )

    sprites["spring_cap"] = (
        svg_to_pil(
            f"""<defs>
            {lin_grad("scap", "0%", "0%", "0%", "100%", [(0, "#FF9B82", 1), (0.55, "#EA5F52", 1), (1, "#B03936", 1)])}
            </defs>
            <rect x="3" y="3" width="70" height="17" rx="8.5" fill="url(#scap)" stroke="{INK}" stroke-width="2.5"/>
            <path d="M12 7.2 L64 7.2" stroke="#FFE9DF" stroke-width="2.5" stroke-linecap="round" opacity="0.9"/>
            <circle cx="22" cy="13" r="2.2" fill="#FFE6B8" opacity="0.75"/>
            <circle cx="54" cy="13" r="2.2" fill="#FFE6B8" opacity="0.75"/>
            """,
            76, 23,
        ),
        0.5, 0.85,
    )

    # 6. Crumble Shards
    sprites["shard_a"] = (
        svg_to_pil(
            f"""<path d="M4 9 L23 4 L29 17 L15 25 L5 19 Z" fill="#DE8763" stroke="{INK}" stroke-width="2.2" stroke-linejoin="round"/>
            <path d="M8 10 L21 7" stroke="#FFE9D6" stroke-width="2" stroke-linecap="round" opacity="0.8"/>
            """,
            32, 28,
        ),
        0.5, 0.5,
    )
    sprites["shard_b"] = (
        svg_to_pil(
            f"""<path d="M6 6 L27 9 L23 24 L8 21 Z" fill="#9B4E3C" stroke="{INK}" stroke-width="2.2" stroke-linejoin="round"/>
            <path d="M10 9 L22 11" stroke="#F7C39B" stroke-width="1.8" stroke-linecap="round" opacity="0.75"/>
            """,
            32, 28,
        ),
        0.5, 0.5,
    )

    # 7. Collectible Sunstone Star-Drop Gem (52x52)
    sprites["gem"] = (
        svg_to_pil(
            f"""<defs>
            {lin_grad("g1", "0%", "0%", "100%", "100%", [(0, "#FFF9CE", 1), (0.45, "#FFD046", 1), (1, "#E87A24", 1)])}
            </defs>
            <path d="M26 4 C29 13, 39 23, 48 26 C39 29, 29 39, 26 48 C23 39, 13 29, 4 26 C13 23, 23 13, 26 4 Z"
                  fill="url(#g1)" stroke="{INK}" stroke-width="2.6" stroke-linejoin="round"/>
            <polygon points="26,11 33,26 26,41 19,26" fill="#FFFBE0" opacity="0.62"/>
            <circle cx="22" cy="19" r="2.6" fill="#FFFFFF" opacity="0.92"/>
            """,
            52, 52,
        ),
        0.5, 0.5,
    )

    # 8. Hero Sprout Leaf Crown (60x48) — anchor at bottom center (0.5, 0.92) so it springs from head!
    sprites["sprout_leaf"] = (
        svg_to_pil(
            f"""<defs>
            {lin_grad("lf1", "0%", "100%", "100%", "0%", [(0, "#3AA65B", 1), (1, "#9BF07F", 1)])}
            {lin_grad("lf2", "100%", "100%", "0%", "0%", [(0, "#2D8A4E", 1), (1, "#82E06E", 1)])}
            </defs>
            <!-- curved stem -->
            <path d="M30 44 C30 34, 29 26, 30 20" fill="none" stroke="{INK}" stroke-width="5.2" stroke-linecap="round"/>
            <path d="M30 44 C30 34, 29 26, 30 20" fill="none" stroke="#62CC6A" stroke-width="2.4" stroke-linecap="round"/>
            <!-- left leaf -->
            <path d="M29 24 C18 23, 8 16, 7 8 C17 8, 26 14, 29 24 Z" fill="url(#lf2)" stroke="{INK}" stroke-width="2.4" stroke-linejoin="round"/>
            <path d="M12 11 C18 14, 23 17, 27 21" fill="none" stroke="#D7FFBF" stroke-width="1.5" stroke-linecap="round" opacity="0.75"/>
            <!-- right larger leaf -->
            <path d="M30 23 C33 11, 44 5, 54 6 C52 16, 42 24, 30 23 Z" fill="url(#lf1)" stroke="{INK}" stroke-width="2.4" stroke-linejoin="round"/>
            <path d="M33 20 C39 14, 45 10, 50 9" fill="none" stroke="#E5FFCF" stroke-width="1.6" stroke-linecap="round" opacity="0.82"/>
            """,
            60, 48,
        ),
        0.5, 0.90,
    )

    # 9. Cute Mochi Expressions
    sprites["eye_open"] = (
        svg_to_pil(
            f"""<ellipse cx="14" cy="14" rx="5.5" ry="6.6" fill="{INK}"/>
            <circle cx="12.0" cy="11.2" r="2.3" fill="#FFFDF7"/>
            <circle cx="15.8" cy="16.2" r="1.1" fill="#FFFDF7" opacity="0.7"/>
            """,
            28, 28,
        ),
        0.5, 0.5,
    )
    sprites["eye_happy"] = (
        svg_to_pil(
            f"""<path d="M6 17 C10 9, 18 9, 22 17" fill="none" stroke="{INK}" stroke-width="3.6" stroke-linecap="round"/>""",
            28, 28,
        ),
        0.5, 0.5,
    )
    sprites["eye_effort"] = (
        svg_to_pil(
            f"""<ellipse cx="14" cy="14" rx="6.0" ry="4.5" fill="{INK}"/>
            <circle cx="12.0" cy="12.5" r="1.8" fill="#FFFDF7"/>
            """,
            28, 28,
        ),
        0.5, 0.5,
    )
    sprites["eye_blink"] = (
        svg_to_pil(
            f"""<path d="M6 14 C10 17, 18 17, 22 14" fill="none" stroke="{INK}" stroke-width="3.4" stroke-linecap="round"/>""",
            28, 28,
        ),
        0.5, 0.5,
    )
    sprites["eye_angry"] = (
        svg_to_pil(
            f"""<path d="M5 11 L23 11 A9 9 0 0 1 5 11 Z" fill="{INK}"/>
            <path d="M4 9.5 L24 9.5" stroke="{INK}" stroke-width="3.4" stroke-linecap="round"/>
            <circle cx="12.2" cy="14.2" r="2.0" fill="#FFFDF7"/>""",
            28, 28,
        ),
        0.5, 0.5,
    )
    sprites["pickup_chili"] = (
        svg_to_pil(
            f"""<defs>
            {lin_grad("ch1", "0%", "0%", "100%", "100%", [(0, "#FF8A3D", 1), (0.55, "#F24438", 1), (1, "#B8252A", 1)])}
            </defs>
            <path d="M29 12 C33 7, 39 8, 41 12" fill="none" stroke="{INK}" stroke-width="4.2" stroke-linecap="round"/>
            <path d="M29 12 C33 7, 39 8, 41 12" fill="none" stroke="#52C462" stroke-width="2.2" stroke-linecap="round"/>
            <path d="M22 14 C31 11, 39 18, 36 29 C32 40, 18 46, 9 43 C15 39, 19 32, 18 24 C17 19, 18 15, 22 14 Z"
                  fill="url(#ch1)" stroke="{INK}" stroke-width="2.6" stroke-linejoin="round"/>
            <path d="M25 18 C29 20, 31 26, 28 32" fill="none" stroke="#FFD699" stroke-width="2.2" stroke-linecap="round" opacity="0.82"/>
            <ellipse cx="27" cy="14" rx="5.5" ry="3.2" fill="#52C462" stroke="{INK}" stroke-width="2.0"/>""",
            52, 52,
        ),
        0.5, 0.5,
    )
    sprites["pickup_shield"] = (
        svg_to_pil(
            f"""<defs>
            {lin_grad("sh1", "0%", "0%", "100%", "100%", [(0, "#FFF4A8", 1), (0.55, "#F9B83C", 1), (1, "#D87A1F", 1)])}
            </defs>
            <path d="M26 7 L42 13 L41 27 C40 37, 33 43, 26 46 C19 43, 12 37, 11 27 L10 13 Z"
                  fill="url(#sh1)" stroke="{INK}" stroke-width="2.6" stroke-linejoin="round"/>
            <path d="M26 13 L36 17 L35 26 C34 33, 30 37, 26 39 C22 37, 18 33, 17 26 L16 17 Z"
                  fill="#FFF9DC" opacity="0.48"/>
            <path d="M18 19 C22 15, 29 14, 34 17" fill="none" stroke="#FFFFFF" stroke-width="2.2" stroke-linecap="round" opacity="0.85"/>""",
            52, 52,
        ),
        0.5, 0.5,
    )
    sprites["shield_bubble"] = (
        svg_to_pil(
            f"""<defs>
            {rad_grad("sb1", "50%", "50%", "50%", [(0, "#FFFCE8", 0.06), (0.72, "#FFE98A", 0.16), (0.94, "#FFD24C", 0.52), (1, "#FFFDF5", 0.0)])}
            </defs>
            <circle cx="42" cy="42" r="37" fill="url(#sb1)" stroke="#FFE57F" stroke-width="2.6" opacity="0.95"/>
            <circle cx="42" cy="42" r="38" fill="none" stroke="{INK}" stroke-width="1.6" opacity="0.32"/>
            <path d="M21 26 C26 17, 36 13, 45 14" fill="none" stroke="#FFFFFF" stroke-width="3.2" stroke-linecap="round" opacity="0.82"/>
            <circle cx="17" cy="33" r="2.2" fill="#FFFFFF" opacity="0.72"/>""",
            84, 84,
        ),
        0.5, 0.5,
    )
    sprites["ico_heart"] = (
        svg_to_pil(
            f"""<defs>
            {lin_grad("ht1", "0%", "0%", "0%", "100%", [(0, "#FF857D", 1), (0.55, "#F24B4B", 1), (1, "#C62B34", 1)])}
            </defs>
            <path d="M18 31 C11 26, 5 20, 5 13.5 C5 9.2, 8.4 6, 12.6 6 C15.2 6, 17 7.4, 18 9.2 C19 7.4, 20.8 6, 23.4 6 C27.6 6, 31 9.2, 31 13.5 C31 20, 25 26, 18 31 Z"
                  fill="url(#ht1)" stroke="{INK}" stroke-width="2.4" stroke-linejoin="round"/>
            <path d="M10 12.5 C10.8 10, 13.2 9, 15 10.2" fill="none" stroke="#FFF4F2" stroke-width="2.0" stroke-linecap="round" opacity="0.85"/>""",
            36, 36,
        ),
        0.5, 0.5,
    )
    sprites["ico_heart_empty"] = (
        svg_to_pil(
            f"""<path d="M18 31 C11 26, 5 20, 5 13.5 C5 9.2, 8.4 6, 12.6 6 C15.2 6, 17 7.4, 18 9.2 C19 7.4, 20.8 6, 23.4 6 C27.6 6, 31 9.2, 31 13.5 C31 20, 25 26, 18 31 Z"
                  fill="#3A2D54" fill-opacity="0.55" stroke="{INK}" stroke-width="2.2" stroke-linejoin="round" opacity="0.68"/>""",
            36, 36,
        ),
        0.5, 0.5,
    )
    sprites["cheek"] = (
        svg_to_pil(
            f"""<ellipse cx="14" cy="14" rx="8.5" ry="5.0" fill="#FF7D73" opacity="0.62"/>""",
            28, 28,
        ),
        0.5, 0.5,
    )
    sprites["mouth_smile"] = (
        svg_to_pil(
            f"""<path d="M8 12 C11 17, 17 17, 20 12" fill="none" stroke="{INK}" stroke-width="2.8" stroke-linecap="round"/>""",
            28, 28,
        ),
        0.5, 0.5,
    )
    sprites["mouth_o"] = (
        svg_to_pil(
            f"""<ellipse cx="14" cy="14" rx="3.4" ry="4.2" fill="#EA5F52" stroke="{INK}" stroke-width="2.2"/>""",
            28, 28,
        ),
        0.5, 0.5,
    )

    # 10. Soft Particles, Ambient Pollen & Glows
    sprites["soft_glow"] = (
        svg_to_pil(
            f"""<defs>{rad_grad("rg", "50%", "50%", "50%", [(0, "#FFFFFF", 1), (0.35, "#FFFFFF", 0.55), (1, "#FFFFFF", 0)])}</defs>
            <circle cx="48" cy="48" r="46" fill="url(#rg)"/>""",
            96, 96,
        ),
        0.5, 0.5,
    )
    sprites["puff"] = (
        svg_to_pil(
            f"""<defs>{rad_grad("pf", "50%", "50%", "50%", [(0, "#FFFFFF", 0.94), (0.62, "#FFFFFF", 0.65), (1, "#FFFFFF", 0)])}</defs>
            <circle cx="24" cy="24" r="20" fill="url(#pf)"/>""",
            48, 48,
        ),
        0.5, 0.5,
    )
    sprites["spark"] = (
        svg_to_pil(
            f"""<path d="M18 2 L21.5 14.5 L34 18 L21.5 21.5 L18 34 L14.5 21.5 L2 18 L14.5 14.5 Z" fill="#FFFFFF"/>""",
            36, 36,
        ),
        0.5, 0.5,
    )
    sprites["ring"] = (
        svg_to_pil(
            f"""<circle cx="48" cy="48" r="40" fill="none" stroke="#FFFFFF" stroke-width="5.5" opacity="0.9"/>""",
            96, 96,
        ),
        0.5, 0.5,
    )

    # 11. Crisp UI Icons
    sprites["ico_pause"] = (
        svg_to_pil(
            f"""<rect x="13" y="10" width="8" height="28" rx="3.5" fill="#FFFFFF"/>
            <rect x="27" y="10" width="8" height="28" rx="3.5" fill="#FFFFFF"/>""",
            48, 48,
        ),
        0.5, 0.5,
    )
    sprites["ico_play"] = (
        svg_to_pil(
            f"""<path d="M15 11 C15 9.5, 16.6 8.8, 17.8 9.6 L36 22.4 C37.2 23.2, 37.2 24.8, 36 25.6 L17.8 38.4 C16.6 39.2, 15 38.5, 15 37 Z" fill="#FFFFFF"/>""",
            48, 48,
        ),
        0.5, 0.5,
    )
    sprites["ico_sound_on"] = (
        svg_to_pil(
            f"""<path d="M9 19 L17 19 L26 11 L26 37 L17 29 L9 29 Z" fill="#FFFFFF" stroke="#FFFFFF" stroke-width="2" stroke-linejoin="round"/>
            <path d="M31 18 C34.5 21, 34.5 27, 31 30" fill="none" stroke="#FFFFFF" stroke-width="3" stroke-linecap="round"/>
            <path d="M35.5 13.5 C41 19, 41 29, 35.5 34.5" fill="none" stroke="#FFFFFF" stroke-width="3" stroke-linecap="round"/>""",
            48, 48,
        ),
        0.5, 0.5,
    )
    sprites["ico_sound_off"] = (
        svg_to_pil(
            f"""<path d="M9 19 L17 19 L26 11 L26 37 L17 29 L9 29 Z" fill="#FFFFFF" stroke="#FFFFFF" stroke-width="2" stroke-linejoin="round" opacity="0.65"/>
            <line x1="31" y1="18" x2="40" y2="30" stroke="#FFFFFF" stroke-width="3.2" stroke-linecap="round"/>
            <line x1="40" y1="18" x2="31" y2="30" stroke="#FFFFFF" stroke-width="3.2" stroke-linecap="round"/>""",
            48, 48,
        ),
        0.5, 0.5,
    )
    return sprites


def build_cosmetics():
    """Slice the wearable row of the Mochi Adventure sheet into atlas sprites."""
    if not os.path.exists(SHEET_PATH):
        print(f"WARN: cosmetic sheet not found at {SHEET_PATH}; skipping")
        return {}

    sheet = Image.open(SHEET_PATH).convert("RGBA")
    alpha = np.array(sheet)[:, :, 3]
    rows = (alpha > 16).sum(1)

    bands = []
    in_band = False
    for y, v in enumerate(rows):
        if v > 0 and not in_band:
            start = y
            in_band = True
        elif v == 0 and in_band:
            bands.append((start, y - 1))
            in_band = False
    if in_band:
        bands.append((start, len(rows) - 1))
    if len(bands) < 5:
        print(f"WARN: expected >=5 sprite bands, found {len(bands)}; skipping cosmetics")
        return {}

    y0, y1 = bands[4]
    cols = (alpha[y0:y1 + 1] > 16).sum(0)
    spans = []
    in_span = False
    for x, v in enumerate(cols):
        if v > 0 and not in_span:
            start = x
            in_span = True
        elif v == 0 and in_span:
            spans.append((start, x - 1))
            in_span = False
    if in_span:
        spans.append((start, len(cols) - 1))

    if len(spans) != len(COSMETIC_NAMES):
        print(f"WARN: cosmetic row has {len(spans)} pieces, expected {len(COSMETIC_NAMES)}")

    sprites = {}
    for name, (x0, x1) in zip(COSMETIC_NAMES, spans):
        strip = alpha[y0:y1 + 1, x0:x1 + 1]
        ys = np.where(strip.max(1) > 16)[0]
        ty0, ty1 = y0 + ys.min(), y0 + ys.max()
        crop = sheet.crop((x0, ty0, x1 + 1, ty1 + 1))
        sprites[name] = (crop, 0.5, 0.5)
    print(f"Built {len(sprites)} cosmetic sprites from {os.path.basename(SHEET_PATH)}")
    return sprites


# Wave-1/2 platform + pickup sprites: trimmed, width-normalized PNGs.
# Sources: tools/extract_platforms.py output (art/src_platforms/) and
# AI-generated transparent PNGs in art/incoming/ (see extract_platforms.py).
ART_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "art")
PNG_SPRITES = [
    # name, path (relative to art/), target width px, anchor x, anchor y
    ("plat_snow",        "incoming/plat_snow.png",                168, 0.5, 0.22),
    ("plat_frost",       "incoming/plat_ice.png",                 168, 0.5, 0.22),
    ("plat_phase",       "incoming/plat_phase.png",               168, 0.5, 0.22),
    ("plat_phase_ghost", "incoming/plat_phase_ghost.png",         168, 0.5, 0.22),
    ("plat_elev",        "src_platforms/sheetparttwo_25.png",     168, 0.5, 0.30),
    ("plat_bell",        "src_platforms/sheetparttwo_22.png",     168, 0.5, 0.38),
    ("plat_crystal",     "src_platforms/sheetparttwo_20.png",     168, 0.5, 0.30),
    ("plat_lava",        "src_platforms/sheetparttwo_34.png",     168, 0.5, 0.22),
    ("plat_chevron",     "src_platforms/sheetparttwo_29.png",     168, 0.5, 0.22),
    ("star_bumper",      "incoming/star_bumper.png",               72, 0.5, 0.50),
    ("pickup_magnet",    "magnet_pickup.png",                      52, 0.5, 0.50),
    ("pickup_coin",      "incoming/coin.png",                      52, 0.5, 0.50),
    ("hazard_shard",     "incoming/hazard_shard.png",              44, 0.5, 0.50),
    ("mochi_rose",       "incoming/mochi_rose.png",                72, 0.5, 0.50),
    ("mochi_mint",       "incoming/mochi_mint.png",                72, 0.5, 0.50),
    ("mochi_lavender",   "incoming/mochi_lavender.png",            72, 0.5, 0.50),
    # Seasonal theme tiles (tools/extract_seasons.py from ~/games season sheets)
    ("plat_blossom",     "src_seasons/st_spring_11.png",          168, 0.5, 0.25),
    ("plat_autumn",      "src_seasons/st_autumn_09.png",          168, 0.5, 0.25),
    ("plat_monsoon",     "src_seasons/p2_monsoon_02.png",         168, 0.5, 0.25),
    ("plat_desert",      "src_seasons/p2_desert_04.png",          168, 0.5, 0.25),
    ("plat_volcanic",    "src_seasons/p2_volcanic_03.png",        168, 0.5, 0.25),
    ("plat_forest",      "src_seasons/p2_forest_01.png",          168, 0.5, 0.25),
    ("plat_ruins",       "src_seasons/p2_ruins_02.png",           168, 0.5, 0.25),
    ("plat_celestial",   "src_seasons/p2_celestial_01.png",       168, 0.5, 0.25),
    ("plat_crystal2",    "src_seasons/p2_crystal_00.png",         168, 0.5, 0.25),
    ("plat_cactus",      "incoming/plat_cactus.png",              168, 0.5, 0.25),
    ("plat_obsidian",    "incoming/plat_obsidian.png",            168, 0.5, 0.25),
    ("plat_canopy",      "incoming/plat_canopy.png",              168, 0.5, 0.25),
    ("plat_column",      "incoming/plat_column.png",              168, 0.5, 0.25),
    ("plat_waterfall2",  "incoming/plat_waterfall2.png",          168, 0.5, 0.25),
    ("plat_portalring",  "incoming/plat_portalring.png",          168, 0.5, 0.25),
    ("treasure_chest",   "incoming/treasure_chest.png",            52, 0.5, 0.50),
    ("portal_disc",      "incoming/portal_disc.png",               56, 0.5, 0.50),
    ("gust_swirl",       "incoming/gust_swirl.png",                64, 0.5, 0.50),
    ("moon_token",       "incoming/moon_token.png",                44, 0.5, 0.50),
]


def _trim_resize(path, target_w):
    im = Image.open(path).convert("RGBA")
    a = np.array(im)[:, :, 3]
    ys, xs = np.where(a > 16)
    if len(xs) == 0:
        return im
    im = im.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))
    if im.size[0] != target_w:
        th = max(1, round(im.size[1] * target_w / im.size[0]))
        im = im.resize((target_w, th), Image.Resampling.LANCZOS)
    return im


def build_png_sprites():
    sprites, missing = {}, []
    for name, rel, tw, ax, ay in PNG_SPRITES:
        path = os.path.join(ART_DIR, rel)
        if not os.path.exists(path):
            missing.append(name)
            continue
        sprites[name] = (_trim_resize(path, tw), ax, ay)
    if missing:
        print(f"WARN: missing PNG sprite sources: {', '.join(missing)}")
    print(f"Built {len(sprites)} PNG platform/pickup sprites")
    return sprites


def premultiply(im: Image.Image) -> Image.Image:
    arr = np.array(im, dtype=np.float32)
    a = arr[:, :, 3:4] / 255.0
    arr[:, :, :3] = np.clip(arr[:, :, :3] * a, 0.0, 255.0)
    return Image.fromarray(arr.astype(np.uint8), "RGBA")


def pack_atlas(sprites):
    AW, AH = 1024, 1024
    pad = 5
    atlas = Image.new("RGBA", (AW, AH), (0, 0, 0, 0))
    items = sorted(sprites.items(), key=lambda kv: -kv[1][0].height)
    x, y, row_h = pad, pad, 0
    meta = []
    for name, (im, ax, ay) in items:
        im = premultiply(im)
        w, h = im.size
        if x + w + pad > AW:
            x = pad
            y += row_h + pad
            row_h = 0
        assert y + h + pad <= AH, f"Atlas overflow on {name}"
        atlas.paste(im, (x, y))
        u0, v0 = x / AW, y / AH
        u1, v1 = (x + w) / AW, (y + h) / AH
        meta.append((name, u0, v0, u1, v1, w, h, ax, ay))
        x += w + pad
        if h > row_h:
            row_h = h

    atlas.save(os.path.join(OUT_DIR, "atlas.png"))
    with open(os.path.join(OUT_DIR, "atlas.txt"), "w") as f:
        f.write(f"{AW} {AH} {len(meta)}\n")
        for m in meta:
            f.write(f"{m[0]} {m[1]:.6f} {m[2]:.6f} {m[3]:.6f} {m[4]:.6f} {m[5]} {m[6]} {m[7]:.3f} {m[8]:.3f}\n")
    print(f"Built atlas.png ({len(meta)} sprites)")


def build_paper():
    S = 256
    rng = np.random.default_rng(42)
    base = rng.normal(0.5, 0.055, (S, S)).astype(np.float32)
    img = Image.fromarray(np.clip(base * 255.0, 0, 255).astype(np.uint8), "L")
    img = img.filter(ImageFilter.GaussianBlur(1.1))
    arr = np.array(img, dtype=np.uint8)
    rgba = np.stack([arr, arr, arr, np.full_like(arr, 255)], axis=-1)
    Image.fromarray(rgba, "RGBA").save(os.path.join(OUT_DIR, "paper.png"))
    print("Built seamless paper.png")


def build_font():
    font_path = "/usr/share/fonts/Adwaita/AdwaitaSans-Regular.ttf"
    px_size = 56
    if os.path.exists(font_path):
        font = ImageFont.truetype(font_path, px_size)
        try:
            font.set_variation_by_name("ExtraBold")
        except Exception:
            pass
    else:
        font = ImageFont.truetype("/usr/share/fonts/liberation/LiberationSans-Bold.ttf", px_size)

    W, H = 1024, 1024
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(im)
    x, y, row_h = 6, 6, 0
    glyphs = []
    for code in range(32, 127):
        ch = chr(code)
        bbox = font.getbbox(ch)
        gw = max(1, bbox[2] - bbox[0] + 8)
        gh = max(1, bbox[3] - bbox[1] + 8)
        adv = font.getlength(ch)
        if x + gw + 6 > W:
            x = 6
            y += row_h + 6
            row_h = 0
        draw.text((x + 4 - bbox[0], y + 4 - bbox[1]), ch, font=font, fill=(255, 255, 255, 255))
        glyphs.append((
            code,
            x / W, y / H, (x + gw) / W, (y + gh) / H,
            float(gw), float(gh),
            float(bbox[0] - 4), float(bbox[1] - 4),
            float(adv),
        ))
        x += gw + 6
        if gh > row_h:
            row_h = gh

    arr = np.array(im, dtype=np.uint8)
    a = arr[:, :, 3]
    arr[:, :, 0] = a
    arr[:, :, 1] = a
    arr[:, :, 2] = a
    Image.fromarray(arr, "RGBA").save(os.path.join(OUT_DIR, "font.png"))
    with open(os.path.join(OUT_DIR, "font.txt"), "w") as f:
        f.write(f"{W} {H} {float(px_size):.1f} {len(glyphs)}\n")
        for g in glyphs:
            f.write(
                f"{g[0]} {g[1]:.6f} {g[2]:.6f} {g[3]:.6f} {g[4]:.6f} "
                f"{g[5]:.1f} {g[6]:.1f} {g[7]:.1f} {g[8]:.1f} {g[9]:.2f}\n"
            )
    print(f"Built AdwaitaSans ExtraBold font.png ({len(glyphs)} glyphs)")


if __name__ == "__main__":
    sprites = build_sprites()
    sprites.update(build_cosmetics())
    sprites.update(build_png_sprites())
    pack_atlas(sprites)
    build_paper()
    build_font()
