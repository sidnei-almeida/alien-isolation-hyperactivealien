#!/usr/bin/env python3
"""Draws the README diagrams (assets/*.svg) in English and Brazilian Portuguese.

    python3 tools/make_diagrams.py
"""
import os
from xml.sax.saxutils import escape

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'assets')
FONT = 'Segoe UI, Helvetica Neue, Helvetica, Arial, sans-serif'
BG0, BG1 = '#0b120d', '#101a13'
EXISTING = (5, 7)   # missions whose own Alien the mod makes more active (drawn in the warning colour)
BOX, EDGE, EDGE_HI = '#131c16', '#2f5c39', '#8ee36b'
TXT, SUB, DIM = '#e6efe8', '#9fb3a5', '#5f7d66'
WARN = '#e3c86b'

def head(w, h):
    return [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" font-family="{FONT}">',
            '<defs>',
            f'<marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="9" markerHeight="9" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{EDGE_HI}"/></marker>',
            f'<marker id="arrow-dim" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{DIM}"/></marker>',
            f'<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{BG0}"/><stop offset="1" stop-color="{BG1}"/></linearGradient>',
            '</defs>',
            f'<rect width="{w}" height="{h}" rx="14" fill="url(#bg)"/>']

def text(x, y, s, size=15, fill=TXT, weight='normal', anchor='middle', italic=False):
    st = ' font-style="italic"' if italic else ''
    return f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{size}" font-weight="{weight}" fill="{fill}"{st}>{escape(s)}</text>'

def box(x, y, w, h, title, lines, hi=False, title_fill=TXT):
    out = [f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{BOX}" stroke="{EDGE_HI if hi else EDGE}" stroke-width="2"/>',
           text(x + w / 2, y + 34, title, 21 if len(title) <= 14 else 18, title_fill, '600')]
    for i, l in enumerate(lines):
        out.append(text(x + w / 2, y + 62 + 22 * i, l, 15, SUB))
    return out

def arrow(x1, y1, x2, y2, dim=False, dash=False):
    d = ' stroke-dasharray="6 6"' if dash else ''
    return (f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{DIM if dim else EDGE_HI}" stroke-width="2.5"{d} '
            f'marker-end="url(#{"arrow-dim" if dim else "arrow"})"/>')

# ------------------------------------------------------------------------------------------------
L = {
 'en': {
  'flow_title': 'One spot, start to finish',
  'trigger': ('Story moment', ['power comes back,', 'a door opens,', 'the station shakes\u2026']),
  'lurk': ('Lurk', ['spawns in the vents with', 'the game\u2019s spawn sound;', 'you hear it moving above']),
  'drop': ('Drops in', ['if it hears or senses you,', 'or on its own after', '200\u2013400 s (game timer)']),
  'hunt': ('Hunt', ['at some spots a later', 'story moment sends it', 'out to search for you']),
  'leave': ('Leaves', ['before scripted scenes it', 'climbs back in for good;', 'or when the level ends']),
  'loop': 'back into the vents after a minute out, a minute\u2019s rest, then lurking again',
  'note1': 'Everything here is the game\u2019s own backstage-alien module (BACKSTAGEPLAYERDETECTION), the same one',
  'note2': 'its ambient alien uses: same AI, same sounds, same vents. HyperActive Alien only decides when it starts and stops.',
  'map_title': 'Where the Alien gets new work',
  'mission': 'Mission',
  'legend_new': 'new alien (HyperActive)',
  'legend_fix': 'existing alien made more active',
  'spots': [
    (5, 'The Quarantine', ['Hospital: once it has taken', 'Dr Kuhlman it comes back', 'out of the vents sooner']),
    (7, 'Seegson Synthetics', ['Working Joe storage area:', 'comes down much more often;', 'the abduction scene always', 'plays, then it hunts for a', 'minute and climbs back in']),
    (10, 'The Trap', ['Galleria, on the way to the', 'tram: lurks in the vents', 'until the tram arrives']),
    (15, 'The Message', ['Lorenz SysTech, the last', 'stretch: lurks in the vents', 'all the way to the comms', 'tower lift']),
    (17, 'Desolation', ['Spaceflight terminal while', 'the station falls apart:', 'enters the vents at the', 'first quake']),
  ],
 },
 'pt': {
  'flow_title': 'Um ponto, do in\u00edcio ao fim',
  'trigger': ('Momento da hist\u00f3ria', ['a energia volta,', 'uma porta abre,', 'a esta\u00e7\u00e3o treme\u2026']),
  'lurk': ('Espreita', ['nasce nos dutos com o', 'som de spawn do jogo;', 'voc\u00ea ouve ele l\u00e1 em cima']),
  'drop': ('Desce', ['se ouvir ou sentir voc\u00ea,', 'ou sozinho depois de', '200\u2013400 s (timer do jogo)']),
  'hunt': ('Ca\u00e7a', ['em alguns pontos, um', 'momento depois o manda', 'sair para procurar voc\u00ea']),
  'leave': ('Vai embora', ['antes de cenas roteirizadas', 'volta aos dutos de vez;', 'ou quando a fase acaba']),
  'loop': 'volta aos dutos ap\u00f3s um minuto fora, descansa um minuto e volta a espreitar',
  'note1': 'Tudo aqui \u00e9 o m\u00f3dulo de alien de bastidor do pr\u00f3prio jogo (BACKSTAGEPLAYERDETECTION), o mesmo que',
  'note2': 'o alien ambiente usa: mesma IA, mesmos sons, mesmos dutos. O HyperActive Alien s\u00f3 decide quando come\u00e7a e termina.',
  'map_title': 'Onde o Alien ganha trabalho novo',
  'mission': 'Miss\u00e3o',
  'legend_new': 'alien novo (HyperActive)',
  'legend_fix': 'alien existente mais ativo',
  'spots': [
    (5, 'A Quarentena', ['hospital: depois de levar', 'o Dr. Kuhlman ele volta', 'dos dutos mais cedo']),
    (7, 'Sint\u00e9ticos Seegson', ['dep\u00f3sito do Working Joe:', 'desce com muito mais', 'frequ\u00eancia; a cena do rapto', 'sempre acontece, e depois', 'ele ca\u00e7a por um minuto']),
    (10, 'A Armadilha', ['Galleria, a caminho do', 'trem: espreita nos dutos', 'at\u00e9 o trem chegar']),
    (15, 'A Mensagem', ['Lorenz SysTech, o \u00faltimo', 'trecho: espreita nos dutos', 'at\u00e9 o elevador da torre', 'de comunica\u00e7\u00f5es']),
    (17, 'Desola\u00e7\u00e3o', ['terminal Spaceflight com a', 'esta\u00e7\u00e3o desabando: entra', 'nos dutos no primeiro', 'tremor']),
  ],
 },
}

def flow(lang):
    t = L[lang]
    W, H = 1200, 470
    o = head(W, H)
    o.append(text(W / 2, 48, t['flow_title'], 24, TXT, '600'))
    bw, bh, y = 205, 140, 90
    xs = [30, 262, 494, 726, 958]
    keys = ['trigger', 'lurk', 'drop', 'hunt', 'leave']
    for x, k in zip(xs, keys):
        title, lines = t[k]
        o += box(x, y, bw, bh, title, lines, hi=(k in ('lurk', 'drop', 'hunt')),
                 title_fill=WARN if k == 'leave' else TXT)
    for i in range(4):
        o.append(arrow(xs[i] + bw + 4, y + bh / 2, xs[i + 1] - 6, y + bh / 2, dim=(i == 3)))
    # breather: out of the vents (dropped in or hunting) for a while -> back into them, then lurking again
    o.append(f'<path d="M {xs[3] + bw / 2} {y + bh + 6} C {xs[3] + bw / 2} {y + bh + 80}, {xs[1] + bw / 2} {y + bh + 80}, '
             f'{xs[1] + bw / 2} {y + bh + 10}" fill="none" stroke="{DIM}" stroke-width="2.5" stroke-dasharray="6 6" marker-end="url(#arrow-dim)"/>')
    o.append(f'<line x1="{xs[2] + bw / 2}" y1="{y + bh + 6}" x2="{xs[2] + bw / 2}" y2="{y + bh + 60}" stroke="{DIM}" '
             f'stroke-width="2.5" stroke-dasharray="6 6"/>')
    o.append(text((xs[1] + xs[3] + bw) / 2, y + bh + 100, t['loop'], 14, DIM, italic=True))
    o.append(text(W / 2, 380, t['note1'], 15, SUB))
    o.append(text(W / 2, 404, t['note2'], 15, SUB))
    o.append('</svg>')
    return '\n'.join(o)

def where(lang):
    t = L[lang]
    W, H = 1200, 540
    o = head(W, H)
    o.append(text(W / 2, 48, t['map_title'], 24, TXT, '600'))
    # mission strip 1..19
    x0, x1, sy = 60, 1140, 120
    step = (x1 - x0) / 18
    o.append(f'<line x1="{x0}" y1="{sy}" x2="{x1}" y2="{sy}" stroke="{EDGE}" stroke-width="3"/>')
    spots = {m: (name, lines) for m, name, lines in t['spots']}
    for m in range(1, 20):
        x = x0 + (m - 1) * step
        on = m in spots
        r = 15 if on else 9
        fill = EDGE_HI if on and m not in EXISTING else (WARN if m in EXISTING else BOX)
        o.append(f'<circle cx="{x:.1f}" cy="{sy}" r="{r}" fill="{fill}" stroke="{EDGE_HI if on else EDGE}" stroke-width="2"/>')
        o.append(text(x, sy + 5 if on else sy - 18, str(m), 14 if on else 13, BG0 if on else DIM, '700' if on else 'normal'))
    o.append(text(x0 - 30, sy - 44, t['mission'], 14, DIM, anchor='start'))
    # cards
    n = len(t['spots'])
    cw, ch, cy = min(250, (W - 60 - (n - 1) * 16) // n), 216, 230
    gap = (W - 60 - n * cw) / (n - 1)
    for i, (m, name, lines) in enumerate(t['spots']):
        cx = 30 + i * (cw + gap)
        mx = x0 + (m - 1) * step
        col = WARN if m in EXISTING else EDGE_HI
        o.append(f'<path d="M {mx:.1f} {sy + 17} L {mx:.1f} {sy + 50} L {cx + cw / 2:.1f} {cy - 40} L {cx + cw / 2:.1f} {cy - 4}" '
                 f'fill="none" stroke="{col}" stroke-width="2" opacity="0.7"/>')
        o.append(f'<rect x="{cx:.1f}" y="{cy}" width="{cw}" height="{ch}" rx="10" fill="{BOX}" stroke="{col}" stroke-width="2"/>')
        o.append(text(cx + cw / 2, cy + 34, f"{t['mission']} {m}", 15, col, '600'))
        o.append(text(cx + cw / 2, cy + 62, name, 19, TXT, '600'))
        for j, l in enumerate(lines):
            o.append(text(cx + cw / 2, cy + 96 + 23 * j, l, 14, SUB))
    # legend
    ly = 500
    o.append(f'<circle cx="380" cy="{ly - 5}" r="8" fill="{EDGE_HI}"/>')
    o.append(text(396, ly, t['legend_new'], 15, SUB, anchor='start'))
    o.append(f'<circle cx="680" cy="{ly - 5}" r="8" fill="{WARN}"/>')
    o.append(text(696, ly, t['legend_fix'], 15, SUB, anchor='start'))
    o.append('</svg>')
    return '\n'.join(o)

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    for lang, sfx in (('en', ''), ('pt', '.pt-BR')):
        open(os.path.join(OUT, f'how-it-works{sfx}.svg'), 'w', encoding='utf-8').write(flow(lang) + '\n')
        open(os.path.join(OUT, f'where{sfx}.svg'), 'w', encoding='utf-8').write(where(lang) + '\n')
    print('ok')
