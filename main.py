import json
import os
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor, as_completed
import pandas as pd
from compiled_patterns import TECHS

SNAPSHOT_FILE = Path("snapshot.json")
OUTPUT_FILE   = Path("results.csv")
MAX_WORKERS   = os.cpu_count()


def match_dict(pats_dict, data_dict):
    for k, patterns in pats_dict.items():
        val = data_dict.get(k.lower(), "").lower()
        if val:
            for p in patterns:
                if p is None or p in val:
                    return True
    return False


def detect(args):
    domain, data = args
    html = data.get("html","").lower()
    headers = data.get("headers",{})
    cookies = data.get("cookies",{})
    meta = data.get("meta", {})
    found = []

    for name, html_pats, header_pats, cookie_pats, meta_pats, js_vars in TECHS:
        matched = False

        if not matched and html_pats:
            for p in html_pats:
                if p in html:
                    matched = True
                    break

        if not matched and header_pats:
            matched = match_dict(header_pats, headers)

        if not matched and cookie_pats:
            matched = match_dict(cookie_pats, cookies)

        if not matched and meta_pats:
            matched = match_dict(meta_pats, meta)

        if not matched and js_vars:
            for var in js_vars:
                token = var.split(".")[0].lower()
                if token in html:
                    matched = True
                    break

        if matched:
            found.append(name)

    return {
        "domain":domain,
        "url": data.get("url",    ""),
        "status": data.get("status", 0),
        "error": data.get("error",  ""),
        "technologies": ", ".join(sorted(found)),
        "tech_count":   len(found),
    }


def main():
    
    snapshot = json.loads(SNAPSHOT_FILE.read_text(encoding="utf-8"))

    args    = [(domain, data) for domain, data in snapshot.items()]
    results = []

    with ProcessPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {executor.submit(detect, arg): arg[0] for arg in args}

        for i, future in enumerate(as_completed(futures), 1):
            res = future.result()
            results.append(res)
            error_label = f"({res['error']})" if res["error"] else ""
            print(f"[{i}/{len(snapshot)}] {res['domain']} -> {res['tech_count']} techs {error_label}")

    df_out = pd.DataFrame(results)
    df_out.to_csv(OUTPUT_FILE, index=False)

    print("done, results saved to results.csv")


if __name__ == "__main__":
    main()