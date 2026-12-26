"""Every piece of the `tones` sheet as a browser lays it out, on both pages, to compare platforms."""
import json, sys, time, tempfile, pathlib, subprocess
sys.path.insert(0, 'tests')
import test_derivation_report as t
from hertzforge.core.report import Report
from hertzforge.record import _Chrome, find_chrome
from hertzforge.report import derivation as told, one_page, render_html

PIECES = """(() => { const out = [];
  for (const each of document.querySelectorAll('section, section *')) {
    const own = [...each.childNodes].filter(n => n.nodeType === 3 && n.textContent.trim()).map(n => n.textContent.trim()).join(' ');
    if (!own && each.tagName !== 'SECTION' && each.tagName !== 'TABLE' && each.tagName !== 'CANVAS') continue;
    const r = each.getBoundingClientRect(); const s = getComputedStyle(each);
    out.push([each.tagName, (each.className + '').slice(0, 30), Math.round(r.top * 100) / 100, Math.round(r.height * 100) / 100,
              Math.round(r.width * 100) / 100, s.fontSize, s.lineHeight, own.slice(0, 70)]); }
  const fonts = [...document.fonts].map(f => f.family + ' ' + f.status + ' ' + f.unicodeRange.slice(0, 40));
  return [out, fonts, navigator.userAgent] })()"""

kind = sys.argv[2] if len(sys.argv) > 2 else 'tones'
project = t.SHEETS[kind]()
(_name, record), = told._issued_in(project)
(held, page, _of, _record), = told._read([('Record', record)], project)
laid, blocks = told._laid_out(page), told.sheet_blocks(page)
project.add('Printed', Report('Before', blocks))
drawn = project._viewer_export('Printed'), render_html(project['Printed'], project)
script = t.LAID.replace('PLOTS', str(len(laid['plots']))).replace('BLOCKS', str(len(blocks)))
chrome = find_chrome()
print('browser', chrome)
tmp = pathlib.Path(tempfile.mkdtemp())
found = {}
for which, style, html in zip(('shell', 'core'), one_page.DRAWN, drawn, strict=True):
    said = one_page.height(style, told._title_said(held['title']), told._facts_with(page, laid), len(laid['plots']),
                           told._caption_said(page, len(laid['plots'])), laid['tables'], laid['note'], laid['close'], laid['beside'])
    (tmp / 'page.html').write_text(html, encoding='utf-8')
    browser = _Chrome(chrome, 1000, 1000)
    try:
        browser.call('Emulation.setDeviceMetricsOverride', {'width': round(one_page.WIDTH), 'height': 1000, 'deviceScaleFactor': 1, 'mobile': False})
        browser.call('Emulation.setEmulatedMedia', {'media': 'print'})
        browser.call('Page.enable')
        browser.call('Page.navigate', {'url': (tmp / 'page.html').as_uri()})
        deadline, last = time.monotonic() + 30, None
        while (now := browser.evaluate(script)) is None or now != last:
            assert time.monotonic() < deadline
            last = now; time.sleep(0.4)
        pieces, fonts, agent = browser.evaluate(PIECES)
    finally:
        browser.close()
    print(which, 'said', round(said, 2), 'laid out', now[0], 'pieces', len(pieces), agent[-60:])
    found[which] = {'said': said, 'laid': now[0], 'pieces': pieces, 'fonts': fonts, 'agent': agent}
pathlib.Path(sys.argv[1]).write_text(json.dumps(found, indent=0))
