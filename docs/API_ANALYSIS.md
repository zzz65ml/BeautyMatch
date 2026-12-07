# Facial Analysis API (Phase 2.1)

Base URL: `http://localhost:8000/api/v1`. OpenAPI: `http://localhost:8000/docs`.

All selfie endpoints require explicit consent. Request bodies are bounded before multipart parsing and may use an OS-managed spool during the request. Uploads are closed on success or error; raw images and landmark coordinates are not stored. Model assets are local developer downloads; uploaded photos are processed by the BeautyMatch backend and are not sent to model hosts or third-party analysis services. Analysis responses use `Cache-Control: no-store`.

## Endpoints

### `POST /analysis/validate`

`multipart/form-data`: `file` (JPG/JPEG/PNG/WebP), `consent=true`.

Runs decoding, image quality, face-count, pose, and geometry checks. Success returns oriented image metadata, blur/luminance indicators, clipped-pixel fraction, face count, landmark count, and stable warning keys. Invalid image or pose conditions return an error code with a localized frontend message.

### `POST /analysis/face`

`multipart/form-data`: `file`, `consent=true`.

Runs face and optional hair segmentation, then saves only the versioned profile. On success it creates a signed anonymous browser-session owner cookie and returns:

```json
{
  "id": "uuid",
  "created_at": "ISO-8601",
  "profile": {
    "schema_version": "2.0",
    "geometry": {},
    "proportions": {},
    "categories": {},
    "colors": {},
    "feature_availability": {},
    "makeup_color_recommendations": {}
  },
  "landmarks": ["478 response-only landmarks"],
  "landmarks_persisted": false
}
```

The schema shape above is illustrative, not model output. A successful response from the configured face model contains exactly 478 points. Coordinates are used by the current visualization and are not persisted.

### `GET /analysis/{id}`

Returns the owner's saved structured report without landmark coordinates. A schema 1.0 report is migrated to 2.0 during retrieval and persisted without raw images or landmarks. Requires the signed anonymous session cookie.

### `PATCH /analysis/{id}`

JSON body example:

```json
{
  "corrections": {
    "face_shape": "Oval",
    "left_eye_opening": "Average eye opening",
    "left_eyelid_type": "Double eyelid",
    "hair_color": "Dark brown",
    "skin_color_hex": "#B87978",
    "eye_color_hex": "#6B4938"
  }
}
```

Allowed keys: `face_shape`, `left_eye_opening`, `right_eye_opening`, `left_eyelid_type`, `right_eyelid_type`, `hair_color`, `skin_color_hex`, `eye_color_hex`. Category values use stable English enum strings independent of UI locale; HEX values must be valid six-digit colors. Effective profile data and feature provenance are updated. Skin/eye color corrections rerun dependent makeup suggestions.

### `DELETE /analysis/{id}`

Deletes the analysis profile and correction record for the current browser session. Success is `204 No Content`; a repeat lookup returns `404`. The original image is never part of the record and is already released after request processing.

## Error codes and statuses

| HTTP | Example codes | Meaning |
|---:|---|---|
| 400 | `empty_image`, `invalid_image`, `request_error` | Empty/corrupt upload or missing consent |
| 401 | `unauthorized` | No valid owner session for saved report |
| 404 | `not_found` | Record absent or belongs to another session |
| 413 | `image_too_large`, `image_dimensions_too_large` | Upload/dimensions exceed configured limits |
| 415 | `invalid_image_format` | Unsupported content, extension, or mismatch |
| 422 | `image_resolution_too_low`, `image_too_blurry`, `poor_lighting`, `no_face_detected`, `multiple_faces_detected`, `head_rotation_too_large`, `validation_error` | Image or request does not meet the analysis rules |
| 503 | `model_not_configured`, `model_invalid`, `model_initialization_failed`, `model_landmark_schema_mismatch`, `hair_model_invalid`, `hair_model_initialization_failed`, `hair_model_output_invalid` | A required configured model is unavailable or incompatible |

Error codes are stable API values; user-visible English/Chinese messages live in the frontend locale dictionary.

## Session, CORS, and database

- The browser receives a signed `HttpOnly`, `SameSite=Lax` cookie. It identifies an anonymous demo session, not a member account. APIs compare the session owner on every read, correction, and deletion. This is not a substitute for formal authentication.
- `SESSION_SECRET` is required when `APP_ENV=production`; local development generates an ephemeral secret if none is configured. The production cookie is HTTPS-only.
- CORS allows `FRONTEND_ORIGINS` (default localhost ports 3000/127.0.0.1:3000) with credentials.
- Default database is `sqlite:///./beautymatch.sqlite3`; `DATABASE_URL` can select PostgreSQL. SQLAlchemy creates the analysis table; there is no account table or migration framework in this phase.
- Model variables: `FACE_LANDMARKER_MODEL_PATH`, optional `HAIR_SEGMENTER_MODEL_PATH`. Configure `SESSION_SECRET`, `APP_ENV`, `FRONTEND_ORIGINS`, `MAX_UPLOAD_BYTES`, and `DATABASE_URL` via environment/ignored `.env`.
- Application code does not log request bodies, image bytes, pixel arrays, or profiles.

Session ownership, data retention, and deployment settings require further review before shared/production use.
