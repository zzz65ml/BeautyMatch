export type Locale = "en" | "zh";

export interface Measurement {
  value: number | null;
  unit: string;
  confidence: number | null;
  missing_reason: string | null;
  source: "automatic" | "rule_estimate" | "manual" | "unavailable";
}

export interface FeatureAvailability {
  status: "available" | "estimated" | "unavailable";
  source: "automatic" | "rule_estimate" | "manual" | "missing";
  quality: number | null;
  unit: string | null;
  valid_range: number[] | null;
  normalization: string;
  missing_value_handling: string;
  missing_reason: string | null;
}
export interface ImageQuality {
  width: number;
  height: number;
  format: string;
  blur_score: number;
  mean_luminance: number;
  clipped_pixel_fraction: number;
  quality: "acceptable" | "low";
  warnings: string[];
}

export interface ColorEstimate {
  status: "estimated" | "unknown" | "user_corrected";
  rgb: number[] | null;
  hex: string | null;
  lab: number[] | null;
  category: string;
  quality: number | null;
  source: "image_estimate" | "manual" | "unavailable";
  reliability: "low" | "moderate" | "usable" | "not_assessed";
  note: string | null;
}

export interface Landmark {
  index: number;
  x: number;
  y: number;
  z: number;
  pixel_x: number;
  pixel_y: number;
}

export interface AnalysisProfile {
  schema_version: string;
  analysis_model: string;
  analyzed_at: string;
  image_quality: ImageQuality;
  geometry: Record<string, Measurement>;
  proportions: Record<string, Measurement>;
  categories: {
    face_shape: string;
    chin_geometry: string;
    left_eye_shape: string;
    right_eye_shape: string;
    left_eye_opening: string;
    right_eye_opening: string;
    left_eyelid_type: string;
    right_eyelid_type: string;
  };
  colors: {
    skin: ColorEstimate;
    eyes: ColorEstimate;
    hair: ColorEstimate;
  };
  makeup_color_recommendations: {
    style_key: "default" | "natural" | "neutral" | "party" | "cute";
    lipstick: MakeupColorSuggestion[];
    blush: MakeupColorSuggestion[];
    eyeshadow: MakeupColorSuggestion[];
  };
  missing_features: string[];
  warnings: string[];
  limitations: string[];
  user_corrected_features: Record<string, string>;
  feature_availability: Record<string, FeatureAvailability>;
}

export interface MakeupColorSuggestion {
  name: string;
  name_zh: string;
  hex: string;
  reason: string;
  reason_zh: string;
  relevant_features: string[];
}

export interface AnalysisResult {
  id: string;
  created_at: string;
  profile: AnalysisProfile;
  landmarks: Landmark[];
  landmarks_persisted: false;
}

export interface ImageValidationResult {
  valid: boolean;
  image_quality: ImageQuality;
  face_count: number;
  detected_landmark_count: number;
  warnings: string[];
}

export type MakeupStyle = "natural" | "neutral" | "party" | "cute";

export interface MatchedFeature {
  identifier: string;
  similarity: number;
  effective_quality: number;
  user_source: string;
  candidate_source: string;
}

export interface RecommendationReason {
  code: string;
  feature_ids: string[];
}

export interface MakeupRecommendation {
  creator_id: string;
  tutorial_id: string;
  creator_display_name: string;
  tutorial_title: string;
  makeup_style: MakeupStyle;
  makeup_style_tags: MakeupStyle[];
  facial_feature_similarity: number;
  makeup_style_similarity: number;
  overall_matching_score: number;
  feature_coverage: number;
  quality_weighted_coverage: number;
  feature_matches: MatchedFeature[];
  matched_features: string[];
  explanation: RecommendationReason[];
  reliability_warnings: string[];
  data_source: "synthetic";
  is_synthetic: true;
}

export interface RecommendationMatchResult {
  analysis_id: string;
  profile_schema_version: "2.0";
  selected_style: MakeupStyle;
  config_version: string;
  eligible_candidate_count: number;
  recommendations: MakeupRecommendation[];
}

export interface AnalysisApiError {
  error?: {
    code?: string;
    message?: string;
  };
}

export const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000/api/v1";
