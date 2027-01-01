"""How the words of the sources a finding rests on are told, whatever was judged (DEC-015 point
5)."""

from __future__ import annotations

from collections.abc import Iterable

from _lib.research.facts.fact_findings import Quote


def of(quotes: Iterable[Quote], indent: str) -> list[str]:
    """The words of the sources a finding rests on, a line each."""
    return [f"{indent}{told(each)}" for each in quotes]


def told(quote: Quote) -> str:
    """The exact words, with their passage, the model they are of, and where they are from."""
    of_model = f", of {quote.model}" if quote.model else ""
    suspect = ", a passage that addresses an AI" if quote.addresses_an_ai else ""
    return f"“{quote.quote}” ({quote.passage}{of_model}{suspect}; {quote.source})"
