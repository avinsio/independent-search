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
