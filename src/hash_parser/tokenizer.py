"""Tokenizer for .Hsh files, emulating fscanf behaviour.

HASH.X uses fscanf(fin, "%1s", &c) to read command characters and
fscanf(fin, "%d"/"%lf", ...) to read numbers.  fscanf skips whitespace
(spaces, tabs, newlines) between tokens and treats commas as part of the
format in some implementations.  This tokenizer replicates that behaviour.
"""

from __future__ import annotations

import re
from typing import Iterator


# Whitespace and comma separators (fscanf treats these as delimiters)
_DELIMITERS = re.compile(r"[\s,]+")


def tokenize(text: str) -> Iterator[str]:
    """Yield non-empty tokens from HASH text, splitting on whitespace/comma.

    Handles the '*' comment syntax: when a '*' token is encountered,
    all tokens up to and including the next '*' are consumed and yielded
    so the caller can skip them.
    """
    # Strip trailing EOF character (0x1A) that X68000 files may contain
    text = text.rstrip("\x1a")

    for token in _DELIMITERS.split(text):
        if token:
            yield token
