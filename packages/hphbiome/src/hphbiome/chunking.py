from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field

from hphbiome.article import ArticleText


def _validate_non_blank_string(field_name: str, value: object) -> None:
    if not isinstance(value, str):
        raise TypeError(f'{field_name} must be a string')
    if not value.strip():
        raise ValueError(f'{field_name} must not be blank')


@dataclass(frozen=True)
class ArticleChunk:
    """An exact ordered chunk associated with its parent curated record."""

    record_id: str
    index: int
    text: str
    id: str = field(init=False)

    def __post_init__(self) -> None:
        _validate_non_blank_string('record_id', self.record_id)
        if isinstance(self.index, bool) or not isinstance(self.index, int):
            raise TypeError('index must be an integer')
        if self.index < 0:
            raise ValueError('index must be zero or greater')
        if not isinstance(self.text, str):
            raise TypeError('text must be a string')
        if not self.text:
            raise ValueError('text must not be empty')

        object.__setattr__(
            self,
            'id',
            f'{self.record_id}:chunk:{self.index}',
        )


def _normalize_articles(value: object) -> tuple[ArticleText, ...]:
    if isinstance(value, (str, bytes, bytearray)) or not isinstance(
        value, Sequence
    ):
        raise TypeError('articles must be an ordered sequence of ArticleText')

    articles: list[ArticleText] = []
    for index, article in enumerate(value):
        if not isinstance(article, ArticleText):
            raise TypeError(f'articles[{index}] must be an ArticleText')
        articles.append(article)
    return tuple(articles)


def _validate_max_chunk_size(value: object) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise TypeError('max_chunk_size must be an integer')
    if value <= 0:
        raise ValueError('max_chunk_size must be greater than zero')
    return value


def _split_text(text: str, max_chunk_size: int) -> tuple[str, ...]:
    chunks: list[str] = []
    start = 0
    while start < len(text):
        end = min(start + max_chunk_size, len(text))
        if end < len(text):
            for boundary in range(end, start, -1):
                if text[boundary - 1].isspace():
                    end = boundary
                    break

        chunks.append(text[start:end])
        start = end
    return tuple(chunks)


def chunk_article_texts(
    articles: Sequence[ArticleText],
    max_chunk_size: int,
) -> tuple[ArticleChunk, ...]:
    """Split ordered articles into deterministic, non-overlapping chunks.

    ``max_chunk_size`` counts Python characters. Each boundary prefers the
    last whitespace character within the size limit and includes it unchanged
    in the preceding chunk. When no whitespace is available, the boundary is
    exactly the size limit. Concatenating each article's chunks reconstructs
    its original text exactly.
    """
    normalized_articles = _normalize_articles(articles)
    chunk_size = _validate_max_chunk_size(max_chunk_size)

    chunks: list[ArticleChunk] = []
    for article in normalized_articles:
        for index, text in enumerate(_split_text(article.text, chunk_size)):
            chunks.append(
                ArticleChunk(
                    record_id=article.record_id,
                    index=index,
                    text=text,
                )
            )
    return tuple(chunks)
