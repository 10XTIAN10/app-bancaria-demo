# -*- coding: utf-8 -*-
"""Reemplaza los logos de las capturas por la marca ficticia «Banco Lumen» / «Lumen Card».

Trabaja sobre las capturas ya renderizadas (720 px de ancho) por build.py.
Requiere Pillow y numpy.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFont

AVENIR = '/System/Library/Fonts/Avenir Next.ttc'
F_BOLD, F_DEMI, F_MED, F_REG = 0, 2, 5, 7
GREEN = (46, 158, 62)
LIME = (198, 216, 47)
SS = 4  # supersampling


def font(size, idx=F_DEMI):
    return ImageFont.truetype(AVENIR, max(4, int(size)), index=idx)


# ------------------------------------------------------------------ piezas de marca
def icon_layer(size):
    """Isotipo: cuadrado redondeado verde con una «L» blanca y un punto lima (la «luz»)."""
    s = size * SS
    im = Image.new('RGBA', (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, s - 1, s - 1], radius=int(s * 0.3), fill=GREEN + (255,))
    w = s * 0.13
    x0, y0, y1 = s * 0.30, s * 0.24, s * 0.74
    d.rounded_rectangle([x0, y0, x0 + w, y1], radius=w / 2, fill=(255, 255, 255, 255))
    d.rounded_rectangle([x0, y1 - w, s * 0.68, y1], radius=w / 2, fill=(255, 255, 255, 255))
    r = s * 0.1
    cx, cy = s * 0.68, s * 0.33
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=LIME + (255,))
    return im.resize((size, size), Image.LANCZOS)


def text_block(lines, size, color, idx=F_DEMI, spacing=0.92, align='left'):
    f = font(size * SS, idx)
    widths = [f.getbbox(t)[2] for t in lines]
    asc, desc = f.getmetrics()
    lh = int(size * SS * spacing)
    w = max(widths) + SS * 2
    h = lh * (len(lines) - 1) + asc + desc
    im = Image.new('RGBA', (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for i, t in enumerate(lines):
        x = 0 if align == 'left' else (w - widths[i]) // 2 if align == 'center' else w - widths[i]
        d.text((x, i * lh), t, font=f, fill=color + (255,))
    im = im.crop(im.getbbox())
    return im.resize((max(1, im.width // SS), max(1, im.height // SS)), Image.LANCZOS)


def logo_layer(height, text_color):
    """Logo completo: isotipo + «Banco / Lumen» en dos líneas."""
    ic = icon_layer(int(height * 0.86))
    tx = text_block(['Banco', 'Lumen'], height * 0.5, text_color)
    gap = int(height * 0.16)
    W = ic.width + gap + tx.width
    im = Image.new('RGBA', (W, height), (0, 0, 0, 0))
    im.alpha_composite(ic, (0, (height - ic.height) // 2))
    im.alpha_composite(tx, (ic.width + gap, (height - tx.height) // 2))
    return im


def card_wordmark(height, color, sub='card'):
    """Reemplazo del logo de la tarjeta: «LUMEN» + bajada."""
    big = text_block(['LUMEN'], height * 0.62, color, F_BOLD)
    small = text_block([sub], height * 0.3, color, F_MED)
    W = max(big.width, small.width)
    H = big.height + int(height * 0.08) + small.height
    im = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    im.alpha_composite(big, (W - big.width, 0))
    im.alpha_composite(small, (W - small.width, big.height + int(height * 0.08)))
    return im


# ------------------------------------------------------------------ utilidades de imagen
def inpaint(img, box):
    """Rellena el rectángulo con difusión desde el borde (fondos fotográficos desenfocados)."""
    a = np.asarray(img.convert('RGB')).astype(np.float32)
    x0, y0, x1, y1 = box
    m = np.zeros(a.shape[:2], bool)
    m[y0:y1, x0:x1] = True
    valid = ~m
    a[m] = 0
    while (~valid).any():
        acc = np.zeros_like(a)
        cnt = np.zeros(a.shape[:2], np.float32)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            sv = np.roll(valid, (dy, dx), (0, 1))
            sa = np.roll(a, (dy, dx), (0, 1))
            acc += sa * sv[..., None]
            cnt += sv
        new = (~valid) & (cnt > 0)
        a[new] = acc[new] / cnt[new][:, None]
        valid |= new
    for _ in range(60):  # suavizado (Laplace) solo dentro del rectángulo
        sm = (np.roll(a, 1, 0) + np.roll(a, -1, 0) + np.roll(a, 1, 1) + np.roll(a, -1, 1)) / 4
        a[m] = sm[m]
    return Image.fromarray(a.clip(0, 255).astype(np.uint8))


def fill(img, box, color, radius=0):
    d = ImageDraw.Draw(img)
    if radius:
        d.rounded_rectangle(box, radius=radius, fill=color)
    else:
        d.rectangle(box, fill=color)


def dim(layer, k):
    """Oscurece una capa (pantallas con overlay de modal)."""
    r, g, b, al = layer.split()
    r, g, b = [c.point(lambda v: int(v * k)) for c in (r, g, b)]
    return Image.merge('RGBA', (r, g, b, al))


def paste_center(img, layer, box, align='center'):
    x0, y0, x1, y1 = box
    if align == 'left':
        x = x0
    elif align == 'right':
        x = x1 - layer.width
    else:
        x = x0 + (x1 - x0 - layer.width) // 2
    y = y0 + (y1 - y0 - layer.height) // 2
    base = img.convert('RGBA')
    base.alpha_composite(layer, (int(x), int(y)))
    return base.convert('RGB')


def color_bbox(img, region, pred):
    a = np.asarray(img.convert('RGB')).astype(int)
    x0, y0, x1, y1 = region
    sub = a[y0:y1, x0:x1]
    r, g, b = sub[..., 0], sub[..., 1], sub[..., 2]
    m = pred(r, g, b)
    ys, xs = np.nonzero(m)
    if not len(xs):
        return None
    return (x0 + xs.min(), y0 + ys.min(), x0 + xs.max() + 1, y0 + ys.max() + 1)


def components(mask):
    """Componentes conexas (4-vecinos) de una máscara booleana: lista de bboxes."""
    H, W = mask.shape
    seen = np.zeros_like(mask)
    out = []
    for y, x in zip(*np.nonzero(mask)):
        if seen[y, x]:
            continue
        stack = [(y, x)]
        seen[y, x] = True
        ys, xs = [], []
        while stack:
            cy, cx = stack.pop()
            ys.append(cy); xs.append(cx)
            for ny, nx in ((cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)):
                if 0 <= ny < H and 0 <= nx < W and mask[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    stack.append((ny, nx))
        out.append((min(xs), min(ys), max(xs) + 1, max(ys) + 1, len(xs)))
    return out


# ------------------------------------------------------------------ reglas por pantalla
LOGIN_BOX = (240, 214, 496, 306)      # logo blanco sobre la foto del login
MODAL_BOX = (242, 230, 498, 320)      # mismo logo, con el overlay oscuro de los modales
WHITE = (255, 255, 255)
GRAY_TXT = (85, 85, 85)


def login_logo(img, box, k=1.0, keep_dark=None):
    orig = img.copy()
    img = inpaint(img, box)
    lg = logo_layer(int((box[3] - box[1]) * 0.78), WHITE)
    if k != 1.0:
        lg = dim(lg, k)
    img = paste_center(img, lg, box)
    if keep_dark:  # devuelve el recuadro negro del prompt de Face ID que tapaba el logo original
        a = np.asarray(img).copy()
        o = np.asarray(orig.convert('RGB'))
        x0, y0, x1, y1 = keep_dark
        sub = o[y0:y1, x0:x1].astype(int)
        m = sub.max(2) < 22
        a[y0:y1, x0:x1][m] = o[y0:y1, x0:x1][m]
        img = Image.fromarray(a)
    return img


def navbar_leaf(img):
    """Hoja del pill «Hola Carla» en el home → isotipo."""
    bb = color_bbox(img, (10, 120, 140, 270), lambda r, g, b: ((g - b) > 60) & ((g - r) > 25) | ((g > 150) & (b < 90) & (r > 0.65 * g)))
    if not bb:
        return img
    x0, y0, x1, y1 = bb
    fill(img, (x0 - 3, y0 - 3, x1 + 3, y1 + 3), WHITE)
    s = int(max(x1 - x0, y1 - y0) * 0.95)
    return paste_center(img, icon_layer(s), (x0, y0, x1, y1))


def cmr_badges(img, y_from):
    """Badges verdes «CMR» del carrusel del marketplace → «LC»."""
    a = np.asarray(img.convert('RGB')).astype(int)
    sub = a[y_from:]
    r, g, b = sub[..., 0], sub[..., 1], sub[..., 2]
    m = (g > 120) & (r < 120) & (b < 100) & (g - r > 50)
    d = ImageDraw.Draw(img)
    for x0, y0, x1, y1, n in components(m):
        w, h = x1 - x0, y1 - y0
        if 14 <= w <= 45 and 8 <= h <= 24 and n > 0.6 * w * h:
            y0 += y_from; y1 += y_from
            col = tuple(int(v) for v in np.median(a[y0:y1, x0:x1].reshape(-1, 3), 0))
            d.rounded_rectangle((x0, y0, x1 - 1, y1 - 1), radius=2, fill=col)
            t = text_block(['LC'], h * 0.62, WHITE, F_BOLD)
            img = paste_center(img, t, (x0, y0, x1, y1))
            d = ImageDraw.Draw(img)
    return img


def apply(sid, img, text_hits=None):
    """Devuelve la captura con la marca reemplazada. text_hits: rects (px) del nombre del banco en títulos."""
    if sid in ('L03', 'L03b', 'L04', 'L05', 'L05b', 'L07b', 'L08'):
        img = login_logo(img, LOGIN_BOX)
    elif sid in ('L06', 'L07'):
        img = login_logo(img, LOGIN_BOX, keep_dark=(240, 120, 496, 250))
    elif sid in ('E1', 'E2', 'E3', 'E4'):
        img = login_logo(img, MODAL_BOX, k=0.5)
    elif sid == 'L01':
        box = (124, 244, 590, 350)
        img = inpaint(img, box)
        lg = logo_layer(78, WHITE)
        wm = card_wordmark(70, WHITE)
        gap = 26
        W = lg.width + gap * 2 + 2 + wm.width
        x = box[0] + (box[2] - box[0] - W) // 2
        img = paste_center(img, lg, (x, box[1], x + lg.width, box[3]), 'left')
        fill(img, (x + lg.width + gap, 262, x + lg.width + gap + 1, 334), (235, 235, 235))
        img = paste_center(img, wm, (x + lg.width + gap * 2 + 2, box[1], box[2], box[3]), 'left')
    elif sid == 'L06p':
        box = (230, 76, 446, 114)
        img = inpaint(img, box)
        ic = icon_layer(24)
        tx = text_block(['Banco Lumen'], 19, (70, 70, 72), F_MED)
        lay = Image.new('RGBA', (ic.width + 8 + tx.width, max(ic.height, tx.height)), (0, 0, 0, 0))
        lay.alpha_composite(ic, (0, (lay.height - ic.height) // 2))
        lay.alpha_composite(tx, (ic.width + 8, (lay.height - tx.height) // 2))
        img = paste_center(img, lay, box)
    elif sid == 'W1':
        box = (280, 168, 476, 240)
        fill(img, box, WHITE)
        img = paste_center(img, logo_layer(54, GRAY_TXT), box)
    elif sid == 'W2':
        a = np.asarray(img).copy()                                  # hoja arriba a la izquierda (bajo la hora)
        sub = a[50:64, 104:156].astype(int)
        lime = (sub[..., 1] > 120) & (sub[..., 2] < 140) & (sub[..., 1] - sub[..., 2] > 50)
        a[50:64, 104:156][lime] = 255
        img = Image.fromarray(a)
        fill(img, (104, 64, 156, 100), WHITE)
        img = paste_center(img, icon_layer(32), (104, 64, 156, 98))
        fill(img, (546, 184, 622, 234), (0, 0, 0))                  # logo CMR de la tarjeta negra
        img = paste_center(img, card_wordmark(36, WHITE), (546, 184, 616, 234), 'right')
        fill(img, (388, 56, 460, 94), WHITE)                        # «CMR puntos»
        img = paste_center(img, text_block(['Lumen', 'puntos'], 15, (60, 60, 60), F_DEMI, 0.95), (388, 56, 460, 94), 'left')
    elif sid in ('H01', 'H02'):
        img = navbar_leaf(img)
        if sid == 'H01':
            box = (572, 282, 674, 348)                              # logo CMR de la tarjeta verde
            fill(img, box, (56, 161, 33))
            img = paste_center(img, card_wordmark(52, WHITE, 'Banco Lumen'), (572, 282, 668, 348), 'right')
        img = cmr_badges(img, 2250)
    for (x0, y0, x1, y1, color, align) in (text_hits or []):
        fill(img, (x0 - 2, y0 - 1, x1 + 2, y1 + 1), WHITE)
        t = text_block(['Banco Lumen'], (y1 - y0) / 0.74, color, F_REG)
        img = paste_center(img, t, (x0, y0, x1, y1), align)
    return img
