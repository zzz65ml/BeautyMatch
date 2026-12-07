# Synthetic Recommendation Dataset

## Purpose and provenance

The local prototype uses deterministic synthetic records only. The generator is `backend/app/recommendations/synthetic_dataset.py`, dataset version `synthetic-catalog-v1`, with default seed `202503`. It creates 20 creator profiles and 100 tutorial records, with five tutorials associated with each synthetic creator. Identifiers and display names are generated labels; they do not represent real creators, accounts, or people.

Every profile is validated as `FacialFeatureProfile` schema 2.0 before it is adapted for matching. Creator and tutorial records are marked `data_source="synthetic"` and `is_synthetic=true`. The matching engine rejects candidates without this explicit provenance.

## Generated feature data

- Numeric features are generated within the matching configuration's declared ranges using an isolated seeded random generator.
- Controlled categories are selected only from the configuration's allowed values. Manual eyelid labels and rule-estimated categories retain their respective provenance.
- Color values are generated from fixed illustrative RGB palettes and converted to CIELAB with OpenCV. They are not extracted from a face or photograph, and their reliability is `not_assessed`.
- Some profiles intentionally omit hair or geometry measurements and some carry low-quality or rule-estimated values. These cases exercise missing-data and quality gates; they are not observations about people.
- Synthetic image-quality metadata explicitly indicates that no image applies. No actual photos, landmarks, face embeddings, identity vectors, contact details, or remote creator links are present.
- Style tags cover the configured Natural, Neutral, Party, and Cute options, including some multi-tag tutorials for compatibility testing.

## Reproducibility and use

Load the catalog in backend code:

```python
from app.recommendations.synthetic_dataset import (
    load_synthetic_dataset,
    recommendation_candidates,
)

dataset = load_synthetic_dataset()
candidates = recommendation_candidates(dataset)
```

Pass a different integer seed to `load_synthetic_dataset(seed=...)` to produce another deterministic fixture set. The generator runs in memory and does not create local database rows or write generated profiles to disk.

Synthetic score and ranking tests verify implementation behavior only. They are not evidence of recommendation quality, accuracy, fairness, suitability for real users, or creator authorization. Do not use real creator photos or profile data without explicit authorization and an approved data-handling process.
