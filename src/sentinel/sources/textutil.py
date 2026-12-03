"""Turn Teams HTML and quoted email into plain text, so less noise and no markup reach the model."""
import re
from html.parser import HTMLParser

_BLOCK = {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "blockquote"}
_QUOTE_START = re.compile(
    r"^\s*(?:(?:From|Sent|To|Cc|Subject):\s|On .{5,200} wrote:\s*$|-{2,}\s*(?:Original Message|Forwarded message)|_{5,})",
    re.IGNORECASE)


class _Text(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self._skip = [], 0

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style"):
            self._skip += 1
        elif tag in _BLOCK:
            self.out.append("\n")

    def handle_endtag(self, tag):
        if tag in ("script", "style"):
            self._skip = max(0, self._skip - 1)
        elif tag in _BLOCK:
            self.out.append("\n")

    def handle_data(self, data):
        if not self._skip:
            self.out.append(data)


def tidy(text: str) -> str:
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in (text or "").splitlines()]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).strip()


def html_to_text(html: str) -> str:
    p = _Text()
    p.feed(html or "")
    return tidy("".join(p.out))


def trim_quoted(text: str) -> str:
    """Keep what the sender wrote; drop quoted history and the header block of earlier mails."""
    kept = []
    for ln in (text or "").splitlines():
        if ln.lstrip().startswith(">"):
            continue
        if _QUOTE_START.match(ln) and any(k.strip() for k in kept):
            break
        kept.append(ln)
    return tidy("\n".join(kept))
