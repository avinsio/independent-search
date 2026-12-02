# Architecture and tradeoffs

Pipeline: Scrapy seed URLs → SQLite persistent frontier → BeautifulSoup HTML extraction → SHA256 duplicate detection → documents table → FTS5 external-content index → FastAPI → Next.js.

FTS5 maintains an inverted index and computes BM25. Weights are title=5, headings=3, description=2, body=1. Candidate retrieval uses OR tokens; exact title phrase and field-presence boosts are applied to the returned page. **Limitation:** boosting after SQL LIMIT can cause globally suboptimal ordering, and counts are keyword-match counts. Production ranking should compute all boosts before LIMIT or rerank a sufficiently large candidate pool. Scores are relative, not probabilities. No TF-IDF, PageRank, semantic search, or spelling correction implemented in MVP.

Safety: DNS addresses are screened for public routability before requesting; redirects are manually handled. This is a defense-in-depth baseline, **not a complete DNS-rebinding mitigation**, because Scrapy may re-resolve DNS after validation. For untrusted seeds, enforce outbound network egress restrictions / a validating downloader middleware with DNS pinning. Never expose crawler execution as a public API.

Crawler is intentionally conservative: same-host allowlist, 1.5-second delay, robots.txt, single concurrent request per domain, no cookies, explicit redirects, bounded per-run scheduling. Persisted frontier is processed on subsequent runs. Scrapy retry middleware provides backoff behavior via throttling, but not strict exponential per-request retry timing; add custom middleware for that in production.

Free hosting: Vercel for frontend; a warm FastAPI host with persistent read-only SQLite artifact delivered at build/deploy time. GitHub Actions can crawl, build a fresh versioned index and publish it as a release artifact, then trigger backend redeploy. **No automatic publishing or redeployment is configured**, because storage and provider credentials vary. Avoid ephemeral runtime SQLite writes. For fully free hosting with no reliable Python service, run API on your own machine or a free VM where allowed. Keep crawls and API deployment separate.
