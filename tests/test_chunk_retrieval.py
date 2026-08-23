from dataclasses import FrozenInstanceError, replace

import pytest

from hphbiome import (
    ArticleChunk,
    CuratedKnowledgeRecord,
    KnowledgeCollection,
    RetrievedArticleChunk,
    ScientificReference,
    retrieve_article_chunks,
    retrieve_knowledge,
)


def make_record(
    record_id: str,
    *,
    title: str = 'Fictional record title',
    synthesis: str = 'Fictional record synthesis.',
    references: list[str] | None = None,
    review_status: str = 'fictional-reviewed',
) -> CuratedKnowledgeRecord:
    return CuratedKnowledgeRecord(
        id=record_id,
        title=title,
        synthesis=synthesis,
        references=[] if references is None else references,
        review_status=review_status,
    )


def make_reference(
    name: str,
    *,
    identifier: str | None = None,
    canonical_url: str | None = None,
) -> ScientificReference:
    return ScientificReference(
        title=f'Fictional source {name}',
        authors=[f'Example Author {name}'],
        source='Imaginary Research Review',
        identifier=identifier,
        canonical_url=canonical_url,
    )


def make_result() -> RetrievedArticleChunk:
    record = make_record('fictional-record-1')
    return RetrievedArticleChunk(
        chunk=ArticleChunk(record.id, 0, 'Fictional chunk text.'),
        record=record,
        score=1.0,
        references=[],
    )


def test_chunk_result_preserves_identity_provenance_and_immutability() -> None:
    record = make_record('fictional-record-1')
    chunk = ArticleChunk(record.id, 2, '  Exact fictional chunk.\n')
    first_reference = make_reference('first', identifier='fictional-id:first')
    second_reference = make_reference(
        'second', canonical_url='https://example.test/sources/second'
    )
    references = [first_reference, second_reference]

    result = RetrievedArticleChunk(
        chunk=chunk,
        record=record,
        score=1,
        references=references,
    )
    references.reverse()

    assert result.chunk is chunk
    assert result.chunk.id == 'fictional-record-1:chunk:2'
    assert result.chunk.text == '  Exact fictional chunk.\n'
    assert result.record is record
    assert result.score == 1.0
    assert result.references == (first_reference, second_reference)
    with pytest.raises(FrozenInstanceError):
        setattr(result, 'score', 0.5)


@pytest.mark.parametrize(
    ('field_name', 'value', 'error_type', 'message'),
    [
        ('chunk', None, TypeError, r'^chunk must be an ArticleChunk$'),
        (
            'record',
            None,
            TypeError,
            r'^record must be a CuratedKnowledgeRecord$',
        ),
        ('score', True, TypeError, r'^score must be a real number$'),
        ('score', '1', TypeError, r'^score must be a real number$'),
        ('score', float('nan'), ValueError, r'^score must be finite$'),
        ('score', float('inf'), ValueError, r'^score must be finite$'),
    ],
)
def test_chunk_result_rejects_invalid_fields(
    field_name: str,
    value: object,
    error_type: type[Exception],
    message: str,
) -> None:
    with pytest.raises(error_type, match=message):
        replace(make_result(), **{field_name: value})


def test_chunk_result_requires_matching_parent_identity() -> None:
    with pytest.raises(
        ValueError,
        match=r'^chunk\.record_id must match record\.id$',
    ):
        replace(
            make_result(),
            record=make_record('fictional-record-other'),
        )


@pytest.mark.parametrize(
    'references',
    ['fictional-reference', {'fictional-reference'}, ['not-a-reference']],
    ids=['string', 'set', 'invalid-entry'],
)
def test_chunk_result_rejects_invalid_references(references: object) -> None:
    message = (
        r'^references\[0\] must be a ScientificReference$'
        if isinstance(references, list)
        else (
            r'^references must be an ordered sequence of '
            r'ScientificReference$'
        )
    )

    with pytest.raises(TypeError, match=message):
        replace(make_result(), references=references)


def test_retrieval_matches_and_ranks_different_chunks_from_one_article() -> (
    None
):
    record = make_record('fictional-record-1')
    collection = KnowledgeCollection(records=[record])
    partial = ArticleChunk(record.id, 0, 'An amber fictional observation.')
    full = ArticleChunk(record.id, 1, 'An amber comet appears here.')

    results = retrieve_article_chunks(
        collection,
        [partial, full],
        'AMBER comet comet',
    )

    assert tuple(result.chunk for result in results) == (full, partial)
    assert tuple(result.score for result in results) == (1.0, 0.5)
    assert all(result.record is record for result in results)


def test_retrieval_ties_preserve_supplied_chunk_order_across_articles() -> (
    None
):
    first_record = make_record('fictional-record-a')
    second_record = make_record('fictional-record-b')
    collection = KnowledgeCollection(records=[first_record, second_record])
    second_chunk = ArticleChunk(
        second_record.id,
        0,
        'Shared fictional token in the second record.',
    )
    first_chunk = ArticleChunk(
        first_record.id,
        0,
        'Shared fictional token in the first record.',
    )

    results = retrieve_article_chunks(
        collection,
        [second_chunk, first_chunk],
        'shared',
    )

    assert tuple(result.chunk for result in results) == (
        second_chunk,
        first_chunk,
    )


def test_retrieval_searches_only_exact_chunk_text() -> None:
    record = make_record(
        'fictional-record-metadata',
        title='Metadata-only constellation',
        synthesis='Metadata-only nebula.',
        review_status='metadata-only-status',
    )
    collection = KnowledgeCollection(records=[record])
    chunk = ArticleChunk(record.id, 0, 'Unrelated fictional chunk text.')

    assert retrieve_article_chunks(collection, [chunk], 'constellation') == ()
    assert retrieve_article_chunks(collection, [chunk], 'nebula') == ()
    assert retrieve_article_chunks(collection, [chunk], 'status') == ()


def test_retrieval_attaches_exact_chunk_and_resolved_references() -> None:
    identifier = 'fictional-id:alpha'
    canonical_url = 'https://example.test/sources/beta'
    identifier_reference = make_reference('alpha', identifier=identifier)
    url_reference = make_reference('beta', canonical_url=canonical_url)
    record = make_record(
        'fictional-record-1',
        references=[canonical_url, identifier],
    )
    collection = KnowledgeCollection(
        records=[record],
        references=[identifier_reference, url_reference],
    )
    text = '  Traceable fictional chunk text.\n'
    chunk = ArticleChunk(record.id, 0, text)

    result = retrieve_article_chunks(collection, [chunk], 'traceable')[0]

    assert result.chunk is chunk
    assert result.chunk.text == text
    assert result.record is record
    assert result.references == (url_reference, identifier_reference)


def test_retrieval_filters_by_parent_review_status() -> None:
    included = make_record(
        'fictional-record-included',
        review_status='fictional-approved',
    )
    excluded = make_record(
        'fictional-record-excluded',
        review_status='fictional-draft',
    )
    collection = KnowledgeCollection(records=[included, excluded])
    chunks = [
        ArticleChunk(included.id, 0, 'Amber included chunk.'),
        ArticleChunk(excluded.id, 0, 'Amber excluded chunk.'),
    ]

    results = retrieve_article_chunks(
        collection,
        chunks,
        'amber',
        allowed_review_statuses=['fictional-approved'],
    )

    assert tuple(result.record for result in results) == (included,)


def test_retrieval_applies_limit_after_ranking() -> None:
    record = make_record('fictional-record-1')
    collection = KnowledgeCollection(records=[record])
    partial = ArticleChunk(record.id, 0, 'Amber fictional chunk.')
    full = ArticleChunk(record.id, 1, 'Amber comet fictional chunk.')

    results = retrieve_article_chunks(
        collection,
        [partial, full],
        'amber comet',
        limit=1,
    )

    assert tuple(result.chunk for result in results) == (full,)


def test_retrieval_returns_empty_immutable_results_deterministically() -> None:
    record = make_record('fictional-record-1')
    collection = KnowledgeCollection(records=[record])
    chunks = [ArticleChunk(record.id, 0, 'Fictional chunk text.')]

    first = retrieve_article_chunks(collection, chunks, '---')
    second = retrieve_article_chunks(collection, chunks, 'missing')

    assert first == ()
    assert second == ()
    assert retrieve_article_chunks(collection, chunks, 'missing') == second


@pytest.mark.parametrize('query', ['', '  '], ids=['empty', 'whitespace'])
def test_retrieval_rejects_blank_queries(query: str) -> None:
    with pytest.raises(ValueError, match=r'^query must not be blank$'):
        retrieve_article_chunks(KnowledgeCollection(), [], query)


def test_retrieval_rejects_invalid_inputs() -> None:
    with pytest.raises(
        TypeError,
        match=r'^collection must be a KnowledgeCollection$',
    ):
        retrieve_article_chunks(  # type: ignore[arg-type]
            'not-a-collection',
            [],
            'fictional',
        )

    with pytest.raises(
        TypeError,
        match=r'^chunks must be an ordered sequence of ArticleChunk$',
    ):
        retrieve_article_chunks(  # type: ignore[arg-type]
            KnowledgeCollection(),
            {'not-a-chunk'},
            'fictional',
        )

    with pytest.raises(
        TypeError,
        match=r'^chunks\[0\] must be an ArticleChunk$',
    ):
        retrieve_article_chunks(  # type: ignore[list-item]
            KnowledgeCollection(),
            ['not-a-chunk'],
            'fictional',
        )

    with pytest.raises(TypeError, match=r'^query must be a string$'):
        retrieve_article_chunks(  # type: ignore[arg-type]
            KnowledgeCollection(),
            [],
            42,
        )


def test_retrieval_rejects_unknown_chunk_parent() -> None:
    chunk = ArticleChunk(
        'fictional-record-missing',
        0,
        'Fictional matching chunk.',
    )

    with pytest.raises(
        ValueError,
        match=(
            r"^chunk 'fictional-record-missing:chunk:0' references unknown "
            r"curated record 'fictional-record-missing'$"
        ),
    ):
        retrieve_article_chunks(KnowledgeCollection(), [chunk], 'matching')


def test_retrieval_reuses_status_and_limit_validation() -> None:
    with pytest.raises(
        TypeError,
        match=(
            r'^allowed_review_statuses must be a sequence or set of strings$'
        ),
    ):
        retrieve_article_chunks(
            KnowledgeCollection(),
            [],
            'fictional',
            allowed_review_statuses='fictional-status',
        )

    with pytest.raises(ValueError, match=r'^limit must be greater than zero$'):
        retrieve_article_chunks(
            KnowledgeCollection(),
            [],
            'fictional',
            limit=0,
        )


def test_record_level_retrieval_remains_unchanged() -> None:
    record = make_record(
        'fictional-record-1',
        title='Record-level amber title',
        synthesis='Fictional record-level synthesis.',
    )
    collection = KnowledgeCollection(records=[record])
    unrelated_chunk = ArticleChunk(
        record.id,
        0,
        'Chunk text without the matching term.',
    )

    record_results = retrieve_knowledge(collection, 'amber')
    chunk_results = retrieve_article_chunks(
        collection,
        [unrelated_chunk],
        'amber',
    )

    assert tuple(result.record for result in record_results) == (record,)
    assert chunk_results == ()
