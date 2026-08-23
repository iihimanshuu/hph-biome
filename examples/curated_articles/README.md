# Initial curated article corpus

This directory contains the initial curated article corpus for the HPH Biome
MVP. Each lowercase `<record-id>.txt` file is a curated article summary
associated with one record in `collection.json`.

All records currently have the caller-defined review status `draft`. The status
does not indicate publication peer-review status and must not be interpreted as
clinical approval.

The corpus is informational knowledge for retrieval development. It is not
medical advice, diagnostic guidance, or a treatment recommendation.

## Files and provenance

`collection.json` uses knowledge-collection schema version 1. Its records and
scientific references are ordered by record ID. Each record links to exactly one
`ScientificReference` through its DOI identifier, and each reference also
contains the canonical DOI URL.

The complete curated summary is stored only in the corresponding `.txt` file.
The record's `synthesis` is copied verbatim from that file's `SUMMARY` section.
No source PDF or complete source article is included.

### `crc-microbiome-yadav-2024`

- Title: Gut Microbiome–Colorectal Cancer Relationship
- Authors, in source order: Devvrat Yadav; Chiranjeevi Sainatham; Evgenii
  Filippov; Sai Gautham Kanagala; Syed Murtaza Ishaq; Thejus Jayakrishnan
- Journal: Microorganisms
- Year: 2024
- Volume: 12
- Article: 484
- DOI:
  [10.3390/microorganisms12030484](https://doi.org/10.3390/microorganisms12030484)
- Article type: Review
- Text type: Curated article summary
- Review status: `draft`
- Source license: CC BY 4.0
- Redistribution basis: Original summarized text; full source article is not
  reproduced.
- Text file: `crc-microbiome-yadav-2024.txt`

### `diet-microbiota-duncanson-2024`

- Title: Diet-microbiota associations in gastrointestinal research: a systematic
  review
- Authors, in source order: Kerith Duncanson; Georgina Williams; Emily C. Hoedt;
  Clare E. Collins; Simon Keely; Nicholas J. Talley
- Journal: Gut Microbes
- Year: 2024
- Volume: 16
- Issue: 1
- Article: 2350785
- DOI:
  [10.1080/19490976.2024.2350785](https://doi.org/10.1080/19490976.2024.2350785)
- Article type: Systematic Review
- Text type: Curated article summary
- Review status: `draft`
- Source license: CC BY 4.0
- Redistribution basis: Original summarized text; the complete source article is
  not reproduced.
- Text file: `diet-microbiota-duncanson-2024.txt`

### `fmt-gut-microbiome-ghani-2024`

- Title: Faecal (or intestinal) microbiota transplant: a tool for repairing the
  gut microbiome
- Authors, in source order: Rohma Ghani; Despoina Chrysostomou; Lauren A.
  Roberts; Madhumitha Pandiaraja; Julian R. Marchesi; Benjamin H. Mullish
- Journal: Gut Microbes
- Year: 2024
- Volume: 16
- Issue: 1
- Article: 2423026
- DOI:
  [10.1080/19490976.2024.2423026](https://doi.org/10.1080/19490976.2024.2423026)
- Article type: Review
- Text type: Curated article summary
- Review status: `draft`
- Source license: CC BY 4.0
- Redistribution basis: Original summarized text; the complete source article is
  not reproduced.
- Text file: `fmt-gut-microbiome-ghani-2024.txt`

### `intestinal-barrier-matar-2024`

- Title: Intestinal Barrier Impairment, Preservation, and Repair: An Update
- Authors, in source order: Ayah Matar; John A. Damianos; Kara J. Jencks;
  Michael Camilleri
- Journal: Nutrients
- Year: 2024
- Volume: 16
- Article: 3494
- DOI: [10.3390/nu16203494](https://doi.org/10.3390/nu16203494)
- Article type: Review
- Text type: Curated article summary
- Review status: `draft`
- Source license: CC BY 4.0
- Redistribution basis: Original summarized text; the full source article is not
  reproduced.
- Text file: `intestinal-barrier-matar-2024.txt`

### `microbiome-gut-brain-costa-2024`

- Title: Importance of good hosting: reviewing the bi-directionality of the
  microbiome-gut-brain-axis
- Authors, in source order: Carolina F. F. A. Costa; Joana Ferreira-Gomes;
  Fernando Barbosa; Benedita Sampaio-Maia; Philip W. J. Burnet
- Journal: Frontiers in Neuroscience
- Year: 2024
- Volume: 18
- Article: 1386866
- DOI: [10.3389/fnins.2024.1386866](https://doi.org/10.3389/fnins.2024.1386866)
- Article type: Mini Review
- Text type: Curated article summary
- Review status: `draft`
- Source license: Creative Commons Attribution (CC BY)
- Redistribution basis: Original summarized text; the complete source article is
  not reproduced.
- Text file: `microbiome-gut-brain-costa-2024.txt`

### `sibo-related-diseases-roszkowska-2024`

- Title: Small Intestinal Bacterial Overgrowth (SIBO) and Twelve Groups of
  Related Diseases—Current State of Knowledge
- Authors, in source order: Paulina Roszkowska; Emilia Klimczak; Ewa Ostrycharz;
  Aleksandra Rączka; Iwona Wojciechowska-Koszko; Andrzej Dybus; Yeong-Hsiang
  Cheng; Yu-Hsiang Yu; Szymon Mazgaj; Beata Hukowska-Szematowicz
- Journal: Biomedicines
- Year: 2024
- Volume: 12
- Article: 1030
- DOI:
  [10.3390/biomedicines12051030](https://doi.org/10.3390/biomedicines12051030)
- Article type: Review
- Text type: Curated article summary
- Review status: `draft`
- Source license: CC BY 4.0
- Redistribution basis: Original summarized text; the complete source article is
  not reproduced.
- Text file: `sibo-related-diseases-roszkowska-2024.txt`

## Loading and validation

The standalone `hphbiome` APIs load and validate the collection and article text
without a HiperHealth dependency:

```python
from pathlib import Path

from hphbiome import (
    chunk_article_texts,
    load_article_texts,
    load_knowledge_collection_json,
    retrieve_article_chunks,
)

corpus_directory = Path('examples/curated_articles')
collection = load_knowledge_collection_json(
    corpus_directory / 'collection.json'
)
articles = load_article_texts(corpus_directory, collection)
chunks = chunk_article_texts(articles, max_chunk_size=1200)
results = retrieve_article_chunks(
    collection,
    chunks,
    'microbiome',
    allowed_review_statuses=['draft'],
)
```

The chunk size above is a reproducible smoke-test configuration, not a corpus or
library default. For each article, concatenating its chunks in index order must
reconstruct the loaded text exactly.

Real corpus content is deliberately separate from fictional automated test
fixtures. Automated tests must not copy scientific assertions from these files.

## Local-only source material

Do not commit source PDFs, unlicensed complete article text, PHI, or patient
information. Any material that must remain local belongs under
`examples/curated_articles/local-only/`, which Git ignores. PDFs placed directly
in this directory are also ignored as an additional safeguard.
