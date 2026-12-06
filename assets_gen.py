"""Generate crisp local SVG produce illustrations and sample raster photos for CV testing."""
from __future__ import annotations

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from .config import STATIC_DIR

IMG_DIR = STATIC_DIR / "images"

PRODUCE_SVGS: dict[str, str] = {
    "tomato": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 220">
  <defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#FEF3C7"/><stop offset="100%" stop-color="#FDE68A"/></linearGradient>
  <radialGradient id="tom" cx="38%" cy="35%" r="65%"><stop offset="0%" stop-color="#FF6B5B"/><stop offset="65%" stop-color="#DC2626"/><stop offset="100%" stop-color="#991B1B"/></radialGradient></defs>
  <rect width="320" height="220" rx="18" fill="url(#bg)"/>
  <ellipse cx="160" cy="182" rx="82" ry="14" fill="#00000018"/>
  <circle cx="118" cy="122" r="50" fill="url(#tom)"/>
  <circle cx="192" cy="116" r="56" fill="url(#tom)"/>
  <ellipse cx="174" cy="94" rx="14" ry="8" transform="rotate(-25 174 94)" fill="#FFFFFF44"/>
  <ellipse cx="102" cy="102" rx="11" ry="6" transform="rotate(-25 102 102)" fill="#FFFFFF44"/>
  <path d="M188 60 Q192 42 204 48 Q195 58 212 64 Q194 68 188 76 Q180 65 166 64 Q180 58 176 44 Z" fill="#15803D"/>
  <path d="M116 74 Q120 60 130 64 Q122 72 134 76 Q120 79 116 86 Q110 77 100 76 Q110 71 107 61 Z" fill="#16A34A"/>
</svg>""",
    "onion": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 220">
  <rect width="320" height="220" rx="18" fill="#FCE7F3"/>
  <ellipse cx="160" cy="184" rx="86" ry="13" fill="#00000015"/>
  <path d="M120 62 C126 84 162 96 162 135 C162 162 140 176 116 176 C92 176 70 162 70 135 C70 96 106 84 112 62 Z" fill="#9D174D"/>
  <path d="M204 50 C212 78 250 92 250 134 C250 164 224 178 198 178 C172 178 146 164 146 134 C146 92 184 78 192 50 Z" fill="#BE185D"/>
  <ellipse cx="182" cy="126" rx="14" ry="26" fill="#FFFFFF24"/>
  <path d="M192 50 L198 32 M116 62 L114 44" stroke="#831843" stroke-width="5" stroke-linecap="round"/>
</svg>""",
    "brinjal": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 220">
  <rect width="320" height="220" rx="18" fill="#EDE9FE"/>
  <ellipse cx="160" cy="184" rx="85" ry="13" fill="#00000018"/>
  <path d="M135 66 C168 62 216 98 214 142 C212 170 182 180 152 174 C118 166 98 134 106 100 C112 78 122 68 135 66 Z" fill="#5B21B6"/>
  <ellipse cx="152" cy="116" rx="14" ry="30" transform="rotate(-24 152 116)" fill="#FFFFFF28"/>
  <path d="M116 68 Q134 52 154 66 Q142 78 126 84 Z" fill="#15803D"/>
  <path d="M134 58 C132 42 142 34 152 36" stroke="#166534" stroke-width="7" fill="none" stroke-linecap="round"/>
</svg>""",
    "okra": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 220">
  <rect width="320" height="220" rx="18" fill="#DCFCE7"/>
  <ellipse cx="160" cy="184" rx="90" ry="12" fill="#00000014"/>
  <g transform="rotate(-18 160 115)">
    <path d="M75 110 Q160 88 248 112 Q165 138 75 110 Z" fill="#16A34A"/>
    <path d="M90 132 Q170 112 255 136 Q175 160 90 132 Z" fill="#15803D"/>
    <path d="M84 88 Q165 68 242 90 Q165 110 84 88 Z" fill="#22C55E"/>
  </g>
</svg>""",
    "potato": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 220">
  <rect width="320" height="220" rx="18" fill="#FEF9C3"/>
  <ellipse cx="160" cy="182" rx="88" ry="14" fill="#00000016"/>
  <ellipse cx="122" cy="126" rx="54" ry="38" transform="rotate(-10 122 126)" fill="#CA8A04"/>
  <ellipse cx="198" cy="120" rx="58" ry="42" transform="rotate(14 198 120)" fill="#D97706"/>
  <circle cx="182" cy="108" r="4" fill="#92400E"/><circle cx="215" cy="128" r="3" fill="#92400E"/><circle cx="110" cy="120" r="3.5" fill="#78350F"/>
</svg>""",
    "carrot": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 220">
  <rect width="320" height="220" rx="18" fill="#FFEDD5"/>
  <g transform="rotate(28 160 115)">
    <path d="M95 95 L235 112 L95 130 C82 128 82 97 95 95 Z" fill="#EA580C"/>
    <path d="M90 112 L54 96 M90 112 L48 112 M90 112 L56 128" stroke="#16A34A" stroke-width="6" stroke-linecap="round"/>
  </g>
  <g transform="rotate(14 170 135)">
    <path d="M105 125 L240 140 L105 156 C92 154 92 127 105 125 Z" fill="#F97316"/>
    <path d="M100 140 L68 128 M100 140 L64 142 M100 140 L70 154" stroke="#15803D" stroke-width="5" stroke-linecap="round"/>
  </g>
</svg>""",
    "spinach": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 220">
  <rect width="320" height="220" rx="18" fill="#ECFDF5"/>
  <path d="M150 175 C110 135 90 70 145 50 C190 65 185 130 155 175 Z" fill="#15803D"/>
  <path d="M168 175 C150 130 165 65 215 62 C245 95 215 145 170 175 Z" fill="#22C55E"/>
  <path d="M135 175 C90 148 75 102 105 78 C135 95 145 142 138 175 Z" fill="#16A34A"/>
  <path d="M152 175 L147 72 M170 175 L206 82" stroke="#BBF7D0" stroke-width="3" stroke-linecap="round"/>
</svg>""",
    "banana": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 220">
  <rect width="320" height="220" rx="18" fill="#FEF3C7"/>
  <path d="M78 140 C125 182 215 165 245 86 C230 120 152 146 92 122 Z" fill="#EAB308"/>
  <path d="M92 118 C136 154 218 138 242 64 C228 96 154 120 102 100 Z" fill="#FACC15"/>
  <path d="M240 62 L248 52" stroke="#713F12" stroke-width="7" stroke-linecap="round"/>
</svg>""",
    "mango": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 220">
  <rect width="320" height="220" rx="18" fill="#FFFBEB"/>
  <defs><linearGradient id="mg" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="#F59E0B"/><stop offset="60%" stop-color="#FBBF24"/><stop offset="100%" stop-color="#EA580C"/></linearGradient></defs>
  <path d="M148 64 C198 58 232 95 212 142 C194 176 135 184 112 152 C92 122 108 70 148 64 Z" fill="url(#mg)"/>
  <path d="M152 62 C164 42 192 38 206 52 C186 58 172 62 152 62 Z" fill="#16A34A"/>
</svg>""",
    "drumstick": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 220">
  <rect width="320" height="220" rx="18" fill="#F0FDF4"/>
  <path d="M52 142 L262 72" stroke="#15803D" stroke-width="14" stroke-linecap="round"/>
  <path d="M62 162 L272 92" stroke="#22C55E" stroke-width="12" stroke-linecap="round"/>
  <path d="M48 120 L256 54" stroke="#16A34A" stroke-width="11" stroke-linecap="round"/>
</svg>""",
    "chilli": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 220">
  <rect width="320" height="220" rx="18" fill="#ECFDF5"/>
  <path d="M98 78 C116 128 158 164 218 168 C176 146 144 112 132 72 Z" fill="#16A34A"/>
  <path d="M142 66 C158 116 196 148 248 152 C210 132 180 100 170 62 Z" fill="#DC2626"/>
  <path d="M114 75 L108 55 M156 64 L152 44" stroke="#15803D" stroke-width="5" stroke-linecap="round"/>
</svg>""",
    "rice": """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 220">
  <rect width="320" height="220" rx="18" fill="#FEFCE8"/>
  <path d="M84 118 Q160 198 236 118 Z" fill="#92400E"/>
  <path d="M92 118 C108 82 212 82 228 118 Z" fill="#FFFBEB"/>
  <circle cx="136" cy="106" r="4" fill="#FDE68A"/><circle cx="164" cy="98" r="4" fill="#FDE68A"/><circle cx="186" cy="108" r="4" fill="#FDE68A"/>
</svg>""",
}


def ensure_assets() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    for slug, svg in PRODUCE_SVGS.items():
        path = IMG_DIR / f"{slug}.svg"
        if not path.exists():
            path.write_text(svg, encoding="utf-8")

    # Also generate 2 sample raster produce images for AI Quality Detection demo
    fresh_path = IMG_DIR / "sample_fresh_tomato.jpg"
    if not fresh_path.exists():
        img = Image.new("RGB", (320, 240), (246, 244, 236))
        draw = ImageDraw.Draw(img)
        draw.ellipse([70, 45, 250, 205], fill=(215, 38, 30))
        draw.ellipse([110, 70, 165, 110], fill=(242, 115, 95))
        draw.polygon([(155, 42), (170, 22), (175, 46), (195, 38), (172, 58)], fill=(34, 139, 34))
        img.save(fresh_path, quality=92)

    bruised_path = IMG_DIR / "sample_damaged_tomato.jpg"
    if not bruised_path.exists():
        img = Image.new("RGB", (320, 240), (242, 238, 228))
        draw = ImageDraw.Draw(img)
        draw.ellipse([70, 45, 250, 205], fill=(195, 65, 38))
        # Visible dark blemishes / spots
        draw.ellipse([115, 110, 165, 155], fill=(62, 38, 26))
        draw.ellipse([178, 92, 212, 128], fill=(75, 48, 30))
        draw.ellipse([142, 152, 174, 182], fill=(55, 35, 22))
        img.save(bruised_path, quality=88)

    _ensure_studio_produce_jpgs()


def _studio_canvas() -> Image.Image:
    """Create a warm cream soft-lit studio backdrop matching our photographic catalog."""
    w, h = 640, 440
    y_grad = np.linspace(0, 1, h)[:, None]
    r = (248 - y_grad * 14).astype(np.uint8)
    g = (245 - y_grad * 16).astype(np.uint8)
    b = (234 - y_grad * 18).astype(np.uint8)
    arr = np.dstack([np.repeat(r, w, axis=1), np.repeat(g, w, axis=1), np.repeat(b, w, axis=1)])
    rng = np.random.default_rng(7)
    noise = rng.integers(-2, 3, size=arr.shape, dtype=np.int16)
    arr = np.clip(arr.astype(np.int16) + noise, 0, 255).astype(np.uint8)
    return Image.fromarray(arr, "RGB")


def _ensure_studio_produce_jpgs() -> None:
    """Ensure high-resolution shaded studio JPEGs exist for any catalog item without a generated photo."""
    mango_path = IMG_DIR / "mango.jpg"
    if not mango_path.exists():
        base = _studio_canvas()
        shadow = Image.new("RGBA", base.size, (0, 0, 0, 0))
        sd = ImageDraw.Draw(shadow)
        sd.ellipse([155, 315, 495, 365], fill=(80, 62, 38, 70))
        shadow = shadow.filter(ImageFilter.GaussianBlur(14))
        base = Image.alpha_composite(base.convert("RGBA"), shadow)
        d = ImageDraw.Draw(base)
        # Back & front mangoes with warm golden shading
        d.ellipse([265, 110, 470, 325], fill=(224, 146, 28, 255))
        d.ellipse([285, 125, 455, 305], fill=(242, 178, 42, 255))
        d.ellipse([175, 130, 375, 340], fill=(215, 125, 24, 255))
        d.ellipse([188, 142, 358, 322], fill=(246, 192, 54, 255))
        d.ellipse([215, 165, 290, 225], fill=(253, 226, 120, 185))
        # Fresh green leaves
        d.polygon([(295, 125), (345, 78), (385, 102), (330, 142)], fill=(46, 122, 58, 255))
        d.line([(295, 125), (368, 92)], fill=(126, 184, 108, 255), width=3)
        base.convert("RGB").save(mango_path, quality=92)

    chilli_path = IMG_DIR / "chilli.jpg"
    if not chilli_path.exists():
        base = _studio_canvas()
        shadow = Image.new("RGBA", base.size, (0, 0, 0, 0))
        sd = ImageDraw.Draw(shadow)
        sd.ellipse([150, 305, 495, 360], fill=(40, 58, 35, 65))
        shadow = shadow.filter(ImageFilter.GaussianBlur(12))
        base = Image.alpha_composite(base.convert("RGBA"), shadow)
        d = ImageDraw.Draw(base)
        # Ceramic bowl
        d.pieslice([170, 190, 470, 345], 0, 180, fill=(232, 226, 214, 255), outline=(198, 190, 175, 255), width=3)
        d.ellipse([170, 225, 470, 275], fill=(212, 204, 190, 255))
        # Clustered green chillies
        for cx, cy, col in [
            (215, 215, (32, 118, 44, 255)), (250, 200, (44, 145, 58, 255)),
            (295, 208, (26, 102, 38, 255)), (340, 198, (52, 158, 66, 255)),
            (385, 212, (36, 128, 48, 255)),
        ]:
            d.polygon([(cx - 45, cy - 12), (cx + 55, cy + 28), (cx + 18, cy + 40), (cx - 52, cy + 4)], fill=col)
            d.line([(cx - 48, cy - 4), (cx - 64, cy - 18)], fill=(65, 130, 52, 255), width=4)
        base.convert("RGB").save(chilli_path, quality=92)

    drumstick_path = IMG_DIR / "drumstick.jpg"
    if not drumstick_path.exists():
        base = _studio_canvas()
        shadow = Image.new("RGBA", base.size, (0, 0, 0, 0))
        sd = ImageDraw.Draw(shadow)
        sd.ellipse([110, 295, 535, 355], fill=(45, 65, 38, 65))
        shadow = shadow.filter(ImageFilter.GaussianBlur(12))
        base = Image.alpha_composite(base.convert("RGBA"), shadow)
        d = ImageDraw.Draw(base)
        for dy, col, hi in [
            (-36, (44, 116, 52, 255), (86, 162, 82, 255)),
            (-16, (56, 138, 62, 255), (104, 180, 96, 255)),
            (4, (38, 104, 46, 255), (78, 148, 74, 255)),
            (24, (64, 148, 68, 255), (118, 190, 108, 255)),
        ]:
            d.line([(105, 260 + dy), (535, 165 + dy)], fill=col, width=16)
            d.line([(115, 256 + dy), (525, 162 + dy)], fill=hi, width=4)
        # Jute twine tie
        d.rectangle([308, 155, 326, 275], fill=(178, 142, 92, 255))
        base.convert("RGB").save(drumstick_path, quality=92)
