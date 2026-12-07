"""Exercise public-facing brand and original tool in real Chromium."""
from pathlib import Path
import http.server, threading, functools
from playwright.sync_api import sync_playwright, expect
root=Path(__file__).resolve().parents[1]
server=http.server.ThreadingHTTPServer(("127.0.0.1",0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(root)))
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f"http://127.0.0.1:{server.server_port}/"
try:
    with sync_playwright() as p:
        browser=p.chromium.launch()
        for width in (360,390,1280):
            ctx=browser.new_context(viewport={"width":width,"height":900},reduced_motion="reduce")
            page=ctx.new_page()
            errors=[]
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.goto(url)
            expect(page.locator("#summary")).not_to_contain_text("正在加载数据")
            expect(page.locator("#summary")).not_to_contain_text("数据暂时不可用")
            page.locator('[data-tab="hackathons"]').click()
            expect(page.locator('[data-tab="hackathons"]')).to_have_attribute("aria-selected","true")
            page.locator('[data-tab="resources"]').click()
            page.locator("#query").fill("nonexistent-xyz987")
            page.locator("#query").fill("")
            selector="#wechat"
            status="#notice"
            for href in ("https://metaver.vip/","https://www.a6no1.cn/","https://metaver.vip/services"):
                expect(page.locator(f'a[href="{href}"]').last).to_be_visible()
            expect(page.locator("#brand-contact")).to_contain_text("AIPMAndy")
            page.evaluate("() => { Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async v=>{window.__brandCopied=v}}}) }")
            page.locator(selector).click()
            expect(page.locator(status)).to_contain_text("已复制")
            assert page.evaluate("window.__brandCopied")=="AIPMAndy"
            page.evaluate("() => { navigator.clipboard.writeText=async()=>{throw Error('denied')}; }")
            page.locator(selector).click()
            expect(page.locator(status)).to_contain_text("手动")
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),width
            assert not errors,errors
            ctx.close()
            print(f"PASS {width}px: brand links, clipboard success/failure, original functionality, no overflow")
        browser.close()
finally:server.shutdown()
