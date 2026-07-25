import json
from pathlib import Path

TECH_DIR = Path("technologies")
OUTPUT_FILE = Path("compiled_patterns.py")


def clean_pattern(p):
    if not isinstance(p, str):
        return None
    return p.split("\\;")[0].lower()


def build_entry(name, fp):
    entry = {"name": name}

    for field in ("html", "text", "scriptSrc"):
        raw = fp.get(field)
        if raw:
            if isinstance(raw, str):
                raw = [raw]
            patterns = [clean_pattern(p) for p in raw]
            patterns = [p for p in patterns if p]
            if patterns:
                entry[field] = patterns

    for field in ("headers", "cookies", "meta"):
        raw = fp.get(field)
        if raw and isinstance(raw, dict):
            cleaned: dict[str, list] = {}
            for k, v in raw.items():
                if v is None:
                    cleaned[k] = [None]
                elif isinstance(v, str):
                    p = clean_pattern(v)
                    if p is not None:
                        cleaned[k] = [p]
                elif isinstance(v, list):
                    ps = [clean_pattern(i) for i in v]
                    ps = [p for p in ps if p is not None]
                    if ps:
                        cleaned[k] = ps
            if cleaned:
                entry[field] = cleaned

    raw_js = fp.get("js")
    if raw_js:
        entry["js"] = [raw_js] if isinstance(raw_js, str) else list(raw_js)

    has_rules = any(k in entry for k in ("html", "text", "scriptSrc", "headers", "cookies", "meta", "js"))
    return entry if has_rules else None


def main():
    techs_raw = {}
    for f in sorted(TECH_DIR.glob("*.json")):
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            techs_raw.update(data)
        except Exception:
            pass

    entries = []
    for name, fp in techs_raw.items():
        entry = build_entry(name, fp)
        if entry:
            entries.append(entry)

    lines = ["TECHS: list[tuple] = ["]

    for entry in entries:
        name        = entry["name"]
        html_pats   = [p for f in ("html", "text", "scriptSrc") for p in entry.get(f, []) if p]
        header_pats = {k: [p for p in ps if p] for k, ps in entry.get("headers", {}).items()}
        cookie_pats = {k: [p for p in ps if p] for k, ps in entry.get("cookies", {}).items()}
        meta_pats   = {k: [p for p in ps if p] for k, ps in entry.get("meta",    {}).items()}
        js_vars     = entry.get("js", [])
        lines.append(f"    {repr((name, html_pats, header_pats, cookie_pats, meta_pats, js_vars))},")

    lines += ["]"]

    OUTPUT_FILE.write_text("\n".join(lines), encoding="utf-8")
    print("generated patterns, saved to compiled_patterns.py")


if __name__ == "__main__":
    main()