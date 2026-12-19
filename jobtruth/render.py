"""Render the market view to one static page."""

import json
import os

TEMPLATE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "template.html")


def render(data, template_path=None):
    with open(template_path or TEMPLATE, encoding="utf-8") as f:
        html = f.read()
    payload = json.dumps(data, ensure_ascii=False).replace("</", "<\\/")
    return html.replace("__DATA_JSON__", payload)


def render_to_file(data, out_path, template_path=None):
    html = render(data, template_path)
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write(html)
    return out_path
