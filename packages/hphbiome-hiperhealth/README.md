# hphbiome-hiperhealth

HiperHealth skill adapter for the reusable `hphbiome` library.

This package provides the `HPHBiomeSkill` class and a `hiperhealth.skills` entry
point. It intentionally keeps HPH Biome logic in the standalone `hphbiome`
package and only adapts it to HiperHealth's skill API.

## Explicit curated-knowledge queries

The complete standalone workflow is documented in the
[`hphbiome` package README](../hphbiome/README.md#curated-knowledge-backend-workflow).
Create or load the `KnowledgeCollection` with that package, then pass it to
`HPHBiomeSkill(collection=collection)`.

Retrieval runs only when the HiperHealth stage call explicitly supplies both
`hphbiome_query` and `hphbiome_allowed_review_statuses`. The optional
`hphbiome_limit` is applied after deterministic filtering and ranking. The
adapter exposes result dictionaries, structured context, and text context at:

```text
ctx.results[stage]['hphbiome']['curated_knowledge']
```

The adapter never derives a query from patient context and does not add
retrieved content to prompt fragments automatically. It delegates model
validation, persistence, retrieval, filtering, and context generation to the
standalone package, preserving record and scientific-reference provenance.

Neither package generates diagnoses or treatment recommendations, and neither
replaces professional judgment. Callers remain responsible for the safety,
quality, review status, licensing, and privacy of supplied content.
