import sys, html, json, asyncio
sys.path.insert(0, './gen')
import common
from content_es import ES
from content_ar import AR
from content_en import EN

CSS = r"""
@page { size: A4; margin: 16mm 14mm 16mm 14mm; }
* { box-sizing: border-box; }
html { -webkit-print-color-adjust: exact; print-color-adjust: exact; }
body { font-family: 'Noto Sans', 'Noto Sans Arabic', sans-serif; font-size: 9.6pt; line-height: 1.5;
       color: #1d2433; margin: 0; }
body.rtl { font-family: 'Noto Sans Arabic', 'Noto Sans', sans-serif; font-size: 9.8pt; line-height: 1.65; }
.ltr { direction: ltr; unicode-bidi: isolate; }
header.doc { border-bottom: 3px solid #0f4c81; padding-bottom: 8px; margin-bottom: 10px; }
.kicker { color: #0f4c81; font-weight: 700; font-size: 8.4pt; letter-spacing: .02em; }
h1 { font-size: 19pt; margin: 4px 0 2px; color: #0b2545; line-height: 1.25; }
.sub { color: #4a5568; font-size: 9.6pt; }
.meta { margin-top: 6px; display: flex; gap: 6px; flex-wrap: wrap; }
.chip { background: #e8f0f8; color: #0f4c81; border-radius: 10px; padding: 1px 9px; font-size: 8pt; font-weight: 600; }
.chip.warn { background: #fdecea; color: #a61b1b; }
h2 { font-size: 12.6pt; color: #0b2545; margin: 16px 0 6px; padding: 3px 10px; background: #eef3f9;
     border-inline-start: 4px solid #0f4c81; break-after: avoid; }
h3 { font-size: 10.4pt; color: #0f4c81; margin: 10px 0 4px; break-after: avoid; }
p { margin: 4px 0 6px; }
ul, ol { margin: 4px 0 6px; padding-inline-start: 20px; }
li { margin: 2px 0; }
.box { border: 1px solid #c9d6e6; background: #f7faff; border-radius: 6px; padding: 8px 12px; margin: 8px 0; break-inside: avoid; }
.box.red { border-color: #f1b5b0; background: #fff6f5; }
.box h4 { margin: 0 0 4px; font-size: 10pt; color: #0b2545; }
.box.red h4 { color: #a61b1b; }
table { width: 100%; border-collapse: collapse; margin: 6px 0 10px; font-size: 8.5pt; }
body.rtl table { font-size: 8.7pt; }
th { background: #0f4c81; color: #fff; text-align: start; padding: 4px 6px; font-weight: 600; }
td { border-bottom: 1px solid #dde4ee; padding: 4px 6px; vertical-align: top; text-align: start; }
tr:nth-child(even) td { background: #f8fafc; }
tr { break-inside: avoid; }
td.num { white-space: nowrap; }
.pri { display: inline-block; border-radius: 8px; padding: 0 7px; font-size: 7.6pt; font-weight: 700; white-space: nowrap; }
.p1 { background: #fde2e1; color: #a61b1b; } .p2 { background: #fff1d6; color: #8a5a00; } .p3 { background: #e3f1e6; color: #1f6b33; }
pre { direction: ltr; text-align: left; unicode-bidi: isolate; font-family: 'DejaVu Sans Mono', monospace; font-size: 6.55pt;
      line-height: 1.38; background: #f4f6f9; border: 1px solid #d5dce6; border-radius: 6px; padding: 8px 9px; margin: 6px 0 10px;
      white-space: pre; overflow: hidden; break-inside: avoid; color: #111827; }
pre.code { font-size: 6.7pt; background: #0f172a; color: #e2e8f0; border-color: #0f172a; break-inside: auto; }
pre.code .c { color: #94a3b8; }
code { font-family: 'DejaVu Sans Mono', monospace; font-size: 8pt; background: #eef2f7; padding: 0 3px; border-radius: 3px; direction: ltr; unicode-bidi: isolate; }
.cap { font-size: 8pt; color: #4a5568; margin-top: -6px; margin-bottom: 8px; }
.sign { margin-top: 14px; border-top: 1px solid #c9d6e6; padding-top: 6px; font-size: 8.2pt; color: #4a5568; }
.pb { break-before: page; }
"""

def code_html(src):
    out = []
    for line in src.split('\n'):
        e = html.escape(line)
        i = e.find('//')
        if i >= 0:
            e = e[:i] + '<span class="c">' + e[i:] + '</span>'
        out.append(e)
    return '\n'.join(out)

def table(head, rows, numcols=()):
    h = ''.join(f'<th>{c}</th>' for c in head)
    body = ''
    for r in rows:
        body += '<tr>' + ''.join(f'<td{" class=num" if i in numcols else ""}>{c}</td>' for i, c in enumerate(r)) + '</tr>'
    return f'<table><thead><tr>{h}</tr></thead><tbody>{body}</tbody></table>'

PRI = {1: 'p1', 2: 'p2', 3: 'p3'}

def render(L):
    t = L['t']
    o = []
    o.append(f'<header class="doc"><div class="kicker">{t["kicker"]}</div><h1>{t["title"]}</h1>'
             f'<div class="sub">{t["subtitle"]}</div><div class="meta">' +
             ''.join(f'<span class="chip">{c}</span>' for c in t['chips']) +
             f'<span class="chip warn">{t["chip_warn"]}</span></div></header>')
    o.append(f'<div class="box"><h4>{t["new_h"]}</h4><ul>' + ''.join(f'<li>{x}</li>' for x in t['new']) + '</ul></div>')
    # 1 specs
    o.append(f'<h2>{t["s1"]}</h2>')
    o.append(table(t['spec_head'], t['spec']))
    # 2 corrections
    o.append(f'<h2>{t["s2"]}</h2><p>{t["s2_intro"]}</p>')
    rows = [[str(i + 1), f'<span class="pri {PRI[p]}">{t["prio"][p]}</span>', a, b] for i, (p, a, b) in enumerate(t['fixes'])]
    o.append(table(t['fix_head'], rows, numcols=(0, 1)))
    # 3 schematics
    o.append(f'<h2 class="pb">{t["s3"]}</h2><p>{t["s3_intro"]}</p>')
    for key, (h, cap) in zip(['SCH_INPUT', 'SCH_POWER', 'SCH_SENSE', 'SCH_PROT'], t['sch']):
        o.append(f'<h3>{h}</h3><pre>{html.escape(getattr(common, key))}</pre>')
        if cap: o.append(f'<div class="cap">{cap}</div>')
    # 4 BOM
    o.append(f'<h2 class="pb">{t["s4"]}</h2>')
    o.append(table(t['bom_head'], t['bom']))
    # 5 firmware
    o.append(f'<h2>{t["s5"]}</h2><ul>' + ''.join(f'<li>{x}</li>' for x in t['fw_notes']) + '</ul>')
    o.append(f'<pre class="code">{code_html(common.FIRMWARE)}</pre>')
    # 6 calcs
    o.append(f'<h2>{t["s6"]}</h2>')
    o.append(table(t['calc_head'], t['calc']))
    # 7 commissioning
    o.append(f'<h2>{t["s7"]}</h2>')
    o.append(table(t['test_head'], [[str(i + 1), a, b] for i, (a, b) in enumerate(t['tests'])], numcols=(0,)))
    # 8 safety + upgrades
    o.append(f'<h2>{t["s8"]}</h2><div class="box red"><h4>{t["warn_h"]}</h4><ul>' + ''.join(f'<li>{x}</li>' for x in t['warn']) + '</ul></div>')
    o.append(f'<h3>{t["up_h"]}</h3><ul>' + ''.join(f'<li>{x}</li>' for x in t['up']) + '</ul>')
    o.append(f'<div class="sign">{t["sign"]}</div>')
    d = 'rtl' if L['rtl'] else 'ltr'
    return (f'<!DOCTYPE html><html lang="{L["lang"]}" dir="{d}"><head><meta charset="utf-8"><title>{t["doc_title"]}</title>'
            f'<style>{CSS}</style></head><body class="{d}">' + '\n'.join(o) + '</body></html>')


import os
out='./out'; os.makedirs(out, exist_ok=True)
jobs=[]
for L in (EN, ES, AR):
    open(f'{out}/{L["file"]}.html','w').write(render(L))
    foot=(f'<div style="width:100%;font-family:Noto Sans,Noto Sans Arabic;font-size:7pt;color:#6b7280;padding:0 13mm;'
          f'display:flex;justify-content:space-between;direction:{"rtl" if L["rtl"] else "ltr"}">'
          f'<span>{L["t"]["footer"]}</span><span style="direction:ltr"><span class="pageNumber"></span> / <span class="totalPages"></span></span></div>')
    jobs.append(dict(html=f'{out}/{L["file"]}.html', pdf=f'{out}/{L["file"]}.pdf', foot=foot))
open(f'{out}/jobs.json','w').write(json.dumps(jobs))
