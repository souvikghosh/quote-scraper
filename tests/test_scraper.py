"""Tests for quote-scraper."""

import csv
from pathlib import Path

import pytest
import responses
from bs4 import BeautifulSoup

from src.scraper import Quote, fetch_page, get_next_page, parse_quotes, save_to_csv

SAMPLE_HTML = """
<html>
<body>
<div class="quote">
    <span class="text">\u201cTest quote one.\u201d</span>
    <small class="author">Author One</small>
    <div class="tags">
        <a class="tag" href="/tag/tag1/">tag1</a>
        <a class="tag" href="/tag/tag2/">tag2</a>
    </div>
</div>
<div class="quote">
    <span class="text">\u201cTest quote two.\u201d</span>
    <small class="author">Author Two</small>
    <div class="tags">
        <a class="tag" href="/tag/tag3/">tag3</a>
    </div>
</div>
<nav>
    <ul class="pager">
        <li class="next"><a href="/page/2/">Next</a></li>
    </ul>
</nav>
</body>
</html>
"""

SAMPLE_HTML_NO_NEXT = """
<html>
<body>
<div class="quote">
    <span class="text">\u201cLast quote.\u201d</span>
    <small class="author">Last Author</small>
    <div class="tags"></div>
</div>
</body>
</html>
"""


class TestParseQuotes:
    def test_parse_quotes_extracts_data(self):
        soup = BeautifulSoup(SAMPLE_HTML, "html.parser")
        quotes = parse_quotes(soup)

        assert len(quotes) == 2
        assert quotes[0].text == "Test quote one."
        assert quotes[0].author == "Author One"
        assert quotes[0].tags == ["tag1", "tag2"]
        assert quotes[1].text == "Test quote two."
        assert quotes[1].author == "Author Two"
        assert quotes[1].tags == ["tag3"]

    def test_parse_quotes_handles_no_tags(self):
        soup = BeautifulSoup(SAMPLE_HTML_NO_NEXT, "html.parser")
        quotes = parse_quotes(soup)

        assert len(quotes) == 1
        assert quotes[0].tags == []


class TestGetNextPage:
    def test_get_next_page_returns_url(self):
        soup = BeautifulSoup(SAMPLE_HTML, "html.parser")
        next_url = get_next_page(soup)
        assert next_url == "https://quotes.toscrape.com/page/2/"

    def test_get_next_page_returns_none_when_no_next(self):
        soup = BeautifulSoup(SAMPLE_HTML_NO_NEXT, "html.parser")
        next_url = get_next_page(soup)
        assert next_url is None


class TestFetchPage:
    @responses.activate
    def test_fetch_page_success(self):
        responses.add(
            responses.GET,
            "https://example.com/test",
            body="<html><body>Test</body></html>",
            status=200,
        )
        soup = fetch_page("https://example.com/test")
        assert soup is not None
        assert "Test" in soup.get_text()

    @responses.activate
    def test_fetch_page_error(self):
        responses.add(
            responses.GET,
            "https://example.com/error",
            body="Not Found",
            status=404,
        )
        soup = fetch_page("https://example.com/error")
        assert soup is None


class TestSaveToCSV:
    def test_save_to_csv(self, tmp_path):
        quotes = [
            Quote(text="Quote 1", author="Author 1", tags=["a", "b"]),
            Quote(text="Quote 2", author="Author 2", tags=["c"]),
        ]
        output_file = tmp_path / "test_quotes.csv"
        save_to_csv(quotes, str(output_file))

        with open(output_file, newline="", encoding="utf-8") as f:
            reader = csv.reader(f)
            rows = list(reader)

        assert rows[0] == ["text", "author", "tags"]
        assert rows[1] == ["Quote 1", "Author 1", "a|b"]
        assert rows[2] == ["Quote 2", "Author 2", "c"]
