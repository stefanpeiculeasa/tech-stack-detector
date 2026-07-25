import re
import json
import threading
import urllib3
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
import pandas as pd
import requests
from requests.exceptions import RequestException

DOMAINS_FILE  = Path("domains.parquet")
SNAPSHOT_FILE = Path("snapshot.json")

TIMEOUT      = (3, 5)
MAX_WORKERS  = 15
DOMAIN_LIMIT = 15

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning) #????
session = requests.Session()

def parse_meta(html):
    meta = {}
    for m in re.finditer(r'<meta[^>]+>', html, re.IGNORECASE):
        tag = m.group(0)
        nm  = re.search(r'name=["\']([^"\']+)["\']',    tag, re.IGNORECASE)
        ct  = re.search(r'content=["\']([^"\']*)["\']', tag, re.IGNORECASE)
        if nm and ct:
            meta[nm.group(1).lower()] = ct.group(1)
    return meta


def fetch(domain, out):
    url = domain if domain.startswith("http") else f"https://{domain}"
    out["url"] = url
    try:
        with session.get(
            url,
            timeout=TIMEOUT,
            allow_redirects=True,
            verify=False,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
            stream=True,
        ) as resp:
            out["status"] = resp.status_code

            chunks = []
            for chunk in resp.iter_content(chunk_size=8192, decode_unicode=True):
                if chunk:
                    chunks.append(chunk)
            html = "".join(chunks)

            out["html"] = html
            out["headers"] = {k.lower(): v for k, v in resp.headers.items()}
            out["cookies"] = dict(resp.cookies)
            out["meta"] = parse_meta(html)

    except requests.exceptions.Timeout:
        out["error"] = "Timeout"
    except RequestException:
        out["error"] = "Connection Failed"
    except Exception as e:
        out["error"] = f"Unexpected Error: {str(e)[:60]}"


def fetch_domain(domain):
    out = {
        "domain":domain,
        "url":"",
        "status":0,
        "html":"",
        "headers":{},
        "cookies":{},
        "meta":{},
        "error":"",
    }
    t = threading.Thread(target=fetch, args=(domain, out), daemon=True)
    t.start()
    t.join(timeout=DOMAIN_LIMIT)
    if t.is_alive():
        out["error"] = f"Killed (>{DOMAIN_LIMIT}s)"
    return out

def main():
    
    df = pd.read_parquet(DOMAINS_FILE)
  
    domains = df["root_domain"].dropna().astype(str).tolist()

    snapshot = {}

    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {executor.submit(fetch_domain, d): d for d in domains}
        for i, future in enumerate(as_completed(futures), 1):
            res = future.result()
            snapshot[res["domain"]] = res
            status = res["status"] or res["error"] or "?"
            print(f"  [{i}/{len(domains)}] {res['domain']} -> {status}")

    SNAPSHOT_FILE.write_text(
        json.dumps(snapshot, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    print(f"\ndone, saved to snapshot.json")


if __name__ == "__main__":
    main()