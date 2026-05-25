"""
Download public domain test documents for RAG-404 integration testing.

Downloads real US court opinions (public domain) and government medical
documents (US government works, public domain) to data/test_documents/.

Idempotent -- skips files that already exist.
Run with: python scripts/download_test_docs.py
"""

import hashlib
import json
import sys
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

DOWNLOAD_DIR = Path("data/test_documents")


class _HTMLTextExtractor(HTMLParser):
    """
    Minimal HTML-to-text converter using only stdlib.

    Strips all tags and collapses whitespace for clean text output.
    """

    def __init__(self) -> None:
        super().__init__()
        self._pieces: list[str] = []

    def handle_data(self, data: str) -> None:
        self._pieces.append(data)

    def get_text(self) -> str:
        """
        Return extracted text with collapsed whitespace.

        Returns:
            Cleaned text content from the parsed HTML.
        """
        text = " ".join(self._pieces)
        return _collapse_whitespace(text)


def _collapse_whitespace(text: str) -> str:
    """
    Collapse multiple whitespace characters into single spaces.

    Args:
        text: Raw text with potentially irregular whitespace.

    Returns:
        Text with normalized whitespace.
    """
    lines: list[str] = []
    for line in text.splitlines():
        stripped = " ".join(line.split())
        if stripped:
            lines.append(stripped)
    return "\n".join(lines)


def _fetch_url(url: str, timeout: int = 30) -> str | None:
    """
    Fetch content from a URL with error handling.

    Args:
        url: URL to fetch.
        timeout: Request timeout in seconds.

    Returns:
        Response body as string, or None on failure.
    """
    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "rag-404-test-docs/1.0"},
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            return resp.read().decode("utf-8", errors="replace")
    except Exception as e:
        print(f"  FAILED: {e}")
        return None


def _extract_text_from_html(html: str) -> str:
    """
    Convert HTML to plain text using stdlib HTMLParser.

    Args:
        html: Raw HTML content.

    Returns:
        Extracted plain text with collapsed whitespace.
    """
    extractor = _HTMLTextExtractor()
    extractor.feed(html)
    return extractor.get_text()


def _save_text(text: str, dest: Path) -> None:
    """
    Save text content to a file, creating parent directories as needed.

    Args:
        text: Content to save.
        dest: Destination file path.
    """
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(text, encoding="utf-8")
    print(f"  Saved: {dest} ({len(text):,} chars)")


def _fetch_courtlistener_opinion(
    search_url: str, case_name: str, dest: Path
) -> bool:
    """
    Fetch a court opinion from CourtListener API.

    Uses the search API to find the opinion, then extracts the text
    from the JSON response. Falls back to the snippet if full text
    is unavailable.

    Args:
        search_url: CourtListener search API URL.
        case_name: Human-readable case name for logging.
        dest: Destination file path.

    Returns:
        True if download succeeded, False otherwise.
    """
    if dest.exists():
        print(f"  SKIP (exists): {dest.name}")
        return True

    print(f"  Downloading: {case_name}...")
    raw = _fetch_url(search_url)
    if not raw:
        return False

    try:
        data = json.loads(raw)
        results = data.get("results", [])
        if not results:
            print(f"  No results found for {case_name}")
            return False

        opinion_data = results[0].get("opinions", [{}])[0]
        text = opinion_data.get("plain_text") or opinion_data.get("html_with_citations", "")

        if not text:
            text = opinion_data.get("snippet", "")

        if not text:
            print(f"  No text found for {case_name}")
            return False

        if "<" in text and ">" in text:
            text = _extract_text_from_html(text)

        header = (
            f"{'=' * 70}\n"
            f"{case_name}\n"
            f"Source: CourtListener (public domain)\n"
            f"{'=' * 70}\n\n"
        )
        _save_text(header + text, dest)
        return True

    except (json.JSONDecodeError, KeyError, IndexError) as e:
        print(f"  Parse error for {case_name}: {e}")
        return False


def _fetch_html_page(url: str, title: str, dest: Path) -> bool:
    """
    Fetch an HTML page and save as plain text.

    Args:
        url: URL of the HTML page.
        title: Document title for the header.
        dest: Destination file path.

    Returns:
        True if download succeeded, False otherwise.
    """
    if dest.exists():
        print(f"  SKIP (exists): {dest.name}")
        return True

    print(f"  Downloading: {title}...")
    html = _fetch_url(url)
    if not html:
        return False

    text = _extract_text_from_html(html)
    header = (
        f"{'=' * 70}\n"
        f"{title}\n"
        f"Source: {url} (US government work, public domain)\n"
        f"{'=' * 70}\n\n"
    )
    _save_text(header + text, dest)
    return True


def _fetch_antibiotic_resistance_report(dest: Path) -> bool:
    """
    Fetch the CDC Antibiotic Resistance Threats report by combining
    the overview page with individual pathogen summary pages.

    The full 148-page report is only available as PDF, so this fetches
    the HTML overview plus each pathogen's dedicated page for richer text.

    Args:
        dest: Destination file path.

    Returns:
        True if download succeeded, False otherwise.
    """
    if dest.exists():
        print(f"  SKIP (exists): {dest.name}")
        return True

    print(f"  Downloading: CDC Antibiotic Resistance Threats (multi-page)...")

    pathogen_pages: list[tuple[str, str]] = [
        (
            "Carbapenem-resistant Acinetobacter (URGENT)",
            "https://www.cdc.gov/antimicrobial-resistance/germs/health-concerns/"
            "carbapenem-resistant-acinetobacter.html",
        ),
        (
            "Candida auris (URGENT)",
            "https://www.cdc.gov/antimicrobial-resistance/germs/health-concerns/"
            "candida-auris.html",
        ),
        (
            "Clostridioides difficile (URGENT)",
            "https://www.cdc.gov/antimicrobial-resistance/germs/health-concerns/"
            "c-difficile.html",
        ),
        (
            "Carbapenem-resistant Enterobacteriaceae (URGENT)",
            "https://www.cdc.gov/antimicrobial-resistance/germs/health-concerns/"
            "cre.html",
        ),
        (
            "Drug-resistant Neisseria gonorrhoeae (URGENT)",
            "https://www.cdc.gov/antimicrobial-resistance/germs/health-concerns/"
            "gonorrhea.html",
        ),
        (
            "MRSA (SERIOUS)",
            "https://www.cdc.gov/antimicrobial-resistance/germs/health-concerns/"
            "mrsa.html",
        ),
        (
            "Drug-resistant Tuberculosis (SERIOUS)",
            "https://www.cdc.gov/antimicrobial-resistance/germs/health-concerns/"
            "tuberculosis.html",
        ),
    ]

    sections: list[str] = []

    # Fetch overview page
    overview = _fetch_url(
        "https://www.cdc.gov/antimicrobial-resistance/data-research/threats/index.html"
    )
    if overview:
        sections.append(_extract_text_from_html(overview))
    else:
        print("  WARNING: Overview page failed, continuing with pathogen pages")

    # Fetch individual pathogen pages
    for name, url in pathogen_pages:
        raw = _fetch_url(url)
        if raw:
            text = _extract_text_from_html(raw)
            sections.append(f"--- {name} ---\n\n{text}")
        else:
            print(f"  WARNING: {name} page failed")

    if not sections:
        print("  FAILED: No content retrieved")
        return False

    combined = "\n\n".join(sections)
    header = (
        f"{'=' * 70}\n"
        f"CDC Antibiotic Resistance Threats in the United States (2019)\n"
        f"Source: CDC.gov (US government work, public domain)\n"
        f"Compiled from overview + pathogen-specific pages\n"
        f"{'=' * 70}\n\n"
    )
    _save_text(header + combined, dest)
    return True


# Document registry: (filename, download_function)
_DOCUMENTS: list[tuple[str, object]] = [
    (
        "legal_marbury_v_madison_1803.txt",
        lambda d: _fetch_courtlistener_opinion(
            "https://www.courtlistener.com/api/rest/v4/search/"
            "?type=o&q=marbury+madison&court=scotus&order_by=score+desc",
            "Marbury v. Madison, 5 U.S. 137 (1803)",
            d,
        ),
    ),
    (
        "legal_brown_v_board_1954.txt",
        lambda d: _fetch_courtlistener_opinion(
            "https://www.courtlistener.com/api/rest/v4/search/"
            "?type=o&q=brown+board+education&court=scotus&order_by=score+desc",
            "Brown v. Board of Education, 347 U.S. 483 (1954)",
            d,
        ),
    ),
    (
        "legal_miranda_v_arizona_1966.txt",
        lambda d: _fetch_courtlistener_opinion(
            "https://www.courtlistener.com/api/rest/v4/search/"
            "?type=o&q=miranda+arizona&court=scotus&order_by=score+desc",
            "Miranda v. Arizona, 384 U.S. 436 (1966)",
            d,
        ),
    ),
    (
        "medical_cdc_hand_hygiene.txt",
        lambda d: _fetch_html_page(
            "https://www.cdc.gov/mmwr/preview/mmwrhtml/rr5116a1.htm",
            "CDC Guideline for Hand Hygiene in Health-Care Settings (MMWR 2002)",
            d,
        ),
    ),
    (
        "medical_cdc_opioid_prescribing.txt",
        lambda d: _fetch_html_page(
            "https://www.cdc.gov/mmwr/volumes/65/rr/rr6501e1.htm",
            "CDC Guideline for Prescribing Opioids for Chronic Pain (MMWR 2016)",
            d,
        ),
    ),
    (
        "medical_cdc_antibiotic_resistance.txt",
        lambda d: _fetch_antibiotic_resistance_report(d),
    ),
]


def download_all(force: bool = False) -> dict[str, bool]:
    """
    Download all registered test documents.

    Args:
        force: Re-download even if files already exist.

    Returns:
        Dict mapping filename to download success status.
    """
    DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)
    results: dict[str, bool] = {}

    for filename, download_fn in _DOCUMENTS:
        dest = DOWNLOAD_DIR / filename
        if force and dest.exists():
            dest.unlink()

        success = download_fn(dest)
        results[filename] = success

    return results


def _write_readme(results: dict[str, bool]) -> None:
    """
    Write a README explaining the downloaded documents.

    Args:
        results: Download results mapping filename to success status.
    """
    readme_path = DOWNLOAD_DIR / "README.md"
    content_lines = [
        "# Downloaded Test Documents",
        "",
        "Public domain documents for testing the RAG-404 pipeline.",
        "Generated by `scripts/download_test_docs.py`.",
        "",
        "## Contents",
        "",
    ]
    for filename, success in results.items():
        status = "downloaded" if success else "failed to download"
        content_lines.append(f"- `{filename}` — {status}")

    content_lines.extend([
        "",
        "## Legal",
        "- US Supreme Court opinions (public domain — US court opinions are not copyrightable)",
        "",
        "## Medical",
        "- US government publications (public domain per 17 USC 105)",
        "  - Hand hygiene guideline (clinical practice)",
        "  - Opioid prescribing guideline (treatment protocol, dosing)",
        "  - Antibiotic resistance threats report (pathogen data, resistance mechanisms)",
    ])
    readme_path.write_text("\n".join(content_lines) + "\n", encoding="utf-8")


def main() -> None:
    """
    CLI entry point for downloading test documents.
    """
    print("=" * 50)
    print("RAG-404 Test Document Downloader")
    print("=" * 50)
    print(f"Target directory: {DOWNLOAD_DIR.resolve()}\n")

    results = download_all()

    print(f"\n{'=' * 50}")
    print("Results:")
    succeeded = sum(1 for v in results.values() if v)
    total = len(results)
    for filename, success in results.items():
        status = "OK" if success else "FAILED"
        print(f"  [{status}] {filename}")
    print(f"\n{succeeded}/{total} documents downloaded successfully.")

    if succeeded == 0:
        print("\nWARNING: No documents downloaded. Check network connectivity.")
    elif succeeded < total:
        print(f"\nNOTE: {total - succeeded} document(s) failed. Tests will use available documents.")

    _write_readme(results)


if __name__ == "__main__":
    main()
