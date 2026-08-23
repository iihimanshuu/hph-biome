# hphbiome

Reusable HPH Biome library utilities.

This package is intentionally independent from HiperHealth so it can be used by
other Python projects. The HiperHealth skill adapter lives in the sibling
`hphbiome-hiperhealth` package.

## Patient-context utilities

The example below uses fictional, non-sensitive data:

```python
from hphbiome import (
    build_biome_context,
    build_prompt_fragment,
    missing_recommended_fields,
)

patient = {
    'symptoms': 'Example symptom description',
    'dietary_history': 'Example dietary pattern',
    'stool_pattern': '',
}

missing_fields = missing_recommended_fields(patient)
context = build_biome_context(patient)
prompt_fragment = build_prompt_fragment()

print(missing_fields)
print(context)
print(prompt_fragment)
```

`missing_recommended_fields` identifies recommended fields without a value.
`build_biome_context` separates available fields from missing ones, and
`build_prompt_fragment` returns cautious guidance for downstream prompting.

These utilities organize supplied context only. They do not validate medical
claims, provide a diagnosis, recommend treatment, or replace professional
medical judgment.

## Curated-knowledge backend workflow

The following standalone example mirrors the repository's end-to-end backend
integration test. It uses only public `hphbiome` APIs, Python's standard
library, and obviously fictional data. HiperHealth is not required.

```python
from pathlib import Path
from pprint import pprint
from tempfile import TemporaryDirectory

from hphbiome import (
    CuratedKnowledgeRecord,
    KnowledgeCollection,
    ScientificReference,
    build_structured_knowledge_context,
    build_text_knowledge_context,
    load_knowledge_collection_json,
    retrieve_knowledge,
    save_knowledge_collection_json,
)

alpha_reference = ScientificReference(
    title='Fictional amber source',
    authors=['Example Author Alpha'],
    source='Imaginary Research Review',
    identifier='fictional-id:alpha',
    canonical_url='https://example.test/sources/alpha',
)
beta_reference = ScientificReference(
    title='Fictional comet source',
    authors=['Example Author Beta', 'Example Author Gamma'],
    source='Imaginary Research Review',
    identifier='fictional-id:beta',
    canonical_url='https://example.test/sources/beta',
)

visible_record = CuratedKnowledgeRecord(
    id='fictional-record-visible',
    title='Fictional amber comet observation',
    synthesis='A fictional synthesis preserving its supplied wording.',
    references=[
        beta_reference.canonical_url,
        alpha_reference.identifier,
    ],
    review_status='fictional-visible',
)
hidden_record = CuratedKnowledgeRecord(
    id='fictional-record-hidden',
    title='Fictional amber comet hidden observation',
    synthesis='A fictional result excluded by caller-defined status.',
    references=[beta_reference.identifier],
    review_status='fictional-hidden',
)

collection = KnowledgeCollection(
    records=[visible_record, hidden_record],
    references=[alpha_reference, beta_reference],
)

with TemporaryDirectory() as directory:
    collection_path = Path(directory) / 'fictional-knowledge.json'
    save_knowledge_collection_json(collection, collection_path)
    loaded_collection = load_knowledge_collection_json(collection_path)

    assert loaded_collection == collection

    results = retrieve_knowledge(
        loaded_collection,
        'amber comet',
        allowed_review_statuses=['fictional-visible'],
        limit=2,
    )
    structured_context = build_structured_knowledge_context(results)
    text_context = build_text_knowledge_context(results)

    for result in results:
        print(result.record.id, result.score)
        for reference in result.references:
            print(' ', reference.identifier, reference.canonical_url)

    pprint(structured_context)
    print(text_context)
```

The output contains only `fictional-record-visible`, with a relevance score of
`1.0`. Its two references remain in the order declared on the record: beta, then
alpha. Both the structured and text context include the record ID, review
status, score, reference identifiers, and canonical URLs.

`save_knowledge_collection_json` writes deterministic UTF-8 JSON, and
`load_knowledge_collection_json` reconstructs and validates the collection.
Record reference strings resolve against either a scientific-reference
identifier or canonical URL. Review statuses are caller-defined and matched
exactly; the library does not define or advance a review workflow.

`retrieve_knowledge` searches only curated record titles and syntheses. Context
generation preserves the supplied synthesis and provenance without summarizing,
extending, or reinterpreting it.

## Package boundary

The models, validation, persistence, retrieval, and context functions above
belong to the standalone `hphbiome` package. The optional `hphbiome-hiperhealth`
package accepts the same `KnowledgeCollection` and delegates explicit queries to
these APIs; it does not reimplement the backend.

Curated knowledge is informational input. HPH Biome does not diagnose, recommend
treatment, validate scientific or medical claims, or replace professional
judgment. Applications must protect patient information and must not treat
supplied content as automatically reviewed, complete, or clinically
authoritative.
