"""Shared helpers of template_1206.py: which shapes are the old frame, page number and section of every page."""
import hashlib
import re

EMU = 914400
LOGO_SHA = {'c43d05f1', 'ab229a1c'}   # old faculty logo (top left) and Ghent logo (bottom left) pictures
SW, SH = 9144000, 5143500


def sha8(sh):
    return hashlib.sha1(sh.image.blob).hexdigest()[:8]


def text(sh):
    return sh.text_frame.text.strip() if sh.has_text_frame else ''


def is_frame(sh):
    """True for the old frame: left bar, rotated side title, logos, section footer, page number."""
    n, t = sh.name, text(sh)
    if n.endswith('!!num') or 'section_nav' in n:
        return True
    if re.fullmatch(r'\d\d/\d\d|B\d+', t) and sh.top > 4.3 * EMU:
        return True
    if t.startswith('01 Introduction') and '02 Related' in t:
        return True
    if sh.top > 5.1 * EMU and re.fullmatch(r'(0[1-4])?\s*(Introduction|Related Works|Methodology|Results)?', t) and t:
        return True                                   # owner slides: the section footer as separate texts
    if sh.shape_type == 13 and sh.left < 0.25 * EMU and sh.left + sh.width < 0.45 * EMU:
        return True                                   # owner slides: the side title as a picture
    if sh.left <= 10000 and sh.width < 520000 and sh.height > 4800000:
        return True                                   # left blue bar
    if sh.left < 0 and getattr(sh, 'rotation', 0):
        return True                                   # rotated title on the bar
    if sh.shape_type == 13 and sha8(sh) in LOGO_SHA:
        return True
    return False


def offslide(sh):
    return sh.left >= SW or sh.top >= SH or sh.left + sh.width <= 0 or sh.top + sh.height <= 0


def page_num(s):
    for sh in s.shapes:
        t = text(sh)
        if sh.name.endswith('!!num') or (re.fullmatch(r'\d\d/\d\d|B\d+', t) and sh.top > 4.3 * EMU):
            m = re.fullmatch(r'(\d+)/(\d+)', t)
            return (int(m.group(1)), int(m.group(2))) if m else (t, None)
    return (None, None)


def divider(s):
    """(kind, number) of a section divider page: ('sec', '03'), ('end', 'Thank you'), ('end', 'Backup') or None."""
    names = {sh.name: text(sh) for sh in s.shapes}
    if 'Rectangle 2005562350' in names and 'Google Shape;336;p17' in names:
        t = names['Rectangle 2005562350']
        if re.fullmatch(r'0\d', t):
            return ('sec', t, names.get('Rectangle 2005562351', ''))
        if t in ('Thank you', 'Backup'):
            return ('end', t, '')
    return None
