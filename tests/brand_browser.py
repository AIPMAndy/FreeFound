"""Real Chromium browser regression; screenshots are evidence, not a visual sign-off."""
from pathlib import Path
import functools, http.server, threading, hashlib, os, time, urllib.request
from playwright.sync_api import sync_playwright, expect
root=Path(__file__).resolve().parents[1]
out=root/"brand-evidence"
out.mkdir(exist_ok=True)
def serve(directory):
    server=http.server.ThreadingHTTPServer(("127.0.0.1",0),functools.partial(http.server.SimpleHTTPRequestHandler,directory=str(directory)))
    threading.Thread(target=server.serve_forever,daemon=True).start()
    return server,f"http://127.0.0.1:{server.server_port}/"
server,url=serve(root)
base,baseline=serve(root/"baseline") if (root/"baseline").is_dir() else (None,None)
live=os.environ.get("BRAND_LIVE_URL")
def verify_live():
    expected=(root/"index.html").read_bytes()
    for attempt in range(20):
        try:
            with urllib.request.urlopen(live,timeout=15) as response:
                assert response.status==200
                actual=response.read()
            if hashlib.sha256(actual).digest()==hashlib.sha256(expected).digest():
                print("LIVE HTTP 200 SHA256",hashlib.sha256(actual).hexdigest())
                return
        except (OSError,AssertionError):
            pass
        time.sleep(15)
    raise AssertionError("Public index does not match the checked-out candidate")
try:
    if live: verify_live()
    with sync_playwright() as p:
        browser=p.chromium.launch()
        for width in (360,390,1280):
            for scheme in ("light","dark"):
                ctx=browser.new_context(locale='zh-CN',viewport={"width":width,"height":900},color_scheme=scheme,reduced_motion="reduce",has_touch=width<500,permissions=["clipboard-read","clipboard-write"])
                page=ctx.new_page()
                errors=[]
                page.on("pageerror",lambda e:errors.append(str(e)))
                if baseline and not live:
                    page.goto(baseline)
                    page.screenshot(path=str(out/f"{width}-{scheme}-before-hero.png"))
                    page.locator("#wechat").scroll_into_view_if_needed()
                    page.screenshot(path=str(out/f"{width}-{scheme}-before-contact.png"))
                    errors.clear()
                page.goto(live or url)
                expect(page.locator("#summary")).not_to_contain_text("正在加载数据")
                expect(page.locator("#summary")).not_to_contain_text("数据暂时不可用")
                page.locator('[data-tab="hackathons"]').click()
                expect(page.locator('[data-tab="hackathons"]')).to_have_attribute("aria-selected","true")
                page.locator('[data-tab="resources"]').click()
                page.locator("#query").fill("nonexistent-xyz987")
                page.locator("#query").fill("")

                selector="#wechat"
                status="#notice"
                for href in ("https://x.com/AIPMAndy","https://metaver.vip/","https://www.a6no1.cn/","https://metaver.vip/services"):
                    expect(page.locator(f'a[href="{href}"]').last).to_be_visible()
                expect(page.locator("#brand-contact")).to_contain_text("AIPMAndy")

                page.screenshot(path=str(out/f"{width}-{scheme}-after-task.png"))
                page.locator(selector).scroll_into_view_if_needed()
                page.screenshot(path=str(out/f"{width}-{scheme}-after-contact.png"))
                page.locator(selector).focus()
                expect(page.locator(selector)).to_be_focused()
                page.keyboard.press("Enter")
                expect(page.locator(status)).to_contain_text("已复制")
                assert page.evaluate("navigator.clipboard.readText()")=="AIPMAndy"
                if width<500:
                    page.locator(selector).tap()
                    expect(page.locator(status)).to_contain_text("已复制")
                page.evaluate("Object.defineProperty(navigator,'clipboard',{configurable:true,value:{writeText:async()=>{throw Error('denied')}}})")
                page.locator(selector).click()
                expect(page.locator(status)).to_contain_text("手动")
                assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"),(width,scheme)
                assert page.evaluate("matchMedia('(prefers-reduced-motion: reduce)').matches")
                assert not errors,errors
                page.screenshot(path=str(out/f"{width}-{scheme}-failure.png"))
                ctx.close()
                print(f"PASS {width} {scheme}: real clipboard, failure, keyboard, links, tool, no overflow")
        browser.close()
    if live: verify_live()
finally:
    server.shutdown()
    if base: base.shutdown()
