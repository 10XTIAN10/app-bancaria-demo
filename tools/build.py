# -*- coding: utf-8 -*-
"""Genera las capturas (img/*.jpg) y los datos de la demo (inyectados en index.html).

Uso:
    python3 tools/build.py --visor /ruta/a/visor_fuentes

`visor_fuentes` es la carpeta del Visor de eventos (datos.py + generar.py + mockups en ../../mockups_flujos).
De cada pantalla se toman las zonas y solo los eventos del Criterio 2. Los logos se reemplazan por la
marca ficticia «Banco Lumen» (tools/rebrand.py).

Requiere PyMuPDF, Pillow y numpy.
"""
import argparse, io, json, os, re, sys

import fitz
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import rebrand  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument('--visor', required=True, help='carpeta visor_fuentes (datos.py, generar.py)')
ap.add_argument('--only', help='ids de pantalla separados por coma (para pruebas)')
args = ap.parse_args()
sys.path.insert(0, args.visor)
import datos as D      # noqa: E402
import generar as G    # noqa: E402

TEXT_SUBS = {'A confirmar con Falabella': 'A confirmar con el banco', 'banco_falabella': 'banco_lumen'}
HOME_SPLIT_PX = 954    # fila donde termina el bloque gris del home: ahí entra el banner HTML (Web Experiment)
# Títulos con el nombre del banco (son imagen en el PDF): banda de texto en px de la captura y alineación.
HEADINGS = {'W1': ((150, 730, 572, 776), 'center'), 'W4': ((40, 357, 440, 397), 'left')}


def text_hits(img, sid):
    """Rect ajustado (px) del título con el nombre del banco, con su color."""
    if sid not in HEADINGS:
        return []
    (x0, y0, x1, y1), align = HEADINGS[sid]
    g = img.convert('L').crop((x0, y0, x1, y1))
    bb = g.point(lambda v: 255 if v < 200 else 0).getbbox()
    if not bb:
        return []
    r = (x0 + bb[0], y0 + bb[1], x0 + bb[2], y0 + bb[3])
    ink = sorted((c for c in img.crop(r).getdata() if sum(c) < 600), key=sum)
    color = ink[len(ink) // 4]  # tono del trazo (no el píxel más oscuro del antialiasing)
    return [(r[0], r[1], r[2], r[3], color, align)]


def strip_event(f):
    """Evento C2 listo para la demo: sin Platform (lo completa la SDK)."""
    p = {k: v for k, v in f['p'].items() if k != 'Platform'}
    d = {'e': f['e'], 'p': p}
    if f.get('when'):
        d['when'] = f['when']
    return d


def main():
    only = set(args.only.split(',')) if args.only else None
    docs = {}
    screens = []
    for sc in D.SCREENS:
        if only and sc['id'] not in only:
            continue
        G.add_mandatory(sc)
        if sc['src'] not in docs:
            docs[sc['src']] = fitz.open(os.path.join(G.MOCKS, sc['src'] + '.pdf'))
        doc = docs[sc['src']]
        page = doc[0]
        for h in sc['hs']:
            h['z'] = G.resolve(page, sc['clip'], h)
        pix = G.render(doc, sc)
        img = Image.open(io.BytesIO(pix.tobytes('png'))).convert('RGB')
        img = rebrand.apply(sc['id'], img, text_hits(img, sc['id']))
        img.save(os.path.join(ROOT, 'img', sc['id'] + '.jpg'), quality=80, optimize=True, progressive=True)
        out = {
            'id': sc['id'], 'flow': sc['flow'], 'title': sc['title'], 'note': sc.get('note', ''),
            'w': img.width, 'h': img.height,
            'load': [strip_event(f) for f in sc['load'].get('c2', [])],
            'hs': [{'id': h['id'], 'label': h['label'], 'z': h['z'], 'list': h.get('list', 0),
                    'none': all('none' in f for f in h['c2']),
                    'ev': [strip_event(f) for f in h['c2'] if 'none' not in f]} for h in sc['hs']],
        }
        if sc['flow'] == 'home':
            out['split'] = round(HOME_SPLIT_PX / img.height, 5)
        screens.append(out)
        print('%-5s %dx%d  zonas=%d' % (sc['id'], img.width, img.height, len(sc['hs'])))

    data = {
        'flows': D.FLOWS,
        'screens': screens,
        'events': {e: {'group': v[0], 'desc': v[1], 'category': v[2], 'question': v[3]} for e, v in D.EVENTS['c2'].items()},
        'groups': dict(D.GROUPS['c2']),
        'user_props': {k: {'type': t, 'desc': d} for k, (t, d, w) in D.USER_PROPS.items()},
    }
    if only:
        print('Modo --only: no se toca index.html')
        return
    path = os.path.join(ROOT, 'index.html')
    with open(path, encoding='utf-8') as f:
        html = f.read()
    blob = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
    for a, b in TEXT_SUBS.items():  # marca ficticia también en los textos de los datos
        blob = blob.replace(a, b)
    html, n = re.subn(r'(/\*__DATA_START__\*/).*?(/\*__DATA_END__\*/)', lambda m: m.group(1) + blob + m.group(2), html, flags=re.S)
    assert n == 1, 'No se encontró el marcador de datos en index.html'
    with open(path, 'w', encoding='utf-8') as f:
        f.write(html)
    with open(os.path.join(ROOT, 'tools', 'events_c2.json'), 'w', encoding='utf-8') as f:
        json.dump(data['events'], f, ensure_ascii=False, indent=1)
    print('OK: %d pantallas, %d eventos C2 en el catálogo' % (len(screens), len(data['events'])))


if __name__ == '__main__':
    main()
