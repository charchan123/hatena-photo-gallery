"""Formatting for article titles at display boundaries only."""
import re

TITLE_DATE = re.compile(r"^(\d{4}年\d{1,2}月\d{1,2}日)(?=$|\s|[^\d])")


def format_article_title(title):
    match = TITLE_DATE.match(title)
    if not match:
        return title
    tail = title[match.end():].lstrip(" \t\u3000")
    return f"{match.group()}　{tail}" if tail else title
