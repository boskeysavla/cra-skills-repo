#!/usr/bin/env python3
import importlib.util
import pathlib
import unittest


SCRIPT_PATH = pathlib.Path(__file__).with_name("cra_docs.py")


def load_module():
    spec = importlib.util.spec_from_file_location("cra_docs", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class CraDocsTests(unittest.TestCase):
    def test_extract_html_normalizes_links_and_text(self):
        cra_docs = load_module()
        html = b"""
        <html><head><title>NVIDIA Test</title><script>ignored()</script></head>
        <body>
          <h1>Architecture Guide</h1>
          <p>Benchmarking and sizing guidance for Enterprise RA.</p>
          <a href="latest/components.html">Components</a>
          <a href="/enterprise-reference-architectures/test.pdf">PDF</a>
          <a href="https://example.com/nope">External</a>
        </body></html>
        """

        page = cra_docs.extract_html(
            "https://docs.nvidia.com/enterprise-reference-architectures/book/index.html",
            html,
        )

        self.assertEqual(page.title, "NVIDIA Test")
        self.assertIn("Benchmarking and sizing guidance", page.text)
        self.assertIn(
            "https://docs.nvidia.com/enterprise-reference-architectures/book/latest/components.html",
            page.links,
        )
        self.assertIn(
            "https://docs.nvidia.com/enterprise-reference-architectures/test.pdf",
            page.links,
        )
        self.assertNotIn("https://example.com/nope", page.links)

    def test_search_ranks_benchmark_sizing_pages(self):
        cra_docs = load_module()
        pages = [
            cra_docs.Page(
                url="https://docs.nvidia.com/a",
                title="Overview",
                text="general architecture overview",
                links=[],
                content_type="text/html",
            ),
            cra_docs.Page(
                url="https://docs.nvidia.com/b",
                title="Benchmarking NIM LLM",
                text="inference performance scale sizing throughput latency GPU results",
                links=[],
                content_type="application/pdf",
            ),
        ]

        results = cra_docs.search_pages(pages, "benchmarking sizing throughput", limit=1)

        self.assertEqual(results[0].page.url, "https://docs.nvidia.com/b")
        self.assertGreater(results[0].score, 0)
        self.assertIn("throughput", results[0].snippet.lower())

    def test_source_seeds_include_required_nvidia_pages(self):
        cra_docs = load_module()

        self.assertIn(
            "https://docs.nvidia.com/enterprise-reference-architectures/",
            cra_docs.SEED_URLS,
        )
        self.assertTrue(
            any(
                url.startswith("https://docs.nvidia.com/ai-enterprise/reference-architecture/")
                for url in cra_docs.SEED_URLS
            )
        )

    def test_refresh_options_may_follow_subcommand(self):
        cra_docs = load_module()

        args = cra_docs.build_parser().parse_args(
            ["refresh", "--max-pages", "3", "--timeout", "7", "--cache", "/tmp/cra.json"]
        )

        self.assertEqual(args.command, "refresh")
        self.assertEqual(args.max_pages, 3)
        self.assertEqual(args.timeout, 7)
        self.assertEqual(args.cache, "/tmp/cra.json")


if __name__ == "__main__":
    unittest.main()
