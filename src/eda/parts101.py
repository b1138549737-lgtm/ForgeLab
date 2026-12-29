"""Preserve the source model separately from the human-readable BOM label."""
import re


_OMIT = re.compile(
    r'(?<![A-Z0-9])(?:DNP|DNI|DNF|DO NOT (?:POPULATE|FIT|INSTALL)|NOT FITTED)(?![A-Z0-9])'
    r'|不装|不焊|不贴|空焊|未装|未焊|无需购买', re.I)
# NC on its own may denote a vacant slot. In a relay or switch name it
# often describes the normally closed contact, not an assembly choice.
_NC = re.compile(r'N/?C', re.I)
_OPTION = re.compile(r'选配|选装|可选|替代|按需|备用|预留|\bOPTIONAL\b', re.I)
_UNKNOWN = re.compile(
    r'[-—?./]*|TBD|TBC|UNKNOWN|UNDEFINED|NULL|NONE|N/?A|待定|未定|未注明|待核(?:型号)?|'
    r'型号(?:未知|未注明|待核)|规格待补|未知|无|TEST[ _-]?POINT', re.I)


def mount_note(row):
    """Read known mount columns without forwarding the rest of the source row."""
    for key, value in row.items():
        field = str(key).strip().casefold()
        flag = str(value).strip().casefold()
        if field in ('dnp', 'dni', 'dnf') and flag in ('1', 'yes', 'y', 'true', 'x', '是', '✓'):
            return 'DNP'
        if field in ('mount', 'populate', 'fitted', '是否贴装', '是否焊接', '是否安装', '装配', '贴装') and flag in (
                '0', 'no', 'n', 'false', '否'):
            return '不装'
        if field in ('note', 'remark', 'remarks', 'notes', '备注', '说明', 'status', 'dnp', 'dni', 'dnf'):
            if _NC.fullmatch(flag) or _OMIT.search(flag) or _OPTION.search(flag):
                return '选配或不装'
    return ''


def identity(model, *, label='', status='', note=''):
    """A quantity may be structurally valid even when the model is missing."""
    model = str(model or '').strip()
    text = ' '.join((model, label, status, note))
    hold = any(_NC.fullmatch(field.strip()) for field in (model, label, status, note))
    hold = hold or bool(_OMIT.search(text) or _OPTION.search(text))
    if not model and re.search(r'(?i)\btest[ _-]?point\b|测试焊盘', label):
        reason = '测试焊盘，通常无需单独购买或焊接'
    elif hold:
        reason = '有选配或不装标记，请核对同版装配说明'
    elif _UNKNOWN.fullmatch(model):
        reason = '原表未注明型号，请核对同版 BOM'
    else:
        reason = ''
    return dict(hold101=hold,
                model101='' if _UNKNOWN.fullmatch(model) or _OMIT.fullmatch(model) or _NC.fullmatch(model) else model,
                reason101=reason)
