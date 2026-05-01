#!/usr/bin/env python3
"""Fetch and search NVIDIA Enterprise Reference Architecture documentation."""

from __future__ import annotations

import argparse
import contextlib
import html
from html.parser import HTMLParser
import io
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import time
from typing import Iterable
from urllib.parse import urldefrag, urljoin, urlparse
from urllib.request import Request, urlopen


SEED_URLS = [
    "https://docs.nvidia.com/enterprise-reference-architectures/",
    "https://docs.nvidia.com/enterprise-reference-architectures/white-paper/latest/index.html",
    "https://docs.nvidia.com/enterprise-reference-architectures/rtx-pro-ai-factory/latest/index.html",
    "https://docs.nvidia.com/enterprise-reference-architectures/hgx-ai-factory/latest/index.html",
    "https://docs.nvidia.com/enterprise-reference-architectures/nvl72-ai-factory-with-gb300-nvl72-dual-plane-networking-architecture.pdf",
    "https://docs.nvidia.com/ai-enterprise/reference-architecture/latest/introduction.html",
    "https://docs.nvidia.com/ai-enterprise/planning-resource/ai-factory-white-paper/latest/index.html",
    "https://docs.nvidia.com/enterprise-reference-architectures/nim-llm-with-run-ai-and-vanilla-kubernetes.pdf",
    "https://docs.nvidia.com/enterprise-reference-architectures/ai-q-research-agent-blueprint.pdf",
    "https://docs.nvidia.com/enterprise-reference-architectures/observability-guide.pdf",
    "https://docs.nvidia.com/enterprise-reference-architectures/base-command-manager-deployment-guide.pdf",
    "https://docs.nvidia.com/enterprise-reference-architectures/upstream-kubernetes-deployment-guide.pdf",
]

ALLOWED_PREFIXES = (
    "https://docs.nvidia.com/enterprise-reference-architectures/",
    "https://docs.nvidia.com/ai-enterprise/reference-architecture/",
    "https://docs.nvidia.com/ai-enterprise/planning-resource/ai-factory-white-paper/",
)

DEFAULT_CACHE = pathlib.Path.home() / ".cache" / "cra" / "nvidia-era-docs.json"
USER_AGENT = "cra-skill-doc-search/1.0"
WORD_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9+._:-]*")


class Page:
    def __init__(
        self,
        url: str,
        title: str,
        text: str,
        links: list[str],
        content_type: str,
        fetched_at: float | None = None,
        warnings: list[str] | None = None,
    ):
        self.url = url
        self.title = title
        self.text = text
        self.links = links
        self.content_type = content_type
        self.fetched_at = fetched_at or time.time()
        self.warnings = warnings or []

    def to_dict(self) -> dict:
        return {
            "url": self.url,
            "title": self.title,
            "text": self.text,
            "links": self.links,
            "content_type": self.content_type,
            "fetched_at": self.fetched_at,
            "warnings": self.warnings,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Page":
        return cls(
            url=data["url"],
            title=data.get("title", ""),
            text=data.get("text", ""),
            links=list(data.get("links", [])),
            content_type=data.get("content_type", ""),
            fetched_at=data.get("fetched_at"),
            warnings=list(data.get("warnings", [])),
        )


class SearchResult:
    def __init__(self, page: Page, score: float, snippet: str):
        self.page = page
        self.score = score
        self.snippet = snippet


class NvidiaHTMLParser(HTMLParser):
    def __init__(self, base_url: str):
        super().__init__(convert_charrefs=True)
        self.base_url = base_url
        self.title_parts: list[str] = []
        self.text_parts: list[str] = []
        self.links: list[str] = []
        self._tag_stack: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]):
        self._tag_stack.append(tag)
        if tag != "a":
            return
        attrs_dict = dict(attrs)
        href = attrs_dict.get("href")
        if not href:
            return
        normalized = normalize_link(self.base_url, href)
        if normalized and is_allowed_url(normalized):
            self.links.append(normalized)

    def handle_endtag(self, tag: str):
        for index in range(len(self._tag_stack) - 1, -1, -1):
            if self._tag_stack[index] == tag:
                del self._tag_stack[index:]
                break

    def handle_data(self, data: str):
        if not data or self._tag_stack[-1:] in (["script"], ["style"], ["noscript"]):
            return
        cleaned = " ".join(html.unescape(data).split())
        if not cleaned:
            return
        if "title" in self._tag_stack:
            self.title_parts.append(cleaned)
        else:
            self.text_parts.append(cleaned)


def normalize_link(base_url: str, href: str) -> str | None:
    if href.startswith(("mailto:", "tel:", "javascript:")):
        return None
    absolute = urljoin(base_url, href)
    absolute, _fragment = urldefrag(absolute)
    parsed = urlparse(absolute)
    if parsed.scheme not in ("http", "https"):
        return None
    return absolute


def is_allowed_url(url: str) -> bool:
    return any(url.startswith(prefix) for prefix in ALLOWED_PREFIXES)


def extract_html(url: str, body: bytes, content_type: str = "text/html") -> Page:
    parser = NvidiaHTMLParser(url)
    parser.feed(body.decode("utf-8", errors="replace"))
    title = " ".join(parser.title_parts).strip()
    text = clean_text(" ".join(parser.text_parts))
    return Page(
        url=url,
        title=title or infer_title(url),
        text=text,
        links=sorted(set(parser.links)),
        content_type=content_type,
    )


def extract_pdf(url: str, body: bytes, content_type: str = "application/pdf") -> Page:
    title = infer_title(url)
    warnings: list[str] = []
    text = ""

    pypdf_text = extract_pdf_with_pypdf(body)
    if pypdf_text:
        text = pypdf_text
    else:
        pdftotext_text = extract_pdf_with_pdftotext(body)
        if pdftotext_text:
            text = pdftotext_text
        else:
            warnings.append("PDF text extraction unavailable; install pypdf or pdftotext.")
            text = title

    return Page(
        url=url,
        title=title,
        text=clean_text(text),
        links=[],
        content_type=content_type,
        warnings=warnings,
    )


def extract_pdf_with_pypdf(body: bytes) -> str:
    try:
        from pypdf import PdfReader  # type: ignore
    except Exception:
        return ""
    try:
        with tempfile.NamedTemporaryFile(suffix=".pdf") as tmp:
            tmp.write(body)
            tmp.flush()
            with contextlib.redirect_stderr(io.StringIO()):
                reader = PdfReader(tmp.name)
                return "\n".join(page.extract_text() or "" for page in reader.pages)
    except Exception:
        return ""


def extract_pdf_with_pdftotext(body: bytes) -> str:
    binary = shutil.which("pdftotext")
    if not binary:
        return ""
    try:
        with tempfile.NamedTemporaryFile(suffix=".pdf") as src:
            src.write(body)
            src.flush()
            completed = subprocess.run(
                [binary, "-layout", src.name, "-"],
                check=False,
                stdout=subprocess.PIPE,
                stderr=subprocess.DEVNULL,
                text=True,
            )
        return completed.stdout if completed.returncode == 0 else ""
    except Exception:
        return ""


def infer_title(url: str) -> str:
    path = urlparse(url).path.rstrip("/").split("/")[-1] or "NVIDIA Enterprise RA"
    path = re.sub(r"\.(html|pdf)$", "", path)
    return path.replace("-", " ").replace("_", " ").title()


def clean_text(text: str) -> str:
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def fetch_url(url: str, timeout: int) -> tuple[str, bytes]:
    request = Request(url, headers={"User-Agent": USER_AGENT})
    with urlopen(request, timeout=timeout) as response:
        content_type = response.headers.get("content-type", "")
        return content_type, response.read()


def crawl(
    seeds: Iterable[str] = SEED_URLS,
    max_pages: int = 80,
    timeout: int = 30,
) -> list[Page]:
    queue = list(dict.fromkeys(seeds))
    seen: set[str] = set()
    pages: list[Page] = []

    while queue and len(pages) < max_pages:
        url = queue.pop(0)
        if url in seen or not is_allowed_url(url):
            continue
        seen.add(url)
        try:
            content_type, body = fetch_url(url, timeout)
            if "pdf" in content_type.lower() or url.lower().endswith(".pdf"):
                page = extract_pdf(url, body, content_type)
            else:
                page = extract_html(url, body, content_type)
            pages.append(page)
            for link in page.links:
                if link not in seen and link not in queue:
                    queue.append(link)
        except Exception as exc:
            pages.append(
                Page(
                    url=url,
                    title=infer_title(url),
                    text="",
                    links=[],
                    content_type="error",
                    warnings=[str(exc)],
                )
            )

    return pages


def save_cache(pages: list[Page], cache_path: pathlib.Path = DEFAULT_CACHE):
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "generated_at": time.time(),
        "seed_urls": SEED_URLS,
        "pages": [page.to_dict() for page in pages],
    }
    cache_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def load_cache(cache_path: pathlib.Path = DEFAULT_CACHE) -> list[Page]:
    data = json.loads(cache_path.read_text(encoding="utf-8"))
    return [Page.from_dict(item) for item in data.get("pages", [])]


def tokenize(text: str) -> list[str]:
    return [match.group(0).lower() for match in WORD_RE.finditer(text)]


def search_pages(pages: list[Page], query: str, limit: int = 8) -> list[SearchResult]:
    terms = tokenize(query)
    if not terms:
        return []
    unique_terms = sorted(set(terms))
    results: list[SearchResult] = []

    for page in pages:
        haystack = f"{page.title}\n{page.text}".lower()
        if not haystack.strip():
            continue
        score = 0.0
        title_tokens = tokenize(page.title)
        text_tokens = tokenize(page.text)
        for term in unique_terms:
            score += 5.0 * title_tokens.count(term)
            score += min(text_tokens.count(term), 20)
            if term in haystack:
                score += 0.5
        if score > 0:
            results.append(SearchResult(page, score, make_snippet(page.text, unique_terms)))

    results.sort(key=lambda item: item.score, reverse=True)
    return results[:limit]


def make_snippet(text: str, terms: list[str], width: int = 260) -> str:
    lowered = text.lower()
    match_index = min(
        (lowered.find(term) for term in terms if lowered.find(term) >= 0),
        default=0,
    )
    start = max(match_index - width // 3, 0)
    end = min(start + width, len(text))
    snippet = text[start:end].strip()
    if start > 0:
        snippet = "..." + snippet
    if end < len(text):
        snippet += "..."
    return snippet


def print_results(results: list[SearchResult]):
    if not results:
        print("No matches.")
        return
    for index, result in enumerate(results, start=1):
        page = result.page
        print(f"{index}. {page.title} (score {result.score:.1f})")
        print(f"   {page.url}")
        print(f"   {result.snippet}")
        if page.warnings:
            print(f"   warnings: {'; '.join(page.warnings)}")


def read_or_refresh(args) -> list[Page]:
    cache_path = pathlib.Path(args.cache).expanduser()
    if args.refresh or not cache_path.exists():
        pages = crawl(max_pages=args.max_pages, timeout=args.timeout)
        save_cache(pages, cache_path)
        return pages
    return load_cache(cache_path)


def add_common_args(parser: argparse.ArgumentParser, suppress_defaults: bool = False):
    default = argparse.SUPPRESS if suppress_defaults else None
    parser.add_argument(
        "--cache",
        default=argparse.SUPPRESS if suppress_defaults else os.fspath(DEFAULT_CACHE),
        help="cache JSON path",
    )
    parser.add_argument(
        "--max-pages",
        type=int,
        default=default if suppress_defaults else 80,
        help="maximum pages to crawl",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=default if suppress_defaults else 30,
        help="HTTP timeout in seconds",
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    add_common_args(parser)
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("sources", help="print built-in NVIDIA source URLs")
    refresh_parser = subparsers.add_parser("refresh", help="refresh the local search cache")
    add_common_args(refresh_parser, suppress_defaults=True)

    search_parser = subparsers.add_parser("search", help="search cached NVIDIA docs")
    add_common_args(search_parser, suppress_defaults=True)
    search_parser.add_argument("query", nargs="+")
    search_parser.add_argument("--limit", type=int, default=8)
    search_parser.add_argument("--refresh", action="store_true")

    benchmark_parser = subparsers.add_parser("benchmark", help="search benchmark/sizing material")
    add_common_args(benchmark_parser, suppress_defaults=True)
    benchmark_parser.add_argument("query", nargs="*")
    benchmark_parser.add_argument("--limit", type=int, default=10)
    benchmark_parser.add_argument("--refresh", action="store_true")
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "sources":
        for url in SEED_URLS:
            print(url)
        return 0

    if args.command == "refresh":
        cache_path = pathlib.Path(args.cache).expanduser()
        pages = crawl(max_pages=args.max_pages, timeout=args.timeout)
        save_cache(pages, cache_path)
        warning_count = sum(1 for page in pages if page.warnings)
        print(f"Cached {len(pages)} pages at {cache_path}")
        if warning_count:
            print(f"{warning_count} pages had warnings; search results may be incomplete.")
        return 0

    if args.command == "search":
        pages = read_or_refresh(args)
        print_results(search_pages(pages, " ".join(args.query), args.limit))
        return 0

    if args.command == "benchmark":
        pages = read_or_refresh(args)
        query = " ".join(args.query)
        benchmark_terms = "benchmark benchmarking performance scale sizing throughput latency GPU results"
        print_results(search_pages(pages, f"{query} {benchmark_terms}", args.limit))
        return 0

    parser.error("unknown command")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
