"""Synthetic headless UI smoke on a CI-provided Chrome, no corpus."""
import json
import shutil
import threading
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright
from spanver.api import Handler

binary = next((shutil.which(n) for n in ('google-chrome','chromium','chromium-browser') if shutil.which(n)), None)
if not binary:
    print('::notice title=P36-Browser::{"status":"unavailable","reason":"no runner Chrome"}')
    raise SystemExit(0)
Handler.backend='lexical'; server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
try:
    with sync_playwright() as p:
        browser=p.chromium.launch(executable_path=binary,headless=True,args=['--no-sandbox'])
        page=browser.new_page();errors=[];page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto(f'http://127.0.0.1:{server.server_port}/',wait_until='load')
        page.fill('#answer','Завод выпускает детали.');page.fill('#doc','Завод выпускает детали.')
        with page.expect_response(lambda r: r.url.endswith('/verify'),timeout=30000) as result: page.click('#run')
        response=result.value;payload=response.json();page.wait_for_function("document.querySelector('#status').textContent.startsWith('готово')")
        visible=page.locator('#summary').is_visible();status=page.locator('#status').inner_text()
        receipt={'status':'success','backend':'lexical','http_status':response.status,'answer_risk':payload['answer_risk'],'summary_visible':visible,'ui_done':status.startswith('готово'),'page_errors':len(errors),'scope':'authored synthetic 1 pair, actual headless browser, not model'}
        assert receipt['http_status']==200 and visible and receipt['ui_done'] and not errors and 0<=payload['answer_risk']<=1
        browser.close();print('::notice title=P36-Browser::'+json.dumps(receipt,ensure_ascii=True,separators=(',',':')))
finally:server.shutdown();server.server_close();thread.join()
