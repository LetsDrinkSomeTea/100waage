"""Minimaler, verlustfreier S-Expression-Parser für KiCad-Dateien.

Listen sind Python-Listen, Atome sind `Sym` (unquoted) oder `Str` (quoted).
`dumps` schreibt im KiCad-Stil (Tabs, kurze Listen in einer Zeile).
"""
import re


class Sym(str):
    pass


class Str(str):
    pass


_tok = re.compile(r'\s*(?:(\()|(\))|"((?:[^"\\]|\\.)*)"|([^\s()"]+))', re.S)


def loads(text):
    stack, cur = [], None
    pos = 0
    root = []
    cur = root
    while True:
        m = _tok.match(text, pos)
        if not m:
            break
        pos = m.end()
        if m.group(1):
            new = []
            cur.append(new)
            stack.append(cur)
            cur = new
        elif m.group(2):
            cur = stack.pop()
        elif m.group(3) is not None:
            s = m.group(3)
            cur.append(Str(re.sub(r'\\(.)', lambda x: {'n': '\n', 't': '\t'}.get(x.group(1), x.group(1)), s)))
        else:
            cur.append(Sym(m.group(4)))
    assert not stack, "unbalanced"
    return root[0] if len(root) == 1 else root


def _atom(a):
    if isinstance(a, Str):
        return '"' + a.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n') + '"'
    if isinstance(a, float):
        return ('%.6f' % a).rstrip('0').rstrip('.')
    if isinstance(a, int):
        return str(a)
    if isinstance(a, str) and not isinstance(a, Sym):
        # plain str: quote if needed
        if a == '' or re.search(r'[\s()"]', a):
            return _atom(Str(a))
        return a
    return str(a)


INLINE = {'at', 'xy', 'size', 'font', 'stroke', 'width', 'type', 'uuid', 'effects', 'justify', 'color',
          'start', 'end', 'mid', 'center', 'offset', 'layers', 'drill', 'net', 'rect_delta', 'pin_numbers',
          'pin_names', 'length', 'number', 'name', 'fill', 'hide', 'thickness', 'layer', 'diameter', 'scale',
          'rotate', 'xyz', 'roundrect_rratio', 'exclude_from_sim', 'in_bom', 'on_board', 'dnp', 'unit',
          'reference', 'page', 'lib_id', 'mirror', 'fields_autoplaced', 'radius', 'tstamp', 'version',
          'generator', 'generator_version', 'paper', 'embedded_fonts', 'duplicate_pin_numbers_are_jumpers'}


def dumps(x, indent=0):
    if not isinstance(x, list):
        return _atom(x)
    if not x:
        return '()'
    flat = all(not isinstance(e, list) for e in x)
    head = x[0] if not isinstance(x[0], list) else None
    if flat or (head in INLINE and sum(len(dumps(e)) for e in x) < 100):
        return '(' + ' '.join(dumps(e) for e in x) + ')'
    tabs = '\t' * (indent + 1)
    parts = []
    first = []
    i = 0
    while i < len(x) and not isinstance(x[i], list):
        first.append(_atom(x[i]))
        i += 1
    s = '(' + ' '.join(first)
    for e in x[i:]:
        s += '\n' + tabs + dumps(e, indent + 1)
    s += '\n' + '\t' * indent + ')'
    return s


def find(x, key):
    """Erstes Unterelement (key ...)"""
    for e in x:
        if isinstance(e, list) and e and e[0] == key:
            return e
    return None


def findall(x, key):
    return [e for e in x if isinstance(e, list) and e and e[0] == key]


def prop(x, name):
    for e in findall(x, 'property'):
        if e[1] == name:
            return e
    return None


def walk(x):
    yield x
    for e in x:
        if isinstance(e, list):
            yield from walk(e)


def load(path):
    with open(path, encoding='utf-8') as f:
        return loads(f.read())


def save(path, x):
    with open(path, 'w', encoding='utf-8') as f:
        f.write(dumps(x) + '\n')
