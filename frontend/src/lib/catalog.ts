import type { MakeupStyle } from "@/lib/analysis";

export interface CatalogPage<T> {
  total: number;
  limit: number;
  offset: number;
  items: T[];
}

export interface CreatorRecord {
  id: string;
  display_name: string;
  bio: string | null;
  locale: string;
  public_url: string | null;
  data_source: "creator_submitted" | "editorial" | "youtube_data_api";
}

export interface TutorialRecord {
  id: string;
  creator_id: string;
  creator_display_name: string;
  provider: "youtube" | "manual";
  provider_video_id: string | null;
  title: string;
  description: string | null;
  locale: string;
  canonical_url: string;
  makeup_style_tags: MakeupStyle[];
  data_source: "creator_submitted" | "editorial" | "youtube_data_api";
  verified_at: string | null;
  provider_metadata_fetched_at: string | null;
}

export interface ReferencePriceRecord {
  amount: string;
  currency: "AUD" | "CAD" | "CNY" | "EUR" | "GBP" | "HKD" | "JPY" | "KRW" | "SGD" | "USD";
  source_name: string;
  source_url: string;
  observed_at: string;
}

export interface ProductAlternativeRecord {
  id: string;
  brand: string;
  name: string;
  rationale: string;
  source_url: string;
}

export interface ShoppingLinkRecord {
  merchant: string;
  url: string;
  region: string;
  last_checked_at: string | null;
}

export interface ProductRecord {
  id: string;
  brand: string;
  name: string;
  category: "lipstick" | "blush" | "eyeshadow" | "foundation" | "other";
  shade: string | null;
  locale: string;
  tags: string[];
  data_source: "creator_submitted" | "editorial" | "youtube_data_api";
  source_url: string | null;
  shopping_links: ShoppingLinkRecord[];
  reference_prices: ReferencePriceRecord[];
  alternatives: ProductAlternativeRecord[];
}

export interface SyntheticDemoTutorial {
  tutorial_id: string;
  creator_id: string;
  creator_display_name: string;
  title: string;
  makeup_style_tags: MakeupStyle[];
  data_source: "synthetic";
  is_synthetic: true;
}

export interface SyntheticDemoCatalog {
  dataset_version: string;
  data_source: "synthetic";
  creator_count: number;
  tutorial_count: number;
  tutorials: SyntheticDemoTutorial[];
}
