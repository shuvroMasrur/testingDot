"""WSGI browser front end. Use only synthetic test enquiries."""
import hmac
import html
import os
from urllib.parse import parse_qs

from decision_demo import MODEL, SAMPLE, recommendation, suggest

EXAMPLES = {
    "demo": (SAMPLE, "retail_demo"),
    "setup": ("Our trial is over. Can you help import the sample catalogue and train two staff?", "implementation"),
    "support": ("The receipt printer stopped working after I restarted the till.", "support"),
    "unclear": ("Hello, I need help with something, but I'm not sure which product.", "manual_review"),
}
LABELS = {"retail_demo": "Retail demo", "implementation": "Implementation", "support": "Support", "manual_review": "Manual review"}
ESC = html.escape

STYLE = """
:root{color-scheme:light;--ink:#17263a;--muted:#4d6179;--line:#d9e4ef;--accent:#1c5a8d}
*{box-sizing:border-box}body{margin:0;background:#eff5fb;color:var(--ink);font:1rem/1.55 system-ui,sans-serif}
main{max-width:720px;margin:clamp(1.25rem,6vw,5rem) auto;padding:0 1rem}
article{background:white;border:1px solid var(--line);border-radius:1.3rem;padding:clamp(1.2rem,4vw,2.5rem)}
h1{line-height:1.1;font-size:clamp(1.9rem,5vw,3rem);margin:.25em 0}.tag{color:var(--accent);font-weight:700}
p{color:var(--muted)}label{display:block;font-weight:650;margin-top:1.25rem}
select,input,button{display:block;width:100%;border:1px solid #8499af;padding:.7rem;border-radius:.6rem;font:inherit;margin-top:.4rem;background:white;color:var(--ink)}
button{background:#104775;color:#fff;border-color:#104775;font-weight:700;cursor:pointer;margin-top:1rem}
:focus-visible{outline:3px solid #0a6abe;outline-offset:3px}.result{border:1px solid var(--line);background:#f5f9fe;border-radius:.8rem;padding:1rem;margin-top:1.3rem}
.result p{margin:.3rem 0}.result h2{margin:.2rem 0}.note{font-size:.9rem}
"""


def response(start, status, markup):
    body = markup.encode("utf-8")
    start(status, [
        ("Content-Type", "text/html; charset=utf-8"),
        ("Content-Length", str(len(body))),
        ("Cache-Control", "no-store"),
        ("X-Content-Type-Options", "nosniff"),
        ("X-Frame-Options", "DENY"),
        ("Referrer-Policy", "no-referrer"),
        ("Content-Security-Policy", "default-src 'none'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'"),
    ])
    return [body]


def render(live_ready, example="demo", result=None, error=None, live=False):
    options = "".join(
        f'<option value="{k}"{" selected" if k == example else ""}>{ESC(v[0])}</option>'
        for k, v in EXAMPLES.items()
    )
    live_form = (f"""<form action="/" method="post">
      <label for="example-live">Example for a live model run</label>
      <select id="example-live" name="example">{options}</select>
      <label for="access">Live demo access password</label>
      <input id="access" name="access" type="password" required maxlength="128" autocomplete="current-password">
      <p class="note">This sends only the selected fictional example to Google.</p>
      <button>Run Gemini Decision 1</button></form>"""
      if live_ready else '<p class="note">Live Gemini calls are not configured on this server.</p>')
    output = ""
    if error:
        output = f'<section class="result" role="alert">{ESC(error)}</section>'
    elif result is not None:
        mode = "Live Gemini result" if live else "Offline example, not a model result"
        confidence = result["confidence"]
        score = (f"<p>Model confidence: {confidence:.0%}</p>" if live and confidence is not None else "")
        queue = LABELS[result["suggested_queue"]]
        output = f'<section class="result"><p>{mode}</p><h2>{queue}</h2>{score}</section>'
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Gemini Decisions Demo</title>
<style>{STYLE}</style></head><body><main><article><p class="tag">Gemini Decisions · Retail enquiry demo</p>
<h1>Where should this enquiry go?</h1><p>Try a fictional enquiry. The result is a suggestion only. Nothing is routed or sent to a customer.</p>
<form action="/" method="get"><label for="example">Offline example</label>
<select id="example" name="example">{options}</select><button>Show sample result</button></form>
{live_form}{output}</article></main></body></html>"""


def application(environ, start_response):
    key = os.environ.get("GEMINI_API_KEY", "").strip()
    password = os.environ.get("HROS_DEMO_PASSWORD", "")
    origin = os.environ.get("HROS_DEMO_ORIGIN", "https://hros.flyntox.com")
    live_ready = bool(key and 16 <= len(password) <= 128)
    page = lambda status="200 OK", **kw: response(start_response, status, render(live_ready, **kw))
    if environ.get("PATH_INFO") != "/":
        return response(start_response, "404 Not Found", "<!doctype html><title>Not found</title><p>Not found.</p>")
    method = environ.get("REQUEST_METHOD")
    if method == "GET":
        raw = environ.get("QUERY_STRING", "")
        params = parse_qs(raw) if len(raw) <= 1024 else {}
        example = params.get("example", [""])[0]
        if example in EXAMPLES:
            return page(example=example, result=recommendation(EXAMPLES[example][1], 0.94))
        return page()
    if method != "POST":
        return page("405 Method Not Allowed", error="Unsupported request method.")
    if not live_ready:
        return page("503 Service Unavailable", error="Live Gemini calls are not configured.")
    if environ.get("HTTP_ORIGIN") != origin:
        return page("403 Forbidden", error="Please use the live form at the configured HTTPS address.")
    if environ.get("CONTENT_TYPE", "").split(";", 1)[0] != "application/x-www-form-urlencoded":
        return page("415 Unsupported Media Type", error="Use the live form to submit an example.")
    try:
        length = int(environ.get("CONTENT_LENGTH") or 0)
        if not 0 < length <= 2048:
            raise ValueError("Invalid body size")
        form = parse_qs(environ["wsgi.input"].read(length).decode("utf-8"), max_num_fields=2)
    except (ValueError, UnicodeError):
        return page("400 Bad Request", error="Invalid form submission.")
    supplied = form.get("access", [""])[0]
    if len(supplied) > 128 or not hmac.compare_digest(supplied.encode(), password.encode()):
        return page("403 Forbidden", error="The live demo password is incorrect.")
    example = form.get("example", [""])[0]
    if example not in EXAMPLES:
        return page("400 Bad Request", error="Choose one of the fictional examples.")
    try:
        from google import genai
        with genai.Client(api_key=key, http_options={"api_version": "v1beta", "timeout": 15000}) as client:
            result = suggest(client, EXAMPLES[example][0])
    except Exception:
        return page("502 Bad Gateway", example=example, error="The live request did not complete. No sample result was substituted.")
    return page(example=example, result=result, live=True)
