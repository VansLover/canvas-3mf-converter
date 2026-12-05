"""Renders the app icons (icons/*.png) from the Canvas logo.  python tools/make_icons.py"""
import asyncio,os
from playwright.async_api import async_playwright
OUT=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'icons')
UNIT='''<defs><pattern id="knurl" width="2" height="2" patternUnits="userSpaceOnUse"><rect width="2" height="2" fill="#2a2d31"/><circle cx="1" cy="1" r=".55" fill="#4a4f56"/></pattern>
<radialGradient id="bg" cx="50%" cy="30%" r="80%"><stop offset="0" stop-color="#22252a"/><stop offset="1" stop-color="#0a0a0b"/></radialGradient></defs>'''
def unit(): return '''<rect x="1" y="1" width="42" height="15" rx="3" fill="#0d0e10" stroke="#3a3e44"/>
<path d="M10 5V4h2M10 12v1h2M34 5V4h-2M34 13h-2v-1" fill="none" stroke="#e9ecef" stroke-width=".8" stroke-linecap="round"/>
<circle cx="22" cy="8.5" r="1.3" fill="#3fd47e"/>
<path d="M19 6.3a3.4 3.4 0 0 0 0 4.4M25 6.3a3.4 3.4 0 0 1 0 4.4" fill="none" stroke="#9aa0a7" stroke-width=".7" stroke-linecap="round"/>
<rect x="2" y="16" width="40" height="5" rx="1" fill="url(#knurl)" stroke="#3a3e44" stroke-width=".6"/>
<g stroke-width="2.4" stroke-linecap="round"><path d="M9 22v6" stroke="#e2533c"/><path d="M17 22v6" stroke="#f2c230"/><path d="M27 22v6" stroke="#2f8f5b"/><path d="M35 22v6" stroke="#2f6fbe"/></g>'''
def svg(size,maskable,round_=True):
    frac=0.56 if maskable else 0.74
    w=size*frac;s=w/44;h=30*s;x=(size-w)/2;y=(size-h)/2
    bg=f'<rect width="{size}" height="{size}" rx="{0 if (maskable or not round_) else size*0.2}" fill="url(#bg)"/>'
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 {size} {size}">{UNIT}{bg}<g transform="translate({x} {y}) scale({s})">{unit()}</g></svg>'
async def main():
    async with async_playwright() as p:
        b=await p.chromium.launch()
        for name,size,mk,rnd in [('icon-192',192,False,True),('icon-512',512,False,True),('icon-maskable-512',512,True,False),('apple-touch-icon',180,False,False)]:
            pg=await b.new_page(viewport={'width':size,'height':size})
            await pg.set_content(f'<html><body style="margin:0;background:transparent">{svg(size,mk,rnd)}</body></html>')
            await pg.screenshot(path=os.path.join(OUT,f'{name}.png'),omit_background=True,clip={'x':0,'y':0,'width':size,'height':size})
        await b.close()
    from PIL import Image  # verlustarm auf 256 Farben verkleinern (≈ 30× kleiner)
    for f in os.listdir(OUT):
        p=os.path.join(OUT,f);Image.open(p).convert('RGBA').quantize(colors=256,method=Image.Quantize.FASTOCTREE,dither=Image.Dither.NONE).save(p,optimize=True)
asyncio.run(main())
