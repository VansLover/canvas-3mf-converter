"""End-to-end tests: opens index.html in a headless browser, converts every test file for both slicers
(each plate on its own, all plates together, and all plates as ZIP) and checks each result with verify.py.

Needs: pip install playwright && python -m playwright install chromium
       checkouts of ElegooSlicer and OrcaSlicer (only src/libslic3r/PrintConfig.cpp and resources/profiles/Elegoo*)
Usage: python3 tests/run_tests.py --elegoo-src PATH --orca-src PATH [--chrome PATH]
"""
import argparse, asyncio, functools, http.server, io, os, re, socketserver, subprocess, sys, tempfile, threading, zipfile
from playwright.async_api import async_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FIX = os.path.join(HERE, 'fixtures')
COSMOS = os.path.join(HERE, 'cosmos_profile.json')
USER_FILAMENT = os.path.join(HERE, 'user_profiles', 'test_filament.json')
MY_SPOOLS = '[{"c":"#e2533c","m":"Elegoo PLA @ECC"},null,{"c":"#ffffff","m":"Elegoo PLA @ECC"},null]' 
EXPECT_LOAD_ERROR = {'flowrate-test-pass1.3mf'}  # geometry only, no Bambu project data
GERMAN = re.compile(r'[äöüÄÖÜß]|\b(Platte|Datei|keine|nicht|wird|Farbe|Farben|und|oder|mit|Drucker|Höhe|Ende|bemalt|belegt)\b')

ap = argparse.ArgumentParser()
ap.add_argument('--elegoo-src', required=True)
ap.add_argument('--orca-src', required=True)
ap.add_argument('--chrome', default=None, help='use an installed Chrome instead of Playwright\'s Chromium')
args = ap.parse_args()
SRC = {'elegoo': args.elegoo_src, 'orca': args.orca_src}

failures = []
own_used = [0]
def count_own(path):
    try:
        import json as _j
        if 'Test PLA Canvas' in _j.loads(zipfile.ZipFile(path).read('Metadata/project_settings.config'))['filament_settings_id']: own_used[0] += 1
    except Exception: pass
def fail(msg):
    failures.append(msg); print('  FAIL', msg)

def verify(path, target):
    env = dict(os.environ, TARGET=target, SLICER_SRC=SRC[target], USERFILAMENTS=USER_FILAMENT)
    if target == 'orca': env['USERPRINTER'] = COSMOS
    r = subprocess.run([sys.executable, os.path.join(HERE, 'verify.py'), path], capture_output=True, text=True, env=env)
    head = (r.stdout.splitlines() or ['(no output)'])[0]
    if r.returncode != 0:
        return False, r.stdout + r.stderr
    return True, head

async def wait_js(page, expr, timeout=180):
    """Polls a JS expression (Playwright's wait_for_function needs 'unsafe-eval', which the page's CSP forbids)."""
    for _ in range(int(timeout * 5)):
        if await page.evaluate(expr): return
        await page.wait_for_timeout(200)
    raise TimeoutError('timeout waiting for ' + expr)

def serve():
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    handler = functools.partial(Quiet, directory=ROOT)
    srv = socketserver.TCPServer(('127.0.0.1', 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f'http://127.0.0.1:{srv.server_address[1]}/index.html'

async def run():
    srv, url = serve()
    tmp = tempfile.mkdtemp()
    n = 0
    async with async_playwright() as p:
        b = await p.chromium.launch(executable_path=args.chrome) if args.chrome else await p.chromium.launch()
        for target, lang in (('elegoo', 'en'), ('orca', 'de')):
            print(f'== {target} ({lang})')
            for name in sorted(os.listdir(FIX)):
                if not name.endswith('.3mf'): continue
                page = await b.new_page(viewport={'width': 1100, 'height': 900}, accept_downloads=True)
                errors = []
                page.on('pageerror', lambda e: errors.append(str(e)))
                page.on('console', lambda m: errors.append(m.text) if m.type == 'error' else None)
                await page.goto(url)
                await page.evaluate(f'localStorage.clear();localStorage.setItem("c3mf.lang",JSON.stringify("{lang}"));localStorage.setItem("c3mf.target",JSON.stringify("{target}"))')
                await page.reload()
                if target == 'orca':  # import the COSMOS printer profile like a user would
                    await page.set_input_files('#cosmosFile', COSMOS)
                    if not await page.evaluate('$("#cosmosErr").hidden'): fail(f'{name}: COSMOS profile import failed')
                if name == sorted(os.listdir(FIX))[0]:  # the page must not be able to send data anywhere
                    r = await page.evaluate('fetch("https://example.com/",{method:"POST",body:"x"}).then(()=>"sent",()=>"blocked")')
                    if r != 'blocked': fail('Content-Security-Policy does not block outgoing requests')
                    await page.wait_for_timeout(300); errors.clear()
                # own filament profile (used in slot 2 of every project) and, for the multi-plate project in the
                # second run, "my spools" plus the suggested print order
                await page.set_input_files('#filFile', USER_FILAMENT)
                if not await page.evaluate('$("#filErr").hidden||$("#filErr").classList.contains("wa")'): fail(f'{name}: own filament import failed: ' + await page.inner_text('#filErr'))
                if target == 'orca' and name == 'synthetic_multiplate.3mf':
                    await page.evaluate(f'store.set("mySpools",{MY_SPOOLS})')
                await page.set_input_files('#file', os.path.join(FIX, name))
                await wait_js(page, '!S.busy')
                if name in EXPECT_LOAD_ERROR:
                    ok = not await page.evaluate('$("#err").hidden')
                    print(f'  {"ok  " if ok else "FAIL"} {name}: load error shown as expected')
                    if not ok: fail(f'{name}: expected a load error')
                    await page.close(); continue
                if await page.evaluate('$("#st2").classList.contains("off")'):
                    fail(f'{name}: did not load: ' + await page.inner_text('#err')); await page.close(); continue
                if lang == 'en':
                    texts = await page.evaluate('''(()=>{const o=[];const w=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);let x;
                        while(x=w.nextNode()){if(x.parentElement.closest("[hidden],script,style,svg"))continue;if(x.textContent.trim())o.push(x.textContent.trim());}
                        document.querySelectorAll("option").forEach(e=>o.push(e.textContent));return o;})()''')
                    left = [t for t in texts if GERMAN.search(t) and not re.search(r'Objekt|Bambu|Elegoo|Generic', t)]
                    if left: fail(f'{name}: German text in English mode: {left[:5]}')
                if await page.evaluate('!!$("#ordApply")'):
                    await page.click('#ordApply'); print(f'  ok   {name}: print order applied: ' + await page.evaluate('JSON.stringify(S.order)'))
                if target == 'orca' and name == 'synthetic_multiplate.3mf' and not await page.evaluate('!!(S.plan&&S.plan[0].spools.some(x=>x&&x.mine))'):
                    fail(f'{name}: my spools not used in the spool plan')
                async def own_filament():  # slot 2 uses the own profile
                    if await page.evaluate('$("#slots select.mat[data-t=\'1\']")!==null'):
                        await page.select_option('#slots select.mat[data-t="1"]', 'Test PLA Canvas')
                plates = [None]
                if not await page.evaluate('$("#plateRow").hidden'):
                    plates = await page.evaluate('[...document.querySelectorAll("#plateSel option")].filter(o=>!o.disabled).map(o=>o.value)')
                for v in plates:
                    if v is not None: await page.select_option('#plateSel', v)
                    await own_filament()
                    await page.click('#go')
                    await page.wait_for_selector('#result:not([hidden])')
                    summary = await page.inner_text('#logsum')
                    if not await page.is_enabled('#go'):
                        fail(f'{name} plate {v}: no download'); continue
                    async with page.expect_download() as dl:
                        await page.click('#go')
                    d = await dl.value
                    out = os.path.join(tmp, f'{target}_{d.suggested_filename}'); await d.save_as(out)
                    ok, info = verify(out, target); n += 1; count_own(out)
                    if 'error' in summary.lower() or 'fehler' in summary.lower(): ok, info = False, summary + '\n' + await page.inner_text('#log')
                    print(f'  {"ok  " if ok else "FAIL"} {name} plate {v if v is not None else "-"}: {summary} | {info.splitlines()[0]}')
                    if not ok: fail(f'{name} plate {v} ({target}):\n{info}')
                if not await page.evaluate('$("#goAll").hidden'):
                    zips = []
                    page.on('download', lambda d: zips.append(d) if d.suggested_filename.endswith('.zip') else None)
                    await page.click('#goAll')  # builds the ZIP; the browser may or may not allow the automatic download
                    await wait_js(page, '!S.busy&&S.out&&S.out.zip')
                    await page.wait_for_timeout(1500)
                    if not zips:  # automatic download not allowed any more: the button now downloads it
                        await page.click('#goAll')
                        for _ in range(60):
                            if zips: break
                            await page.wait_for_timeout(500)
                    if not zips:
                        state = await page.evaluate('JSON.stringify({out:S.out,busy:S.busy,btn:$("#goAll").textContent,disabled:$("#goAll").disabled,result:$("#result").textContent})')
                        fail(f'{name}: ZIP was not downloaded: {state}'); await page.close(); continue
                    data = open(await zips[0].path(), 'rb').read()
                    z = zipfile.ZipFile(io.BytesIO(data))
                    expect = await page.evaluate('platesToZip().length')
                    files3mf = [n for n in z.namelist() if n.endswith('.3mf')]
                    if len(files3mf) != expect: fail(f'{name}: ZIP has {len(files3mf)} 3MF files, expected {expect}')
                    plans = [n for n in z.namelist() if n.endswith('.txt')]
                    plan = z.read(plans[0]).decode('utf-8-sig') if plans else ''
                    if not plans or not all(f in plan for f in files3mf): fail(f'{name}: spool plan missing or incomplete in ZIP')
                    else: print(f'  ok   {name} ZIP/{plans[0]}: lists all {len(files3mf)} plates')
                    for inner in files3mf:
                        out = os.path.join(tmp, f'{target}_zip_{inner}'); open(out, 'wb').write(z.read(inner))
                        ok, info = verify(out, target); n += 1
                        print(f'  {"ok  " if ok else "FAIL"} {name} ZIP/{inner}: {info.splitlines()[0]}')
                        if not ok: fail(f'{name} ZIP/{inner} ({target}):\n{info}')
                if errors: fail(f'{name}: browser errors: {errors}')
                await page.close()
        await b.close()
    srv.shutdown()
    if not own_used[0]: fail('own filament profile was not used in any converted file')
    print(f'\n{n} converted files checked ({own_used[0]} with an own filament profile), {len(failures)} failure(s)')
    for f in failures: print('\n' + f)
    sys.exit(1 if failures else 0)

asyncio.run(run())
