from dataclasses import FrozenInstanceError, replace

import pytest

from hphbiome import (
    ArticleChunk,
    ArticleText,
    CuratedKnowledgeRecord,
    KnowledgeCollection,
    ScientificReference,
    chunk_article_texts,
)


def test_article_chunk_is_immutable_with_a_deterministic_id() -> None:
    chunk = ArticleChunk(
        record_id='fictional-record-1',
        index=2,
        text='Fictional chunk text.',
    )

    assert chunk.id == 'fictional-record-1:chunk:2'
    assert chunk.record_id == 'fictional-record-1'
    assert chunk.index == 2
    assert chunk.text == 'Fictional chunk text.'
    assert replace(chunk, index=3).id == 'fictional-record-1:chunk:3'
    with pytest.raises(FrozenInstanceError):
        setattr(chunk, 'text', 'Changed text')


@pytest.mark.parametrize(
    ('field_name', 'value', 'error_type', 'message'),
    [
        ('record_id', 42, TypeError, r'^record_id must be a string$'),
        ('record_id', '  ', ValueError, r'^record_id must not be blank$'),
        ('index', True, TypeError, r'^index must be an integer$'),
        ('index', 1.5, TypeError, r'^index must be an integer$'),
        ('index', -1, ValueError, r'^index must be zero or greater$'),
        ('text', None, TypeError, r'^text must be a string$'),
        ('text', '', ValueError, r'^text must not be empty$'),
    ],
)
def test_article_chunk_rejects_invalid_fields(
    field_name: str,
    value: object,
    error_type: type[Exception],
    message: str,
) -> None:
    chunk = ArticleChunk('fictional-record-1', 0, 'Fictional chunk.')

    with pytest.raises(error_type, match=message):
        replace(chunk, **{field_name: value})


def test_text_smaller_than_maximum_produces_one_exact_chunk() -> None:
    article = ArticleText('fictional-record-1', 'Short fictional text.')

    chunks = chunk_article_texts([article], 100)

    assert chunks == (ArticleChunk('fictional-record-1', 0, article.text),)


def test_chunking_prefers_whitespace_and_reconstructs_exact_text() -> None:
    article = ArticleText('fictional-record-1', 'Alpha beta gamma delta')

    chunks = chunk_article_texts([article], 10)

    assert tuple(chunk.text for chunk in chunks) == (
        'Alpha ',
        'beta ',
        'gamma ',
        'delta',
    )
    assert ''.join(chunk.text for chunk in chunks) == article.text
    assert all(len(chunk.text) <= 10 for chunk in chunks)


def test_paragraphs_and_newlines_are_preserved_exactly() -> None:
    text = 'Fictional first paragraph.\r\n\r\nFictional second paragraph.\n'
    article = ArticleText('fictional-record-paragraphs', text)

    chunks = chunk_article_texts([article], 18)

    assert len(chunks) > 1
    assert ''.join(chunk.text for chunk in chunks) == text
    assert '\r\n' in ''.join(chunk.text for chunk in chunks)
    assert all(len(chunk.text) <= 18 for chunk in chunks)


def test_unicode_text_is_preserved_without_normalization() -> None:
    text = 'Fictional café Δ 日本語 text with naïve spacing.'
    article = ArticleText('fictional-record-unicode', text)

    chunks = chunk_article_texts([article], 12)

    assert ''.join(chunk.text for chunk in chunks) == text
    assert chunks == chunk_article_texts([article], 12)


def test_long_uninterrupted_text_uses_fixed_width_boundaries() -> None:
    article = ArticleText('fictional-record-long', 'x' * 25)

    chunks = chunk_article_texts([article], 10)

    assert tuple(len(chunk.text) for chunk in chunks) == (10, 10, 5)
    assert ''.join(chunk.text for chunk in chunks) == article.text


def test_repeated_chunking_has_stable_ids_and_output() -> None:
    article = ArticleText(
        'fictional-record-repeat',
        'Repeated fictional text produces stable chunks.',
    )

    first = chunk_article_texts((article,), 14)
    second = chunk_article_texts((article,), 14)

    assert first == second
    assert tuple(chunk.id for chunk in first) == tuple(
        f'fictional-record-repeat:chunk:{index}' for index in range(len(first))
    )


def test_multiple_articles_preserve_parent_order_and_reset_indices() -> None:
    first = ArticleText('fictional-record-b', 'First fictional article text.')
    second = ArticleText(
        'fictional-record-a',
        'Second fictional article text.',
    )

    chunks = chunk_article_texts([first, second], 12)

    first_chunks = tuple(
        chunk for chunk in chunks if chunk.record_id == first.record_id
    )
    second_chunks = tuple(
        chunk for chunk in chunks if chunk.record_id == second.record_id
    )
    assert chunks == first_chunks + second_chunks
    assert tuple(chunk.index for chunk in first_chunks) == tuple(
        range(len(first_chunks))
    )
    assert tuple(chunk.index for chunk in second_chunks) == tuple(
        range(len(second_chunks))
    )
    assert ''.join(chunk.text for chunk in first_chunks) == first.text
    assert ''.join(chunk.text for chunk in second_chunks) == second.text


@pytest.mark.parametrize('max_chunk_size', [0, -1], ids=['zero', 'negative'])
def test_chunking_rejects_non_positive_sizes(max_chunk_size: int) -> None:
    article = ArticleText('fictional-record-1', 'Fictional text.')

    with pytest.raises(
        ValueError,
        match=r'^max_chunk_size must be greater than zero$',
    ):
        chunk_article_texts([article], max_chunk_size)


@pytest.mark.parametrize(
    'max_chunk_size',
    [True, False, 1.5, '10', None],
    ids=['true', 'false', 'float', 'string', 'none'],
)
def test_chunking_rejects_non_integer_sizes(max_chunk_size: object) -> None:
    article = ArticleText('fictional-record-1', 'Fictional text.')

    with pytest.raises(
        TypeError,
        match=r'^max_chunk_size must be an integer$',
    ):
        chunk_article_texts(
            [article],
            max_chunk_size,  # type: ignore[arg-type]
        )


def test_chunking_returns_an_immutable_empty_tuple_for_no_articles() -> None:
    assert chunk_article_texts([], 10) == ()


def test_chunking_rejects_invalid_article_collections() -> None:
    with pytest.raises(
        TypeError,
        match=r'^articles must be an ordered sequence of ArticleText$',
    ):
        chunk_article_texts(  # type: ignore[arg-type]
            {'fictional-record-1'},
            10,
        )

    with pytest.raises(
        TypeError,
        match=r'^articles\[0\] must be an ArticleText$',
    ):
        chunk_article_texts(  # type: ignore[list-item]
            ['not-an-article'],
            10,
        )


def test_chunk_parent_provenance_resolves_through_collection() -> None:
    reference = ScientificReference(
        title='Fictional source title',
        authors=['Example Author'],
        source='Imaginary Research Review',
        identifier='fictional-id:chunk-source',
    )
    record = CuratedKnowledgeRecord(
        id='fictional-record-1',
        title='Fictional record title',
        synthesis='Fictional record synthesis.',
        references=['fictional-id:chunk-source'],
        review_status='fictional-reviewed',
    )
    collection = KnowledgeCollection(
        records=[record],
        references=[reference],
    )
    article = ArticleText(record.id, 'Fictional article text for chunking.')

    chunks = chunk_article_texts([article], 12)

    assert chunks
    assert all(chunk.record_id == record.id for chunk in chunks)
    assert collection.resolve_references(chunks[0].record_id) == (reference,)
