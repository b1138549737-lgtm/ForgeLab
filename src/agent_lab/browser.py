"""Isolated renderer for a public project or its linked GitHub repository. No login, clicks or downloads."""
import json
import sys
from urllib.parse import urlsplit

def visible(page):
    return page.evaluate("""() => {
              let blocks=[...document.querySelectorAll('[class*="description-content"],[class*="tinymce-content"],[class*="appendixTable"],[class*="detail_attachments"],article,main')].filter(e=>e.offsetHeight);
              if(location.hostname==="github.com") blocks=[...document.querySelectorAll('article.markdown-body, article[itemprop="text"]')];
              let lines=blocks.flatMap(e=>e.innerText.split('\\n')).map(t=>t.trim()).filter(Boolean);
              let links=blocks.flatMap(e=>[...e.querySelectorAll('a[href]')].filter(a=>a.offsetHeight).map(a=>a.href));
              return {lines:[...new Set(lines)].slice(0,600).map(x=>x.slice(0,800)),links:[...new Set(links)].slice(0,100).map(x=>x.slice(0,650))};
            }""")


def render(url):
    from playwright.sync_api import sync_playwright
    host=urlsplit(url).netloc
    allowed={"github.com","github.githubassets.com"} if host=="github.com" else {"oshwhub.com","static.oshwhub.com","static.jlc.com"}
    if host not in {"oshwhub.com","github.com"} or not url.startswith("https://"):
        raise ValueError
    with sync_playwright() as p:
        b=p.chromium.launch(channel="msedge",headless=True,chromium_sandbox=True)
        try:
            ctx=b.new_context(accept_downloads=False,service_workers="block",permissions=[])
            page=ctx.new_page()
            rejected=[]
            def status(r):
                if host=="oshwhub.com" and urlsplit(r.url).path.startswith("/api/project/") and r.status in (401,403,418,429) and r.request.resource_type in ("xhr","fetch"):
                    rejected.append(r.status)
            page.on("response",status)
            budget=160
            def guard(route):
                nonlocal budget
                req=route.request
                parsed=urlsplit(req.url)
                budget-=1
                if (budget>=0 and req.method=="GET" and parsed.scheme=="https" and
                    parsed.netloc in allowed and
                    ((req.resource_type=="document" and req.url==url) or
                     req.resource_type in ("stylesheet","script","xhr","fetch"))):
                    route.continue_()
                else:
                    route.abort()
            ctx.route("**/*",guard)
            ctx.route_web_socket("**/*",lambda ws:ws.close())
            page.set_default_timeout(7000)
            response=page.goto(url,wait_until="domcontentloaded",timeout=19000)
            if not response or response.status!=200:
                return {"error":"HTTP "+str(response.status if response else "unknown")}
            for _ in range(12):
                page.wait_for_timeout(550)
                if rejected:
                    break
                page.mouse.wheel(0,900)
                if _>=3 and page.locator("table a[href]").count():
                    break
            if any(w in page.title() for w in ("验证","拦截","登录")):
                return {"error":"access"}
            if rejected:
                return {"error":"HTTP "+str(rejected[0])}
            if page.locator("body").get_by_text("您访问的工程未发布或不存在",exact=True).count():
                return {"error":"access"}
            return visible(page)
        finally:
            b.close()


if __name__=="__main__":
    try:
        print(json.dumps(render(sys.argv[1])))
    except Exception as e:
        print(json.dumps({"error":type(e).__name__}))
