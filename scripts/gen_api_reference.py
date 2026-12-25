"""uv run python scripts/gen_api_reference.py  — regenerate docs/API_REFERENCE.md from the app's OpenAPI schema."""
import sys
from pathlib import Path

for p in ("packages", "apps/api", "apps/worker"):
    sys.path.insert(0, p)
from ngj_api.main import app

spec, groups = app.openapi(), {}
for path, ops in spec["paths"].items():
    for method, op in ops.items():
        tag = (op.get("tags") or ["service"])[0]
        text = " ".join((op.get("description") or op.get("summary") or "").split())
        groups.setdefault(tag, []).append(f"| `{method.upper()} {path}` | {text} |")
out = ["# API reference", "", ("Generated from the running application's OpenAPI schema by `scripts/gen_api_reference.py`. "
       "Interactive version: `/docs` on the API server."), "",
       ("All routes except `/health`, `/ready`, `/auth/register`, `/auth/login` and the public legal library (`/legal/*`) "
       "need `Authorization: Bearer <token>`. A case or proceeding you are not a member of returns 404."), ""]
for tag, rows in groups.items():
    out += [f"## {tag.capitalize()}", "", "| Route | What it does |", "|---|---|", *rows, ""]
Path("docs/API_REFERENCE.md").write_text("\n".join(out))
print(sum(len(r) for r in groups.values()), "routes")
