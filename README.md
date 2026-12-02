# Index — Independent Web Search

A small independent search engine: Scrapy crawler, BeautifulSoup extraction, SQLite FTS5 inverted index, BM25 ranking, FastAPI, and Next.js. No commercial search API.

## Quick start (Python 3.11+ / Node 20+)

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m scripts.import_fixture
python -m uvicorn backend.main:app --reload
```

In another terminal:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:3000. API docs: http://localhost:8000/docs. Example: `curl 'http://localhost:8000/search?q=machine%20learning'`.

The bundled HTML snapshots are **synthetic offline fixtures**, not claims of successful live web crawling. To crawl actual public websites you are authorized to index:

```bash
python -m crawler.spider --seeds https://example.org --limit 20 --depth 2
```

The spider respects robots.txt and conservative same-host restrictions. Check site terms and policies first. Each crawl run consumes at most the pending frontier batch selected at startup; rerun to process discovered links. Choose real sites that explicitly permit indexing; `example.org` is illustrative, not a blanket permission.

## Testing and benchmark

```bash
python -m pytest -q
python -m scripts.benchmark
```

## Production deployment

Frontend: Vercel, root directory `frontend`, set `NEXT_PUBLIC_API_URL` to your API HTTPS URL at build time. API: install Python dependencies and run `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`, set `SEARCH_DB` to a **persistently delivered read-only index path**, and set `CORS_ORIGINS` to your Vercel URL. Run crawler in a separate scheduled job and deliver the updated database to API host via a versioned artifact + redeployment. Free-tier host availability and persistent disk support change: verify current terms. Do not put an actively written SQLite DB on an ephemeral backend filesystem.

## Limitations

MVP has working search, indexing, deduplication, safe snippets, pagination, simple vocabulary suggestions, crawl history and persistent frontier. It does **not** yet implement spelling correction, TF-IDF experiments, strict exponential retry timing, global boost-aware ranking, full SSRF-resistant DNS pinning, production index delivery, or a fully automated deployment workflow. See `docs/architecture.md` for details. Crawl throughput, large-index latency, and quality targets need real-world benchmarks.
