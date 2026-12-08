"""Bausteine, um KiCad-10-Schaltpläne als Text zu erzeugen oder zu ändern (mit sexpr.py)."""
import copy
import math
import os
import uuid as _uuid

from sexpr import Str, Sym, find, findall, load, prop, walk

STOCK = os.path.join(os.path.expanduser(os.environ.get('KICAD_STOCK', '~/opt/kicad-stock')), 'symbols')
LIB = os.path.join(os.path.dirname(__file__), '..', 'lib', 'ldst', 'ldst.kicad_sym')


def U():
    return Str(str(_uuid.uuid4()))


def n(v):
    """Zahl im KiCad-Stil"""
    v = round(float(v), 4)
    return Sym(('%.4f' % v).rstrip('0').rstrip('.') if v != int(v) else str(int(v)))


def lib_symbol(libid):
    """Symbol aus Projekt- (ldst:) oder Stock-Bibliothek, als lib_symbols-Eintrag mit vollem Namen."""
    lib, name = libid.split(':')
    path = LIB if lib == 'ldst' else os.path.join(STOCK, lib + '.kicad_sym')
    syms = {s[1]: s for s in findall(load(path), 'symbol')}
    s = copy.deepcopy(syms[name])
    ext = find(s, 'extends')
    if ext:  # flach machen wie KiCad: Einheiten der Basis unter neuem Namen
        base = copy.deepcopy(syms[ext[1]])
        s.remove(ext)
        have = {p[1] for p in findall(s, 'property')}
        for p in findall(base, 'property'):
            if p[1] not in have:
                s.append(p)
        for sub in findall(base, 'symbol'):
            sub[1] = Str(sub[1].replace(ext[1], name, 1))
            s.append(sub)
    s[1] = Str(libid)
    return s


def pins_of(libsym):
    out = {}
    for w in walk(libsym):
        if w and w[0] == 'pin':
            out[str(find(w, 'number')[1])] = (float(find(w, 'at')[1]), float(find(w, 'at')[2]))
    return out


def pin_end(libsym, at, number, rot=0, mirror=None):
    px, py = pins_of(libsym)[str(number)]
    if mirror == 'y':
        px = -px
    if mirror == 'x':
        py = -py
    a = math.radians(rot)
    rx = px * math.cos(a) - py * math.sin(a)
    ry = px * math.sin(a) + py * math.cos(a)
    return (round(at[0] + rx, 4), round(at[1] - ry, 4))


def _p(name, value, at, hide=False, justify=None, rot=0):
    eff = [Sym('effects'), [Sym('font'), [Sym('size'), n(1.27), n(1.27)]]]
    if justify:
        eff.append([Sym('justify'), Sym(justify)])
    p = [Sym('property'), Str(name), Str(value), [Sym('at'), n(at[0]), n(at[1]), n(rot)]]
    if hide:
        p.append([Sym('hide'), Sym('yes')])
    p += [[Sym('show_name'), Sym('no')], [Sym('do_not_autoplace'), Sym('no')], eff]
    return p


def symbol(libsym, ref, value, at, rot=0, footprint='', lcsc='', project='', path='', fields=None,
           in_bom=True, ref_off=(2.54, -1.27), val_off=(2.54, 1.27), mirror=None, unit=1, field_rot=0):
    """Instanz eines Symbols. path = '/<root-uuid>' (+ '/<sheet-uuid>' für Unterpläne)."""
    x, y = at
    s = [Sym('symbol'), [Sym('lib_id'), Str(libsym[1])], [Sym('at'), n(x), n(y), n(rot)]]
    if mirror:
        s.append([Sym('mirror'), Sym(mirror)])
    s += [[Sym('unit'), unit], [Sym('body_style'), 1], [Sym('exclude_from_sim'), Sym('no')],
          [Sym('in_bom'), Sym('yes' if in_bom else 'no')], [Sym('on_board'), Sym('yes')],
          [Sym('in_pos_files'), Sym('yes' if in_bom else 'no')], [Sym('dnp'), Sym('no')], [Sym('uuid'), U()]]
    hidden_ref = ref.startswith('#')
    s.append(_p('Reference', ref, (x + ref_off[0], y + ref_off[1]), hide=hidden_ref,
                justify=None if hidden_ref else 'left', rot=field_rot))
    s.append(_p('Value', value, (x + val_off[0], y + val_off[1]), justify='left', rot=field_rot))
    s.append(_p('Footprint', footprint, at, hide=True))
    s.append(_p('Datasheet', (prop(libsym, 'Datasheet') or [0, 0, ''])[2], at, hide=True))
    s.append(_p('Description', (prop(libsym, 'Description') or [0, 0, ''])[2], at, hide=True))
    if lcsc:
        s.append(_p('LCSC', lcsc, at, hide=True))
    for k, v in (fields or {}).items():
        s.append(_p(k, v, at, hide=True))
    for num in pins_of(libsym):
        s.append([Sym('pin'), Str(num), [Sym('uuid'), U()]])
    s.append([Sym('instances'), [Sym('project'), Str(project),
                                 [Sym('path'), Str(path), [Sym('reference'), Str(ref)], [Sym('unit'), unit]]]])
    return s


def wire(a, b):
    return [Sym('wire'), [Sym('pts'), [Sym('xy'), n(a[0]), n(a[1])], [Sym('xy'), n(b[0]), n(b[1])]],
            [Sym('stroke'), [Sym('width'), 0], [Sym('type'), Sym('default')]], [Sym('uuid'), U()]]


def glabel(name, at, rot=180, shape='bidirectional'):
    just = {0: 'left', 180: 'right', 90: 'left', 270: 'right'}[rot]
    return [Sym('global_label'), Str(name), [Sym('shape'), Sym(shape)], [Sym('at'), n(at[0]), n(at[1]), n(rot)],
            [Sym('fields_autoplaced'), Sym('yes')],
            [Sym('effects'), [Sym('font'), [Sym('size'), n(1.27), n(1.27)]], [Sym('justify'), Sym(just)]],
            [Sym('uuid'), U()],
            _p('Intersheetrefs', '${INTERSHEET_REFS}', at, hide=True, justify=just)]


def junction(at):
    return [Sym('junction'), [Sym('at'), n(at[0]), n(at[1])], [Sym('diameter'), 0],
            [Sym('color'), 0, 0, 0, 0], [Sym('uuid'), U()]]


def no_connect(at):
    return [Sym('no_connect'), [Sym('at'), n(at[0]), n(at[1])], [Sym('uuid'), U()]]


def text(t, at, size=1.27):
    return [Sym('text'), Str(t), [Sym('exclude_from_sim'), Sym('no')], [Sym('at'), n(at[0]), n(at[1]), 0],
            [Sym('effects'), [Sym('font'), [Sym('size'), n(size), n(size)]], [Sym('justify'), Sym('left')]],
            [Sym('uuid'), U()]]


def rect(a, b):
    return [Sym('rectangle'), [Sym('start'), n(a[0]), n(a[1])], [Sym('end'), n(b[0]), n(b[1])],
            [Sym('stroke'), [Sym('width'), 0], [Sym('type'), Sym('default')]],
            [Sym('fill'), [Sym('type'), Sym('none')]], [Sym('uuid'), U()]]


def ensure_lib_symbol(sch, libsym):
    ls = find(sch, 'lib_symbols')
    for s in findall(ls, 'symbol'):
        if s[1] == libsym[1]:
            return s
    ls.append(libsym)
    return libsym


def new_sheet_file(root_uuid=None):
    return [Sym('kicad_sch'), [Sym('version'), Sym('20260306')], [Sym('generator'), Str('eeschema')],
            [Sym('generator_version'), Str('10.0')], [Sym('uuid'), U()], [Sym('paper'), Str('A4')],
            [Sym('lib_symbols')]]


def finish_sheet_file(sch):
    sch.append([Sym('embedded_fonts'), Sym('no')])


def sync_lib_symbols(sch):
    """Eingebettete Kopien von ldst:* und power:* aus der Bibliothek erneuern (ERC lib_symbol_mismatch)."""
    ls = find(sch, 'lib_symbols')
    for i, s in enumerate(ls):
        if isinstance(s, list) and s and s[0] == 'symbol' and str(s[1]).split(':')[0] in ('ldst', 'power'):
            ls[i] = lib_symbol(str(s[1]))
