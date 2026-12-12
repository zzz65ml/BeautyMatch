"""Bounded metadata lookup; never imports or classifies returned videos."""
from dataclasses import asdict
import json
from pathlib import Path
from dotenv import load_dotenv
from app.catalog.youtube import YouTubeDataAPI, YouTubeProviderError

QUERIES = (
    "Breena Yuen easy no makeup makeup look",
    "Haley Kim clean girl makeup no foundation",
    "Jessica Vu everyday baddie makeup",
    "SACHEU it girl everyday makeup",
    "ambi updated everyday makeup cool tone edition",
    "Jessica Vu everyday cool tone makeup",
    "YEONWOO mood makeup",
    "Glow Up everyday Asian girl makeup kitten",
    "sofia coronado bambi eyes makeup tutorial",
    "Darcie Baby sweetheart makeup tutorial",
    "Darcie Baby soft rose makeup GRWM",
    "round face contour tutorial",
    "hooded eyelid eyeliner tutorial",
    "monolid makeup tutorial",
    "thin lips makeup tutorial",
)


def main():
    root = Path(__file__).resolve().parents[2]
    destination = root / "data_collection/raw/taxonomy_candidates.json"
    if destination.exists() and any(item.get("videos") for item in json.loads(destination.read_text(encoding="utf-8"))):
        raise SystemExit("Existing lookup preserved; review it before repeating API calls.")
    load_dotenv(root / "backend/.env")
    api = YouTubeDataAPI(daily_search_limit=len(QUERIES))
    results = []
    try:
        for query in QUERIES:
            try:
                videos = api.search_videos(query, max_results=2 if query in QUERIES[:11] else 1)
                results.append({"query": query, "videos": [asdict(video) for video in videos]})
                print(f"Lookup {len(results)}/{len(QUERIES)}: {len(videos)} metadata candidates", flush=True)
            except YouTubeProviderError as exc:
                results.append({"query": query, "error_type": type(exc).__name__, "videos": []})
                print(f"Lookup unavailable: {type(exc).__name__}", flush=True)
                break
    finally:
        api.close()
        destination.write_text(json.dumps(results, default=str, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
