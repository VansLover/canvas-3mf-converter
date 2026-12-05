"""Renders docs/screenshot.png and docs/social-preview.png (link preview, 1280×640) from the built page,
using the synthetic test project.   python tools/make_screenshots.py"""
import asyncio, base64, functools, http.server, os, socketserver, threading
from playwright.async_api import async_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIXTURE = os.path.join(ROOT, 'tests', 'fixtures', 'synthetic_multiplate.3mf')

def serve():
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    srv = socketserver.TCPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f'http://127.0.0.1:{srv.server_address[1]}/index.html'

SOCIAL = '''<html><head><style>
body{margin:0;width:1280px;height:640px;overflow:hidden;font-family:Inter,"Segoe UI",system-ui,sans-serif;color:#e9ecef;
 background:radial-gradient(900px 500px at 15% -10%,rgb(255 255 255/.09),transparent 70%),linear-gradient(#141518,#0a0a0b)}
.l{position:absolute;left:72px;top:0;bottom:0;width:520px;display:flex;flex-direction:column;justify-content:center}
.brand{display:flex;align-items:center;gap:14px;font-weight:700;letter-spacing:.22em;font-size:20px;text-transform:uppercase}
.brand small{font-weight:500;letter-spacing:.12em;color:#8b9098;font-size:16px}
h1{font-size:50px;line-height:58px;margin:34px 0 18px;font-weight:650;letter-spacing:-.015em}
p{font-size:22px;line-height:32px;color:#b8bcc2;margin:0}
.chips{display:flex;gap:10px;margin-top:34px;flex-wrap:wrap}
.chips span{border:1px solid #2c2f34;border-radius:999px;padding:7px 14px;font-size:16px;color:#cfd3d8;background:#16171a}
.chips span.g{color:#3fd47e;border-color:rgb(63 212 126/.45)}
.r{position:absolute;left:640px;top:56px;width:600px;height:528px;border-radius:16px;overflow:hidden;
 box-shadow:0 0 0 1px #2c2f34,0 0 0 8px #17191b,0 0 0 9px #33363b,0 30px 60px -20px rgb(0 0 0/.9)}
.r img{width:100%;display:block}
.r:after{content:"";position:absolute;inset:auto 0 0 0;height:90px;background:linear-gradient(transparent,#0f1012)}
</style></head><body>
<div class="l"><div class="brand">@@LOGO@@<span>Canvas 3MF</span><small>Converter</small></div>
<h1>Multicolour Bambu projects for the Centauri Carbon</h1>
<p>MakerWorld &amp; Bambu Studio 3MF → four Canvas slots, ready for Elegoo Slicer or OrcaSlicer with COSMOS.</p>
<div class="chips"><span class="g">Free &amp; open source</span><span>Runs in your browser</span><span>EN · DE</span></div></div>
<div class="r"><img src="data:image/png;base64,@@SHOT@@"></div>
</body></html>'''

async def main():
    srv, url = serve()
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={'width': 1100, 'height': 900}, locale='en-US')
        await pg.goto(url); await pg.evaluate('localStorage.clear()'); await pg.reload()
        await pg.set_input_files('#file', FIXTURE); await pg.wait_for_selector('#st2:not(.off)')
        await pg.click('#plateThumbs .thumb[data-i="2"]'); await pg.wait_for_timeout(400)
        await pg.screenshot(path=os.path.join(ROOT, 'docs', 'screenshot.png'), clip={'x': 0, 'y': 0, 'width': 1100, 'height': 1500}, full_page=True)
        box = await pg.evaluate('(()=>{const a=$("#plateRow").getBoundingClientRect(),b=$("#slots").getBoundingClientRect();return {x:a.left-20,y:a.top+scrollY-20,width:b.right-a.left+40,height:(b.right-a.left+40)*0.88}})()')
        shot = base64.b64encode(await pg.screenshot(clip=box, full_page=True)).decode()
        logo = await pg.evaluate('document.querySelector(".brand svg").outerHTML')
        sp = await b.new_page(viewport={'width': 1280, 'height': 640})
        await sp.set_content(SOCIAL.replace('@@SHOT@@', shot).replace('@@LOGO@@', logo.replace('class="cvs"', 'width="64" height="44" style="--ac:#3fd47e"')))
        await sp.screenshot(path=os.path.join(ROOT, 'docs', 'social-preview.png'))
        await b.close()
    srv.shutdown(); print('docs/screenshot.png, docs/social-preview.png')

asyncio.run(main())
