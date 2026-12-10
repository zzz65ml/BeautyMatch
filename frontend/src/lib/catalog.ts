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
  category:
    | "lipstick"
    | "lip_gloss"
    | "blush"
    | "eyeshadow"
    | "foundation"
    | "concealer"
    | "eyeliner"
    | "mascara"
    | "contour"
    | "highlighter"
    | "eyebrow"
    | "setting_powder"
    | "other";
  shade: string | null;
  locale: string;
  tags: string[];
  data_source: "creator_submitted" | "editorial" | "synthetic";
  source_url: string | null;
  feature_profile: CosmeticProductFeatureProfile | null;
  shopping_links: ShoppingLinkRecord[];
  reference_prices: ReferencePriceRecord[];
  alternatives: ProductAlternativeRecord[];
}

export type CosmeticFinish =
  | "matte"
  | "satin"
  | "glossy"
  | "shimmer"
  | "metallic"
  | "natural"
  | "dewy";
export type CosmeticTexture = "cream" | "liquid" | "powder" | "gel" | "stick" | "balm";
export type CosmeticStyle = MakeupStyle;
export type CosmeticColorFamily =
  | "red"
  | "pink"
  | "coral"
  | "peach"
  | "orange"
  | "brown"
  | "nude"
  | "mauve"
  | "purple"
  | "berry"
  | "rose"
  | "bronze"
  | "gold"
  | "champagne"
  | "neutral"
  | "unknown";

export interface CosmeticColorFeature {
  source:
    | "manufacturer_provided"
    | "source_derived_approximate"
    | "manual_estimate"
    | "synthetic"
    | "unknown";
  hex: string | null;
  rgb: [number, number, number] | null;
  lab: [number, number, number] | null;
  color_family: CosmeticColorFamily;
  source_url: string | null;
}

export interface ProductFeatureAvailability {
  status: "available" | "unknown" | "not_applicable" | "proposed_rule";
  source:
    | "manufacturer_provided"
    | "official_source"
    | "creator_submitted"
    | "editorial"
    | "manual_estimate"
    | "proposed_rule"
    | "synthetic"
    | "unknown"
    | "not_applicable";
  source_url: string | null;
  verified_at: string | null;
}

export interface CosmeticProductFeatureProfile {
  schema_version: "1.0";
  shade_code: string | null;
  representative_color: CosmeticColorFeature;
  finish_tags: CosmeticFinish[];
  texture_tags: CosmeticTexture[];
  makeup_style_tags: CosmeticStyle[];
  compatibility_attributes: {
    documented_color_families: CosmeticColorFamily[];
    documented_facial_feature_claims: {
      feature_id: string;
      values: string[];
      rationale: string;
      source_url: string;
    }[];
    proposed_rules: {
      rule_id: string;
      feature_ids: string[];
      description: string;
      status: "experimental";
    }[];
  };
  feature_availability: Record<string, ProductFeatureAvailability>;
  verification_status: "unverified" | "source_verified" | "reviewed";
  last_verified_at: string | null;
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
