# Matching API

The local matching API uses FacialFeatureProfile schema 2.0 and the versioned experimental matching configuration. It does not accept or return identity vectors, attractiveness scores, or real creator records.

## Endpoints

### `GET /api/v1/recommendations/styles`

Returns the stable style keys (`natural`, `neutral`, `party`, `cute`) and active matching configuration version. Interface labels should be localized by the frontend; API keys remain language-independent.

### `GET /api/v1/recommendations/demo-candidates`

Returns the in-memory synthetic catalog summary and tutorial display records. Every item has `data_source="synthetic"` and `is_synthetic=true`. This endpoint does not expose creator facial profiles or analysis records.

### `POST /api/v1/recommendations/match`

Request body:

```json
{
  "analysis_id": "UUID",
  "selected_style": "natural"
}
```

The API looks up the analysis using the signed anonymous browser-session owner ID and reads the stored profile; it does not accept a client-supplied profile. Missing/expired sessions return `401`, and missing or differently owned records return `404`. Invalid style keys or stored profiles that cannot be adapted to schema 2.0 return `422`.

The successful response includes the selected style, schema/config versions, eligible count, feature-level score evidence, quality and coverage values, exclusions, reliability warnings, and up to five recommendations. Scores are in `[0,1]`; the overall score retains the configured 70/30 formula. Responses containing analysis-derived recommendation data use `Cache-Control: no-store`.

## Session boundary

Analysis and match endpoints require the existing signed `beautymatch_analysis_session` cookie. It is an anonymous browser-session isolation mechanism, not formal member authentication. The owner ID remains server-controlled and is never accepted in the request body. Synthetic style and demo-catalog metadata are public and contain no user profile data.
