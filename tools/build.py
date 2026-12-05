"""Builds the website from src/: index.html (one self-contained file), manifest.webmanifest and sw.js.

  python tools/build.py            write the files
  python tools/build.py --check    only check that the committed files are up to date (used by the tests)

The version number is set below and appears in the footer, the service worker cache and the bug report hint."""
import json, os, sys
VERSION = '1.4.0'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = lambda *p: open(os.path.join(ROOT, 'src', *p), encoding='utf-8').read()

def outputs():
    head = S('head.html').replace('@@JSZIP@@', S('vendor', 'jszip.min.js'))
    script = S('script.html').replace('@@PROFILES_ORCA@@', S('profiles_orca.b64')).replace('@@PROFILES@@', S('profiles_elegoo.b64'))
    html = (head + '\n' + S('style.html') + '\n' + S('body.html') + '\n' + script).replace('@@VERSION@@', VERSION)
    assert '@@' not in html, 'unreplaced placeholder'
    manifest = json.dumps({
        "name": "Canvas 3MF Converter", "short_name": "Canvas 3MF",
        "description": "Convert multicolor Bambu Lab 3MF projects for the Elegoo Centauri Carbon with Canvas",
        "start_url": "./", "scope": "./", "display": "standalone", "background_color": "#0a0a0b", "theme_color": "#0a0a0b",
        "icons": [{"src": "icons/icon-192.png", "sizes": "192x192", "type": "image/png"},
                  {"src": "icons/icon-512.png", "sizes": "512x512", "type": "image/png"},
                  {"src": "icons/icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}],
        "file_handlers": [{"action": "./", "accept": {"model/3mf": [".3mf"]}}]}, indent=2)
    return {'index.html': html, 'manifest.webmanifest': manifest, 'sw.js': S('sw.js').replace('@@VERSION@@', VERSION)}

if __name__ == '__main__':
    stale = []
    for name, data in outputs().items():
        path = os.path.join(ROOT, name)
        cur = open(path, encoding='utf-8').read() if os.path.exists(path) else None
        if '--check' in sys.argv:
            if cur != data: stale.append(name)
        elif cur != data:
            open(path, 'w', encoding='utf-8', newline='\n').write(data); print('written', name)
    if stale:
        sys.exit('out of date (run python tools/build.py): ' + ', '.join(stale))
    print('v' + VERSION, 'ok')
