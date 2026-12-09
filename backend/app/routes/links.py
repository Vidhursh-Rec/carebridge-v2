"""Tappable http links for WhatsApp (it ignores carebridge:// and exp:// links).

GET /l/join/<code> shows a small page with an "Open CareBridge" button that opens the app's join
screen with the invite code filled in. The page holds nothing secret beyond the code the link already carries.
"""
import html
import re

from fastapi import APIRouter
from fastapi.responses import HTMLResponse

from app.config import INVITE_LINK_BASE
from app.security import format_code

router = APIRouter(tags=["links"])

_PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Join on CareBridge</title>
<style>body{{margin:0;background:#0f2a24;color:#ebe5d3;font:16px/1.5 system-ui,sans-serif;display:flex;min-height:100vh;
align-items:center;justify-content:center}}main{{max-width:340px;padding:24px;text-align:center}}
h1{{font:600 26px/1.2 Georgia,serif;margin:0 0 8px}}a{{display:block;margin:24px 0 12px;padding:14px;border-radius:999px;
background:#f2b63c;color:#0f2a24;font-weight:700;text-decoration:none}}code{{font:600 18px monospace;letter-spacing:2px;color:#f2b63c}}
p{{color:#9fb0a8;font-size:14px}}</style></head><body><main>
<h1>You're invited to a CareBridge family</h1>
<p>Help with medicines and get missed-dose alerts.</p>
<a href="{app}">Open CareBridge</a>
<p>App not opening? Open CareBridge, choose Family &rarr; First time and type<br><code>{code}</code></p>
</main><script>setTimeout(function(){{location.href={app_js}}},400)</script></body></html>"""


@router.get("/l/join/{code}", response_class=HTMLResponse)
def join_link(code: str):
    clean = re.sub(r"[^A-Z0-9]", "", code.upper())[:32]
    app = INVITE_LINK_BASE + clean
    return _PAGE.format(app=html.escape(app), app_js=repr(app), code=html.escape(format_code(clean)))
