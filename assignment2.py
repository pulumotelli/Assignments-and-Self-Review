"""CLI URL fetcher and HTML parser for counting dangerous words.

This module downloads content from an HTTP or HTTPS URL using only the Python
standard library, detects whether the content is UTF-8 encoded HTML, counts
whole-word occurrences of predefined dangerous words in visible text, and
saves the raw downloaded bytes to a user-specified local file path.
"""

import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

DANGEROUS_WORDS: tuple[str, ...] = (
    "bomb",
    "kill",
    "murder",
    "terror",
    "terrorist",
    "terrorists",
    "terrorism",
)

DANGEROUS_WORDS_PATTERN: re.Pattern[str] = re.compile(
    r"\b(?:" + "|".join(re.escape(word) for word in DANGEROUS_WORDS) + r")\b",
    re.IGNORECASE,
)

HTML_MIME_TYPES: frozenset[str] = frozenset(
    {"text/html", "application/xhtml+xml"}
)
GENERIC_MIME_TYPES: frozenset[str] = frozenset(
    {"", "application/octet-stream"}
)
HTML_MARKER_PATTERN: re.Pattern[str] = re.compile(
    r"<(?:!doctype\s+html|html|head|body|div|p)\b",
    re.IGNORECASE,
)

REQUEST_TIMEOUT_SECONDS: int = 15
USER_AGENT: str = (
    "Assignment2Fetcher/1.0 (https://www.hamk.fi/; student@hamk.fi)"
)


class TextExtractor(HTMLParser):
    """HTML parser that extracts visible text outside ignored elements.

    Text inside ``<script>``, ``<style>``, and ``<noscript>`` tags is skipped.
    """

    _IGNORED_TAGS: frozenset[str] = frozenset({"script", "style", "noscript"})

    def __init__(self) -> None:
        """Initialize the HTML parser with character reference decoding."""
        super().__init__(convert_charrefs=True)
        self._chunks: list[str] = []
        self._skip_depth: int = 0

    def handle_starttag(
        self,
        tag: str,
        attrs: list[tuple[str, str | None]],
    ) -> None:
        """Track entry into ignored tags."""
        if tag.lower() in self._IGNORED_TAGS:
            self._skip_depth += 1

    def handle_endtag(self, tag: str) -> None:
        """Track exit from ignored tags."""
        if tag.lower() in self._IGNORED_TAGS and self._skip_depth > 0:
            self._skip_depth -= 1

    def handle_data(self, data: str) -> None:
        """Collect visible text outside ignored tags."""
        if self._skip_depth == 0:
            text = data.strip()
            if text:
                self._chunks.append(text)

    def get_text(self) -> str:
        """Return all extracted text chunks joined with single spaces."""
        return " ".join(self._chunks)


def is_valid_url(url: str) -> bool:
    """Validate that a string is a well-formed HTTP or HTTPS URL.

    Args:
        url: Candidate URL string.

    Returns:
        True if the URL has an http/https scheme and a valid host,
        False otherwise.
    """
    if not url or any(ch.isspace() for ch in url):
        return False

    try:
        parsed = urllib.parse.urlparse(url)
        _ = parsed.port
    except ValueError:
        return False

    return (
        parsed.scheme.lower() in {"http", "https"}
        and bool(parsed.netloc)
        and bool(parsed.hostname)
    )


def fetch_url(url: str) -> tuple[bytes, str]:
    """Download raw bytes and Content-Type header from an HTTP(S) URL.

    Args:
        url: Validated HTTP or HTTPS URL to fetch.

    Returns:
        A tuple of ``(raw_bytes, content_type)`` where ``content_type`` is
        the ``Content-Type`` response header value (or empty string if absent).
    """
    request = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT},
    )
    with urllib.request.urlopen(
        request,
        timeout=REQUEST_TIMEOUT_SECONDS,
    ) as response:
        raw_bytes = response.read()
        content_type = response.headers.get("Content-Type", "")
    return raw_bytes, content_type


def extract_utf8_html(raw_bytes: bytes, content_type: str) -> str | None:
    """Check whether raw bytes represent UTF-8 HTML and decode them.

    Inspects the HTTP ``Content-Type`` MIME type and charset parameter, then
    verifies strict UTF-8 decoding. If ``Content-Type`` is missing or generic,
    falls back to searching for common HTML markers after strict UTF-8
    decoding.

    Args:
        raw_bytes: Downloaded response body bytes.
        content_type: HTTP ``Content-Type`` header string.

    Returns:
        Decoded UTF-8 HTML string if detected as UTF-8 HTML, otherwise None.
    """
    parts = [part.strip() for part in content_type.split(";")]
    mime_type = parts[0].lower() if parts else ""

    charset: str | None = None
    for param in parts[1:]:
        if "=" in param:
            key, value = param.split("=", 1)
            if key.strip().lower() == "charset":
                charset = value.strip().strip('"').strip("'").lower()
                break

    if charset is not None and charset not in {"utf-8", "utf8"}:
        return None

    is_html_mime = mime_type in HTML_MIME_TYPES
    is_generic_mime = mime_type in GENERIC_MIME_TYPES

    if not is_html_mime and not is_generic_mime:
        return None

    try:
        decoded_text = raw_bytes.decode("utf-8", errors="strict")
    except UnicodeDecodeError:
        return None

    if is_html_mime:
        return decoded_text

    if "\x00" in decoded_text:
        return None

    if HTML_MARKER_PATTERN.search(decoded_text):
        return decoded_text

    return None


def count_dangerous_words(html_text: str) -> int:
    """Extract visible text from HTML and count dangerous words.

    Counts case-insensitive, whole-word matches for ``DANGEROUS_WORDS``
    outside ``<script>``, ``<style>``, and ``<noscript>`` elements.

    Args:
        html_text: UTF-8 decoded HTML string.

    Returns:
        Number of dangerous word occurrences found.
    """
    parser = TextExtractor()
    parser.feed(html_text)
    parser.close()
    visible_text = parser.get_text()
    return len(DANGEROUS_WORDS_PATTERN.findall(visible_text))


def save_bytes(path_str: str, content: bytes) -> bool:
    """Save raw bytes to the specified filesystem path in binary mode.

    Args:
        path_str: Destination file path string.
        content: Raw bytes to write verbatim.

    Returns:
        True if saving succeeded, False otherwise.
    """
    cleaned_path = path_str.strip()
    if not cleaned_path or cleaned_path.endswith(("/", "\\")):
        return False

    try:
        target = Path(cleaned_path)
        if target.is_dir():
            return False

        with target.open("wb") as file:
            file.write(content)
        return True
    except (OSError, ValueError):
        return False


def main() -> None:
    """Run the CLI URL downloader and dangerous-word analyzer."""
    try:
        raw_url = input("Give me a valid URL to download? ")
        url = raw_url.strip()

        if not is_valid_url(url):
            print(f"Error opening url: {url}")
            return

        try:
            raw_bytes, content_type = fetch_url(url)
        except (
            urllib.error.HTTPError,
            urllib.error.URLError,
            TimeoutError,
            ValueError,
            UnicodeDecodeError,
            OSError,
        ):
            print(f"Error opening url: {url}")
            return
        except Exception:
            print(f"Error opening url: {url}")
            return

        html_text = extract_utf8_html(raw_bytes, content_type)
        if html_text is None:
            print("Doesn't appear to be an HTML file with utf-8 encoding.")
        else:
            count = count_dangerous_words(html_text)
            print(f"Number of dangerous words: {count}")

        raw_path = input("Give me a valid path to save the contents? ")
        save_path = raw_path.strip()

        if save_bytes(save_path, raw_bytes):
            print(f"Saving succeeded to: {save_path}")
        else:
            print("Saving failed.")
    except (KeyboardInterrupt, EOFError):
        print("\nOperation canceled.", file=sys.stderr)


if __name__ == "__main__":
    main()
