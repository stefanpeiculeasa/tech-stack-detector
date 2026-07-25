# tech-stack-detector

A small pipeline that scans a list of domains and reports which web
technologies each one runs, using the same kind of fingerprint matching as
[Wappalyzer](https://www.wappalyzer.com/).

Input is a list of domains (a `.parquet` file with a `root_domain` column).
Output is a CSV with one row per domain and the technologies detected in its
HTML, HTTP headers, cookies, and meta tags.

## How it works

The pipeline is split into four stages, run in order by `exec.py`:

1. **`generate_patterns.py`** - reads the raw Wappalyzer technology
   fingerprints from `technologies/*.json` and compiles them into a single
   flat Python file, `compiled_patterns.py`, so the matching stage can just
   `import` them instead of re-parsing JSON on every run.
2. **`downloader.py`** - fetches the HTML, response headers, cookies, and
   parsed meta tags for every domain in `domains.parquet` and caches the
   result in `snapshot.json`.
3. **`main.py`** - loads the compiled patterns and the cached snapshot, and
   matches each domain against every technology's fingerprint rules using
   `ProcessPoolExecutor`. Writes `results.csv`.
4. **`counter.py`** - reads `results.csv` and reports how many domains use
   each detected technology.

### Why it is split this way

The first version was a single script: parse the Wappalyzer JSON, download
every site, and run regex matching, all in one pass with a thread pool. It
worked but took over an hour on a domain list this size, because pattern
parsing was repeated on every run and CPU-bound regex matching does not
benefit from threads in CPython (the GIL serializes it).

Splitting the pipeline fixed both problems: patterns are compiled once
instead of on every run, and the matching stage uses process-based
parallelism so it actually runs across multiple CPU cores. That took the
same workload from over an hour to under 6 seconds.

## Requirements

```bash
pip install -r requirements.txt
```

Needs Python 3.9+ (uses `pathlib`, `concurrent.futures`, and `ProcessPoolExecutor`).

## Usage

1. Provide a `domains.parquet` file in the project root with a
   `root_domain` column (or point `downloader.py` at a different path).
2. Run the full pipeline:

```bash
python exec.py
```

This runs `generate_patterns.py`, `downloader.py`, `main.py`, and
`counter.py` in sequence. Each stage can also be run independently once its
input file exists.

### Tuning

- `main.py` uses `MAX_WORKERS = os.cpu_count()` by default. Lower it if you
  don't want the matching stage to saturate every core on your machine.
- `downloader.py` uses a thread pool (`MAX_WORKERS = 15`) with a per-domain
  timeout (`DOMAIN_LIMIT = 15` seconds) so one slow or unresponsive site
  cannot stall the whole batch.

## Notes and limitations

- The technology fingerprints in `technologies/` are a point-in-time copy
  and will drift out of date as sites change and Wappalyzer's own
  signatures are updated.
- `downloader.py` disables TLS certificate verification when fetching sites
  so that self-signed or misconfigured certificates do not stop a domain
  from being scanned. This is a deliberate trade-off for a bulk scanner over
  arbitrary domains, not something to carry into code that talks to a single
  trusted host.

## Third-party data

`technologies/*.json` contains technology fingerprint definitions from the
[Wappalyzer](https://github.com/enthec/webappanalyzer) project. That data is
not authored by this project and is not covered by the MIT license below;
it remains subject to Wappalyzer's own license terms. See
[`technologies/NOTICE.md`](technologies/NOTICE.md).

## License

The code in this repository (everything outside `technologies/`) is
licensed under the MIT License - see [LICENSE](LICENSE).
