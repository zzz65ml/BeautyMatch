"use client";

import { ChangeEvent, useEffect, useState } from "react";
import Link from "next/link";
import {
  API_BASE_URL,
  AnalysisApiError,
  AnalysisResult,
  ColorEstimate,
  ImageValidationResult,
  Locale,
  MakeupStyle,
  MakeupRecommendation,
  Measurement,
  RecommendationMatchResult,
} from "@/lib/analysis";

const text = {
  en: {
    brand: "BeautyMatch",
    back: "Home",
    language: "中文",
    title: "Your makeup feature report",
    subtitle:
      "A real MediaPipe model estimates visible makeup-relevant features. Your original image is processed temporarily and is not saved.",
    consent:
      "I consent to processing this selfie to generate a facial feature report. I understand the original image is not retained, while the structured report is saved to this browser session until I delete it.",
    upload: "Choose a selfie",
    supported: "JPG, JPEG, PNG, or WebP · at least 256 × 256 px · up to 10 MB",
    validate: "Validate photo",
    analyze: "Start facial analysis",
    validating: "Checking photo…",
    analyzing: "Analyzing with MediaPipe…",
    preview: "Photo preview",
    remove: "Remove photo",
    validationOk: "Photo passed validation. You can start the analysis.",
    retry: "Choose a different photo and try again.",
    consentNeeded: "Consent is required before processing your selfie.",
    report: "Analysis report",
    landmarkTitle: "Detected face landmarks",
    landmarkCount: "478 points detected by the configured MediaPipe model",
    resolutionLabel: "Resolution",
    blurScore: "Blur score",
    luminance: "Luminance",
    detectedFaces: "Detected faces",
    savedNote:
      "Only the structured report is saved. Landmark coordinates are returned for this view only and are not persisted.",
    face: "Face",
    eyes: "Eyes",
    nose: "Nose",
    lips: "Lips",
    proportions: "Facial proportions",
    overview: "Your analysis at a glance",
    landmarkVisualization: "Face map",
    facialFeatures: "Face shape and features",
    noseLips: "Nose and lip features",
    proportionDiagram: "Facial proportion guide",
    manualCorrection: "Review and correct your results",
    technicalDetails: "Advanced technical details",
    rawValue: "Stored value",
    availabilityTitle: "Feature availability and provenance",
    featureStatus: "Availability",
    featureSource: "Source",
    qualityIndicator: "Quality indicator",
    validRange: "Schema range",
    availableStatus: "Available",
    estimatedStatus: "Estimated",
    unavailableStatus: "Unavailable",
    landmarkSource: "Landmark-derived",
    ruleSource: "Rule estimate",
    manualSource: "Manual correction",
    missingSource: "Missing",
    trueFaceThird: "True upper-face proportion",
    eyeShapeFeature: "Complete eye shape",
    faceShapeFeature: "Face shape",
    chinFeature: "Chin geometry",
    skinFeature: "Skin image color",
    irisFeature: "Iris image color",
    hairFeature: "Hair color",
    imageQualityTitle: "Image quality measurements",
    clippedPixels: "Clipped-pixel fraction",
    imageFormat: "Image format",
    analysisLimitations: "What this analysis can and cannot tell you",
    eyeOpening: "Eye opening estimate",
    chinGeometry: "Chin outline estimate",
    eyeShapeCaveat: "Eye opening is not a full eye-shape classification. Eyelid type is user-confirmed.",
    noseLipsExplanation:
      "Nose and lip proportions are measured from landmarks, but are not converted into size judgments or appearance scores.",
    lowReliability: "Low",
    moderateReliability: "Moderate",
    usableReliability: "Usable",
    unavailableSource: "Unavailable",
    autoSource: "Photo estimate",
    eyelidType: "Eyelid type (your confirmation)",
    leftEyelid: "Left eyelid",
    rightEyelid: "Right eyelid",
    proportionEstimate: "Estimated from face-mesh landmarks; the natural hairline is not detected.",
    upperFace: "Upper section estimate",
    middleFace: "Middle section",
    lowerFace: "Lower section",
    proportionUnavailable: "Not available",
    imageEstimate: "Photo estimate",
    manualEstimate: "Your correction",
    notAssessed: "Not assessed",
    reliability: "Sample quality indicator",
    recommendationNote:
      "Rule-based makeup ideas from available photo features, not a scientific color diagnosis. Personal preference comes first.",
    featureExplanation:
      "These labels are visual estimates for makeup inspiration. They are not medical or identity classifications.",
    colorCaveat:
      "Photo colors are affected by lighting, white balance, makeup, filters, and reflections; they may not match your natural colors.",
    colors: "Estimated image colors",
    makeup: "Makeup color ideas",
    lipstick: "Lip color",
    blush: "Blush",
    eyeshadow: "Eyeshadow",
    skin: "Skin image sample",
    eye: "Iris image sample",
    hair: "Hair color",
    unknown: "Unknown",
    confidence: "Rule/quality confidence",
    missing: "Unavailable or uncertain features",
    warnings: "Warnings",
    limitations: "Limitations",
    corrections: "Correct a result",
    faceShape: "Face shape",
    leftEyeShape: "Left eye opening",
    rightEyeShape: "Right eye opening",
    hairColor: "Hair color (manual)",
    skinHex: "Skin sample HEX (manual)",
    eyeHex: "Eye sample HEX (manual)",
    saveCorrections: "Save corrections",
    saving: "Saving…",
    delete: "Delete saved report",
    deleting: "Deleting…",
    deleted: "Saved report deleted.",
    privacy: "Privacy",
    privacyNote:
      "Photos are processed by the BeautyMatch service and are not sent to third-party analysis services. No identity matching, attractiveness scoring, or seasonal color typing is performed. Color estimates vary with lighting and camera processing.",
    noFace: "No face was detected. Use a clear, front-facing selfie.",
    multipleFaces: "More than one face was found. Upload a photo with only you in frame.",
    blurry: "The image appears blurry. Retake it in focus.",
    lighting: "Lighting is too dark, bright, or uneven. Use even indirect light.",
    format: "Choose a genuine JPG, PNG, or WebP image.",
    size: "Image is too large. Maximum size is 10 MB.",
    resolution: "Image resolution is too low. Use at least 256 × 256 pixels.",
    rotation: "Face the camera directly and keep your head upright.",
    model: "The face analysis model is not configured. Follow the backend model setup instructions.",
    hairModel: "The configured hair segmentation model could not run. You can still select hair color manually.",
    generic: "The request could not be completed. Check the backend connection and try again.",
    unknownShape: "Unknown",
    uncertain: "Uncertain",
    oval: "Oval",
    round: "Round",
    square: "Square",
    heart: "Heart",
    oblong: "Oblong",
    narrow: "Narrow eye opening",
    average: "Average eye opening",
    roundEye: "Round eye opening",
    black: "Black",
    darkBrown: "Dark brown",
    brown: "Brown",
    lightBrown: "Light brown",
    blonde: "Blonde",
    red: "Red",
    gray: "Gray",
    white: "White",
    other: "Other",
    monolid: "Monolid",
    doubleEyelid: "Double eyelid",
    hooded: "Hooded",
    innerDouble: "Inner double eyelid",
    unconfirmed: "Not confirmed",
    narrowChin: "Narrow chin",
    broadChin: "Broad chin",
    averageChin: "Rounded / average chin",
    lowLightness: "Lower image lightness",
    midLightness: "Mid-range image lightness",
    highLightness: "Higher image lightness",
    grayEye: "Gray",
    hazelEye: "Hazel",
    greenEye: "Green",
    blueEye: "Blue",
    brownEye: "Brown",
    unknownDetails: "Some details could not be estimated from this photo.",
    manualColorWarning: "A manually selected color has no image-based reliability score.",
    unavailableHair: "Automatic hair color is unavailable. You can select a color below.",
    warningOcclusion: "The model does not report landmark visibility, so occlusion may go unnoticed.",
    warningColor: "Photo lighting and camera processing affect color estimates.",
    warningThirds: "The face mesh does not locate the natural hairline; facial-third values are estimates.",
    warningHair: "Hair segmentation did not yield enough usable pixels; select hair color manually.",
    limitColor: "Photo colors are not intrinsic skin tone, undertone, or professional color analysis.",
    limitHeuristics: "Face and feature categories use unvalidated visual rules and may be uncertain.",
    limitVisibility: "The model does not provide per-point visibility; occlusion cannot be reliably ruled out.",
    limitHair: "Hair color depends on a local segmentation mask and can be affected by dye, lighting, and mask errors.",
    limitIdentity: "No identity recognition, attractiveness scoring, seasonal color typing, or virtual color draping is performed.",
    saveSuccess: "Your corrections were saved.",
    applyConsent: "Consent first, then validate the selected photo.",
    demoPrivacy:
      "This local proof of concept uses an anonymous signed browser session, not a member account. Do not use shared or production data.",
    matching: "Personalized tutorial matching",
    matchingDescription:
      "Choose a makeup style to compare this saved feature profile with local tutorial examples.",
    chooseStyle: "Choose a makeup style",
    naturalStyle: "Natural",
    neutralStyle: "Neutral",
    partyStyle: "Party",
    cuteStyle: "Cute",
    findRecommendations: "Find matching tutorials",
    findingRecommendations: "Finding tutorials…",
    matchingScore: "Overall match",
    facialSimilarity: "Facial-feature similarity",
    styleSimilarity: "Style compatibility",
    featureCoverage: "Feature coverage",
    qualityCoverage: "Quality-weighted coverage",
    eligibleTutorials: "Eligible tutorials",
    matchReasons: "Why it may fit",
    reliabilityNotes: "Important notes",
    syntheticBadge: "Synthetic demo",
    syntheticDisclaimer:
      "These are generated prototype records, not real creators or tutorials. The experimental scores are not validated measures of suitability.",
    noRecommendations:
      "No tutorial met the current feature-quality and coverage requirements. Review your corrections or try another style.",
    recommendationSessionExpired:
      "This browser session cannot access the saved analysis. Run the analysis again in this browser.",
    recommendationAnalysisMissing:
      "The saved analysis is unavailable. Run the analysis again before matching.",
    scoreExplanation:
      "Experimental formula: 70% facial-feature similarity + 30% style compatibility. This is not a validated measure of beauty or recommendation quality.",
    tutorialLabel: "Tutorial",
    creatorLabel: "Creator",
    syntheticCreator: "Synthetic Creator",
    reasonFace: "Some measured face proportions are similar.",
    reasonEyes: "Some measured eye proportions are compatible.",
    reasonProportions: "Some relative facial feature positions are similar.",
    reasonSkin: "The sampled image colors are similar; lighting can change them.",
    reasonLips: "Some measured lip proportions are similar.",
    reasonNose: "Some measured nose proportions are similar.",
    reasonIris: "The sampled iris image colors are similar; lighting can change them.",
    reasonHair: "The estimated hair colors are similar; this estimate can be unreliable.",
    reasonHairUnavailable: "Hair color was not compared because a reliable estimate was unavailable.",
    reasonStyleExact: "The tutorial is tagged with the selected style.",
    reasonStyleCompatible: "The tutorial has a compatible style tag.",
    reasonStyleIncompatible: "The tutorial is tagged with an incompatible style.",
    matchingWarningEstimated: "Some rule-estimated features contributed to this score.",
    matchingWarningManual: "Some manually corrected or confirmed features contributed to this score.",
    matchingWarningStyle: "The tutorial style does not match the selected style.",
  },
  zh: {
    brand: "BeautyMatch",
    back: "返回首页",
    language: "English",
    title: "你的面部特征分析报告",
    subtitle:
      "使用真实 MediaPipe 模型估计与妆容相关的可见特征。原始图片仅临时处理，不会保存。",
    consent:
      "我同意处理这张自拍以生成面部特征报告。我了解原始图片不会保留，结构化报告将保存在此浏览器会话中，直至我删除。",
    upload: "选择自拍",
    supported: "JPG、JPEG、PNG 或 WebP · 至少 256 × 256 像素 · 最大 10 MB",
    validate: "验证图片",
    analyze: "开始面部分析",
    validating: "正在检查图片…",
    analyzing: "MediaPipe 正在分析…",
    preview: "图片预览",
    remove: "移除图片",
    validationOk: "图片验证通过，可以开始分析。",
    retry: "请选择其他图片后重试。",
    consentNeeded: "处理自拍前必须先同意相关说明。",
    report: "分析报告",
    landmarkTitle: "检测到的面部关键点",
    landmarkCount: "已由配置的 MediaPipe 模型检测到 478 个关键点",
    resolutionLabel: "分辨率",
    blurScore: "清晰度指标",
    luminance: "亮度",
    detectedFaces: "检测到的人脸",
    savedNote: "仅保存结构化报告。关键点坐标仅用于本次页面展示，不会写入数据库。",
    face: "脸部",
    eyes: "眼睛",
    nose: "鼻部",
    lips: "嘴唇",
    proportions: "面部比例",
    overview: "分析结果一览",
    landmarkVisualization: "面部特征图",
    facialFeatures: "脸型与面部特征",
    noseLips: "鼻部与唇部特征",
    proportionDiagram: "面部比例示意",
    manualCorrection: "检查并修正结果",
    technicalDetails: "高级技术数据",
    rawValue: "结构化原值",
    availabilityTitle: "特征可用性与来源",
    featureStatus: "可用状态",
    featureSource: "数据来源",
    qualityIndicator: "质量指标",
    validRange: "Schema 允许范围",
    availableStatus: "可用",
    estimatedStatus: "估计值",
    unavailableStatus: "不可用",
    landmarkSource: "关键点测量",
    ruleSource: "规则估计",
    manualSource: "手动修正",
    missingSource: "缺失",
    trueFaceThird: "真实上庭比例",
    eyeShapeFeature: "完整眼型",
    faceShapeFeature: "脸型",
    chinFeature: "下巴几何特征",
    skinFeature: "肤色图像采样",
    irisFeature: "虹膜图像采样",
    hairFeature: "发色",
    imageQualityTitle: "图像质量测量",
    clippedPixels: "过曝 / 欠曝像素比例",
    imageFormat: "图像格式",
    analysisLimitations: "分析能力与限制",
    eyeOpening: "眼睛开合度估计",
    chinGeometry: "下巴轮廓估计",
    eyeShapeCaveat: "眼睛开合度不等于完整眼型分类；眼睑类型由用户确认。",
    noseLipsExplanation:
      "系统会根据关键点测量鼻部和唇部比例，但不会将其转化为大小评判或颜值评分。",
    lowReliability: "较低",
    moderateReliability: "中等",
    usableReliability: "可用",
    unavailableSource: "不可用",
    autoSource: "照片估计",
    eyelidType: "眼睑类型（请你确认）",
    leftEyelid: "左眼眼睑",
    rightEyelid: "右眼眼睑",
    proportionEstimate: "根据面部网格关键点估计；模型无法可靠定位自然发际线。",
    upperFace: "上部估计",
    middleFace: "中部",
    lowerFace: "下部",
    proportionUnavailable: "暂不可用",
    imageEstimate: "照片估计",
    manualEstimate: "你已修正",
    notAssessed: "未评估",
    reliability: "采样质量指标",
    recommendationNote:
      "配色灵感由可用的照片特征和经验规则生成，并非科学诊断；请以个人喜好为准。",
    featureExplanation:
      "这些分类仅为美妆参考的视觉估计，不属于医疗或身份分类。",
    colorCaveat:
      "照片颜色会受光线、白平衡、妆容、滤镜和反光影响，可能与自然肤色不同。",
    colors: "估计的图像颜色",
    makeup: "美妆配色建议",
    lipstick: "唇妆",
    blush: "腮红",
    eyeshadow: "眼影",
    skin: "肤色图像采样",
    eye: "虹膜图像采样",
    hair: "发色",
    unknown: "未知",
    confidence: "规则/图像质量置信度",
    missing: "不可用或不确定的特征",
    warnings: "提示",
    limitations: "分析限制",
    corrections: "修正分析结果",
    faceShape: "脸型",
    leftEyeShape: "左眼开合度",
    rightEyeShape: "右眼开合度",
    hairColor: "发色（手动选择）",
    skinHex: "肤色采样 HEX（手动）",
    eyeHex: "眼部采样 HEX（手动）",
    saveCorrections: "保存修正",
    saving: "正在保存…",
    delete: "删除已保存报告",
    deleting: "正在删除…",
    deleted: "已删除保存的报告。",
    privacy: "隐私说明",
    privacyNote:
      "照片由 BeautyMatch 服务处理，不会发送给第三方分析服务。不进行身份匹配、颜值评分或季节型色彩分类。颜色估计会受光线和相机处理影响。",
    noFace: "未检测到人脸。请使用清晰、正对镜头的自拍。",
    multipleFaces: "检测到多张人脸。请上传仅包含你本人的照片。",
    blurry: "图片可能模糊，请重新拍摄清晰对焦的自拍。",
    lighting: "光线太暗、太亮或不均匀，请使用柔和均匀的间接光。",
    format: "请选择真实有效的 JPG、PNG 或 WebP 图片。",
    size: "图片过大，最大支持 10 MB。",
    resolution: "图片分辨率过低，至少需要 256 × 256 像素。",
    rotation: "请正对镜头并保持头部端正。",
    model: "尚未配置面部分析模型，请按后端模型配置说明操作。",
    hairModel: "头发分割模型运行失败，你仍可手动选择发色。",
    generic: "请求失败。请检查后端连接后重试。",
    unknownShape: "未知",
    uncertain: "不确定",
    oval: "椭圆形",
    round: "圆形",
    square: "方形",
    heart: "心形",
    oblong: "长形",
    narrow: "眼睛开合较窄",
    average: "眼睛开合一般",
    roundEye: "眼睛开合较圆",
    black: "黑色",
    darkBrown: "深棕色",
    brown: "棕色",
    lightBrown: "浅棕色",
    blonde: "金色",
    red: "红色",
    gray: "灰色",
    white: "白色",
    other: "其他",
    monolid: "单眼皮",
    doubleEyelid: "双眼皮",
    hooded: "内双 / 眼睑遮盖",
    innerDouble: "内双眼皮",
    unconfirmed: "未确认",
    narrowChin: "下巴较窄",
    broadChin: "下巴较宽",
    averageChin: "圆润 / 一般下巴",
    lowLightness: "照片亮度偏低",
    midLightness: "照片亮度中等",
    highLightness: "照片亮度偏高",
    grayEye: "灰色",
    hazelEye: "榛色",
    greenEye: "绿色",
    blueEye: "蓝色",
    brownEye: "棕色",
    unknownDetails: "这张照片中的部分特征无法可靠估计。",
    manualColorWarning: "手动选择的颜色没有基于图像计算的可靠性分数。",
    unavailableHair: "暂无法自动估计发色，你可以在下方手动选择。",
    warningOcclusion: "模型不提供关键点可见度信息，因此可能无法发现遮挡。",
    warningColor: "照片光线和相机处理会影响颜色估计。",
    warningThirds: "面部网格无法定位自然发际线，因此三庭比例仅为估计值。",
    warningHair: "头发分割区域没有足够可用像素，请手动选择发色。",
    limitColor: "照片颜色不等同于真实肤色、肤色底调或专业色彩分析。",
    limitHeuristics: "脸型和面部特征分类使用未经验证的视觉规则，结果可能不确定。",
    limitVisibility: "模型不提供单个关键点可见度，无法可靠排除遮挡。",
    limitHair: "发色估计依赖本地分割结果，染发、光线和分割误差都会影响结果。",
    limitIdentity: "系统不进行身份识别、颜值评分、季节型色彩分类或虚拟试色。",
    saveSuccess: "已保存你的修正。",
    applyConsent: "请先同意处理说明，再验证所选照片。",
    demoPrivacy:
      "此本地概念验证使用签名匿名浏览器会话，而非会员账户。请勿用于共享或生产数据。",
    matching: "个性化妆容教程匹配",
    matchingDescription:
      "选择妆容风格，将已保存的特征档案与本地教程示例进行比较。",
    chooseStyle: "选择妆容风格",
    naturalStyle: "自然",
    neutralStyle: "中性",
    partyStyle: "派对",
    cuteStyle: "可爱",
    findRecommendations: "查找匹配教程",
    findingRecommendations: "正在查找教程…",
    matchingScore: "综合匹配度",
    facialSimilarity: "面部特征相似度",
    styleSimilarity: "风格兼容度",
    featureCoverage: "特征覆盖度",
    qualityCoverage: "质量加权覆盖度",
    eligibleTutorials: "符合条件的教程",
    matchReasons: "可能适合的原因",
    reliabilityNotes: "重要提示",
    syntheticBadge: "合成示例",
    syntheticDisclaimer:
      "以下为生成的原型数据，并非真实博主或教程。实验性分数尚未验证其实际适用性。",
    noRecommendations:
      "没有教程满足当前特征质量和覆盖要求。请检查修正结果，或尝试其他风格。",
    recommendationSessionExpired:
      "此浏览器会话无法访问已保存的分析，请在当前浏览器中重新分析。",
    recommendationAnalysisMissing: "已保存的分析不可用，请重新分析后再进行匹配。",
    scoreExplanation:
      "实验性公式：面部特征相似度占 70%，妆容风格兼容度占 30%。这不是颜值或推荐质量的验证指标。",
    tutorialLabel: "教程",
    creatorLabel: "创作者",
    syntheticCreator: "合成创作者",
    reasonFace: "部分面部几何比例相似。",
    reasonEyes: "部分眼部测量比例兼容。",
    reasonProportions: "部分面部特征相对位置相似。",
    reasonSkin: "照片采样颜色相似；光线可能改变结果。",
    reasonLips: "部分唇部测量比例相似。",
    reasonNose: "部分鼻部测量比例相似。",
    reasonIris: "虹膜照片采样颜色相似；光线可能改变结果。",
    reasonHair: "估计发色相似；该估计可能不可靠。",
    reasonHairUnavailable: "缺少可靠发色估计，因此未比较发色。",
    reasonStyleExact: "教程标记了所选妆容风格。",
    reasonStyleCompatible: "教程标记了兼容的妆容风格。",
    reasonStyleIncompatible: "教程标记的风格与所选风格不兼容。",
    matchingWarningEstimated: "部分规则估计特征参与了本次计算。",
    matchingWarningManual: "部分手动修正或确认的特征参与了本次计算。",
    matchingWarningStyle: "教程风格与所选风格不匹配。",
  },
} satisfies Record<Locale, Record<string, string>>;

const geometryGroups = {
  face: ["face_length_width_ratio", "jaw_width_ratio", "cheekbone_width_ratio", "chin_width_ratio"],
  eyes: [
    "left_eye_aspect_ratio",
    "right_eye_aspect_ratio",
    "eye_width_face_ratio",
    "left_eye_width_face_ratio",
    "right_eye_width_face_ratio",
    "left_eye_height_face_ratio",
    "right_eye_height_face_ratio",
    "eye_spacing_ratio",
    "eye_corner_angle_degrees",
  ],
  nose: ["nose_width_ratio", "nose_length_ratio", "nose_offset_ratio"],
  lips: ["lip_width_ratio", "upper_lip_thickness", "lower_lip_thickness", "lip_thickness_ratio"],
};

const makeupStyles: MakeupStyle[] = ["natural", "neutral", "party", "cute"];
const styleLabelKeys: Record<MakeupStyle, keyof typeof text.en> = {
  natural: "naturalStyle",
  neutral: "neutralStyle",
  party: "partyStyle",
  cute: "cuteStyle",
};
const recommendationReasonKeys: Record<string, keyof typeof text.en> = {
  similar_face_proportions: "reasonFace",
  compatible_eye_geometry: "reasonEyes",
  similar_facial_proportions: "reasonProportions",
  similar_skin_color_sample: "reasonSkin",
  similar_lip_geometry: "reasonLips",
  similar_nose_proportions: "reasonNose",
  similar_iris_color_sample: "reasonIris",
  similar_hair_color_estimate: "reasonHair",
  hair_color_excluded_unavailable: "reasonHairUnavailable",
  selected_makeup_style_exact: "reasonStyleExact",
  selected_makeup_style_compatible: "reasonStyleCompatible",
  selected_makeup_style_incompatible: "reasonStyleIncompatible",
};

const geometryGroupTitles: Record<string, Record<Locale, string>> = {
  face: { en: "Face", zh: "脸部" },
  eyes: { en: "Eyes", zh: "眼睛" },
  nose: { en: "Nose", zh: "鼻部" },
  lips: { en: "Lips", zh: "嘴唇" },
};

const measurementNames: Record<string, Record<Locale, string>> = {
  face_length_width_ratio: { en: "Face length / width", zh: "脸长 / 脸宽" },
  jaw_width_ratio: { en: "Jaw width / face width", zh: "下颌宽 / 脸宽" },
  cheekbone_width_ratio: { en: "Cheekbone width / face width", zh: "颧骨宽 / 脸宽" },
  chin_width_ratio: { en: "Chin width / face width", zh: "下巴宽 / 脸宽" },
  left_eye_aspect_ratio: { en: "Left eye aspect ratio", zh: "左眼长宽比" },
  right_eye_aspect_ratio: { en: "Right eye aspect ratio", zh: "右眼长宽比" },
  eye_width_face_ratio: { en: "Eye width / face width", zh: "眼宽 / 脸宽" },
  left_eye_width_face_ratio: { en: "Left eye width / face width", zh: "左眼宽 / 脸宽" },
  right_eye_width_face_ratio: { en: "Right eye width / face width", zh: "右眼宽 / 脸宽" },
  left_eye_height_face_ratio: { en: "Left eye height / face width", zh: "左眼高 / 脸宽" },
  right_eye_height_face_ratio: { en: "Right eye height / face width", zh: "右眼高 / 脸宽" },
  eye_spacing_ratio: { en: "Eye spacing / eye width", zh: "眼间距 / 眼宽" },
  eye_corner_angle_degrees: { en: "Eye-line roll", zh: "眼线倾角" },
  nose_width_ratio: { en: "Nose width / face width", zh: "鼻宽 / 脸宽" },
  nose_length_ratio: { en: "Nose length / face length", zh: "鼻长 / 脸长" },
  nose_offset_ratio: { en: "Nose offset / face width", zh: "鼻部偏移 / 脸宽" },
  lip_width_ratio: { en: "Lip width / face width", zh: "唇宽 / 脸宽" },
  upper_lip_thickness: { en: "Upper lip thickness", zh: "上唇厚度" },
  lower_lip_thickness: { en: "Lower lip thickness", zh: "下唇厚度" },
  lip_thickness_ratio: { en: "Upper / lower lip ratio", zh: "上唇 / 下唇比例" },
  upper_face_fraction: { en: "Upper face fraction", zh: "上庭比例" },
  middle_face_fraction: { en: "Middle face fraction", zh: "中庭比例" },
  lower_face_fraction: { en: "Lower face fraction", zh: "下庭比例" },
  left_eye_center_x: { en: "Left eye center position", zh: "左眼中心位置" },
  right_eye_center_x: { en: "Right eye center position", zh: "右眼中心位置" },
  nose_tip_y: { en: "Nose tip position", zh: "鼻尖相对位置" },
  mouth_center_y: { en: "Mouth center position", zh: "唇部相对位置" },
};

const backendErrorKeys: Record<string, string> = {
  no_face_detected: "noFace",
  multiple_faces_detected: "multipleFaces",
  image_too_blurry: "blurry",
  poor_lighting: "lighting",
  invalid_image: "format",
  invalid_image_format: "format",
  image_too_large: "size",
  image_dimensions_too_large: "size",
  image_resolution_too_low: "resolution",
  head_rotation_too_large: "rotation",
  model_not_configured: "model",
  model_invalid: "model",
  model_initialization_failed: "model",
  unauthorized: "recommendationSessionExpired",
  not_found: "recommendationAnalysisMissing",
  hair_model_invalid: "hairModel",
  hair_model_initialization_failed: "hairModel",
  hair_model_output_invalid: "hairModel",
};

async function requestApi<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...init,
      credentials: "include",
    });
  } catch {
    throw new Error("generic");
  }
  if (!response.ok) {
    const body = (await response.json().catch(() => ({}))) as AnalysisApiError;
    const code = body.error?.code ?? "generic";
    throw new Error(backendErrorKeys[code] ?? "generic");
  }
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
}

function measuredLabel(name: string, locale: Locale): string {
  return measurementNames[name]?.[locale] ?? (locale === "zh" ? "面部测量项目" : "Feature measurement");
}

function localizeCategory(value: string, locale: Locale): string {
  const dict = text[locale];
  const mapping: Record<string, string> = {
    Unknown: dict.unknown,
    Uncertain: dict.uncertain,
    Oval: dict.oval,
    Round: dict.round,
    Square: dict.square,
    Heart: dict.heart,
    Oblong: dict.oblong,
    "Narrow eye opening": dict.narrow,
    "Average eye opening": dict.average,
    "Round eye opening": dict.roundEye,
    Monolid: dict.monolid,
    "Double eyelid": dict.doubleEyelid,
    Hooded: dict.hooded,
    "Inner double eyelid": dict.innerDouble,
    Unconfirmed: dict.unconfirmed,
    "Narrow chin": dict.narrowChin,
    "Broad chin": dict.broadChin,
    "Rounded/average chin": dict.averageChin,
    Black: dict.black,
    "Dark brown": dict.darkBrown,
    Brown: dict.brown,
    "Light brown": dict.lightBrown,
    Blonde: dict.blonde,
    Red: dict.red,
    Gray: dict.gray,
    White: dict.white,
    Other: dict.other,
    gray: dict.grayEye,
    brown: dict.brownEye,
    hazel: dict.hazelEye,
    green: dict.greenEye,
    blue: dict.blueEye,
    uncertain: dict.uncertain,
    image_lightness_low: dict.lowLightness,
    image_lightness_midrange: dict.midLightness,
    image_lightness_high: dict.highLightness,
    user_selected: locale === "zh" ? "手动选择" : "User selected",
    unknown: dict.unknown,
  };
  return mapping[value] ?? (locale === "zh" ? dict.unknown : value);
}

function isMakeupStyle(value: string): value is MakeupStyle {
  return (
    value === "natural" ||
    value === "neutral" ||
    value === "party" ||
    value === "cute"
  );
}

function localizeMakeupStyle(value: MakeupStyle, locale: Locale): string {
  return text[locale][styleLabelKeys[value]];
}

function localizeRecommendationReason(code: string, locale: Locale): string {
  const key = recommendationReasonKeys[code];
  return key ? text[locale][key] : text[locale].generic;
}

function localizeRecommendationFeature(identifier: string, locale: Locale): string {
  const dict = text[locale];
  const featureName = identifier.split(".").pop() ?? "";
  const categories: Record<string, string> = {
    face_shape: dict.faceShape,
    chin_geometry: dict.chinFeature,
    left_eye_opening: dict.leftEyeShape,
    right_eye_opening: dict.rightEyeShape,
    left_eyelid_type: dict.leftEyelid,
    right_eyelid_type: dict.rightEyelid,
    skin: dict.skin,
    eyes: dict.eye,
    hair: dict.hair,
  };
  return measurementNames[featureName]?.[locale] ?? categories[featureName] ?? dict.face;
}

function localizeSyntheticCreator(name: string, locale: Locale): string {
  const creatorNumber = /^Synthetic Creator (\d+)$/.exec(name)?.[1];
  if (!creatorNumber) return name;
  return `${text[locale].syntheticCreator} ${creatorNumber}`;
}

function localizeSyntheticTutorial(
  recommendation: MakeupRecommendation,
  locale: Locale,
): string {
  const tutorialNumber = recommendation.tutorial_id.slice(-3);
  const tutorialStyle = recommendation.makeup_style_tags[0] ?? recommendation.makeup_style;
  return `${localizeMakeupStyle(tutorialStyle, locale)} ${text[locale].tutorialLabel} ${tutorialNumber}`;
}

function formatSimilarity(value: number): string {
  return `${(value * 100).toFixed(1)}%`;
}

function localizeMessage(value: string, locale: Locale): string {
  const messages: Record<string, Record<Locale, string>> = {
    landmark_visibility_unavailable: {
      en: text.en.warningOcclusion,
      zh: text.zh.warningOcclusion,
    },
    photo_color_estimates_are_lighting_sensitive: {
      en: text.en.warningColor,
      zh: text.zh.warningColor,
    },
    rule_estimated_features_participated: {
      en: text.en.matchingWarningEstimated,
      zh: text.zh.matchingWarningEstimated,
    },
    user_corrected_or_confirmed_features_participated: {
      en: text.en.matchingWarningManual,
      zh: text.zh.matchingWarningManual,
    },
    tutorial_style_is_incompatible_with_selection: {
      en: text.en.matchingWarningStyle,
      zh: text.zh.matchingWarningStyle,
    },
    facial_thirds_use_mesh_top_estimate: {
      en: text.en.warningThirds,
      zh: text.zh.warningThirds,
    },
    hair_color_segmentation_unavailable: {
      en: text.en.warningHair,
      zh: text.zh.warningHair,
    },
    image_color_is_not_intrinsic: { en: text.en.limitColor, zh: text.zh.limitColor },
    categories_are_heuristics: { en: text.en.limitHeuristics, zh: text.zh.limitHeuristics },
    per_point_visibility_not_available: { en: text.en.limitVisibility, zh: text.zh.limitVisibility },
    hair_segmentation_is_an_estimate: { en: text.en.limitHair, zh: text.zh.limitHair },
    identity_and_attractiveness_analysis_not_performed: {
      en: text.en.limitIdentity,
      zh: text.zh.limitIdentity,
    },
    "Approximate visible-image color only; lighting, white balance, makeup, and filters can change this estimate. It is not a skin undertone classification.": {
      en: "Approximate visible-image color only; this is not a skin undertone classification.",
      zh: "仅估计照片中可见的颜色；光线、白平衡、妆容和滤镜都可能改变结果，不代表肤色底调。",
    },
    "Approximate iris-region color; reflections, contact lenses, and light affect it.": {
      en: "Approximate iris-region color; reflections, contact lenses, and light affect it.",
      zh: "虹膜区域颜色估计会受反光、隐形眼镜和光线影响。",
    },
    "Hair segmentation is not configured; select hair color manually.": {
      en: "Hair segmentation is not configured; select hair color manually.",
      zh: "尚未配置头发分割模型，请手动选择发色。",
    },
    "Hair segmentation is not configured; choose a hair color manually.": {
      en: "Hair segmentation is not configured; choose a hair color manually.",
      zh: "尚未配置头发分割模型，请手动选择发色。",
    },
    "The hair segmentation model is not installed; choose a hair color manually.": {
      en: "The hair segmentation model is not installed; choose a hair color manually.",
      zh: "未安装头发分割模型，请手动选择发色。",
    },
    "The hair mask contained too few usable pixels; a manual selection is available.": {
      en: "The hair mask contained too few usable pixels; select hair color manually.",
      zh: "头发分割区域中可用像素过少，请手动选择发色。",
    },
    "The segmented hair pixels were mostly shadowed or clipped; choose a color manually.": {
      en: "The segmented hair pixels were mostly shadowed or clipped; choose a color manually.",
      zh: "分割出的头发像素大多处于阴影或过曝区域，请手动选择发色。",
    },
    "No usable pixels in the feature region.": {
      en: "No usable pixels were found in this feature region.",
      zh: "该特征区域没有可用像素。",
    },
    "Too few non-shadow, non-highlight pixels were available.": {
      en: "Too few non-shadow, non-highlight pixels were available.",
      zh: "排除阴影和高光后，可用像素不足。",
    },
    "Iris pixels were not reliably visible.": {
      en: "Iris pixels were not reliably visible.",
      zh: "无法可靠识别虹膜区域。",
    },
    "Too few iris pixels were available.": {
      en: "Too few iris pixels were available.",
      zh: "可用虹膜像素不足。",
    },
    "Iris pixels are too dark for a reliable color category.": {
      en: "Iris pixels are too dark for a reliable color category.",
      zh: "虹膜像素曝光过暗，无法可靠判断颜色类别。",
    },
    "User-corrected color; no image-derived reliability score is assigned.": {
      en: "User-corrected color; no image-derived reliability score is assigned.",
      zh: "颜色由你手动修正，不提供基于图像的可靠性分数。",
    },
    "Hair color was selected manually by the user.": {
      en: "Hair color was selected manually by the user.",
      zh: "发色由你手动选择。",
  },
  };
  return messages[value]?.[locale] ?? (locale === "zh" ? text.zh.unknownDetails : value);
}

function localizeMissingFeature(value: string, locale: Locale): string {
  const names: Record<string, Record<Locale, string>> = {
    skin_color: { en: "Skin photo color", zh: "肤色照片采样" },
    eye_color: { en: "Iris photo color", zh: "虹膜照片采样" },
    hair_color: { en: "Hair color", zh: "发色" },
    face_shape: { en: "Face shape estimate", zh: "脸型估计" },
    eye_shape: { en: "Detailed eye shape", zh: "详细眼型" },
    eye_opening_category: { en: "Eye opening category", zh: "眼睛开合度类别" },
    true_upper_face_fraction: { en: "True upper-third proportion", zh: "真实上庭比例" },
  };
  return names[value]?.[locale] ?? (locale === "zh" ? "未能可靠估计的特征" : "Feature not reliably estimated");
}

function formatMeasurement(item: Measurement): string {
  if (item.value === null) return "—";
  if (["fraction", "face_width_fraction", "face_height_fraction"].includes(item.unit)) {
    return `${(item.value * 100).toFixed(1)}%`;
  }
  if (item.unit === "degrees") return `${item.value.toFixed(1)}°`;
  return `${item.value.toFixed(3)}`;
}

function formatRawMeasurement(item: Measurement, locale: Locale): string {
  if (item.value === null) return "—";
  const unitNames: Record<string, Record<Locale, string>> = {
    ratio: { en: "ratio", zh: "比例" },
    fraction: { en: "fraction", zh: "比例" },
    face_width_fraction: { en: "face-width fraction", zh: "脸宽比例" },
    face_height_fraction: { en: "face-height fraction", zh: "脸高比例" },
    degrees: { en: "degrees", zh: "度" },
  };
  const unit = unitNames[item.unit]?.[locale] ?? (locale === "zh" ? "数值" : "value");
  return `${item.value} ${unit}`;
}

function localizedUnit(unit: string | null, locale: Locale): string {
  if (!unit) return "—";
  const units: Record<string, Record<Locale, string>> = {
    ratio: { en: "ratio", zh: "比例" },
    fraction: { en: "fraction", zh: "比例" },
    face_width_fraction: { en: "face-width fraction", zh: "脸宽比例" },
    face_height_fraction: { en: "face-height fraction", zh: "脸高比例" },
    degrees: { en: "degrees", zh: "度" },
    category: { en: "category", zh: "类别" },
    rgb_hex_lab: { en: "RGB / HEX / CIELAB", zh: "RGB / HEX / CIELAB" },
    rgb_channel: { en: "RGB channel", zh: "RGB 通道" },
  };
  return units[unit]?.[locale] ?? (locale === "zh" ? "其他单位" : "other unit");
}

function featureAvailabilityName(key: string, locale: Locale): string {
  const labels: Record<string, Record<Locale, string>> = {
    "categories.face_shape": { en: text.en.faceShapeFeature, zh: text.zh.faceShapeFeature },
    "categories.chin_geometry": { en: text.en.chinFeature, zh: text.zh.chinFeature },
    "categories.left_eye_shape": { en: text.en.eyeShapeFeature, zh: text.zh.eyeShapeFeature },
    "categories.right_eye_shape": { en: text.en.eyeShapeFeature, zh: text.zh.eyeShapeFeature },
    "categories.left_eye_opening": { en: text.en.leftEyeShape, zh: text.zh.leftEyeShape },
    "categories.right_eye_opening": { en: text.en.rightEyeShape, zh: text.zh.rightEyeShape },
    "categories.left_eyelid_type": { en: text.en.leftEyelid, zh: text.zh.leftEyelid },
    "categories.right_eyelid_type": { en: text.en.rightEyelid, zh: text.zh.rightEyelid },
    "colors.skin": { en: text.en.skinFeature, zh: text.zh.skinFeature },
    "colors.eyes": { en: text.en.irisFeature, zh: text.zh.irisFeature },
    "colors.hair": { en: text.en.hairFeature, zh: text.zh.hairFeature },
    true_upper_face_fraction: { en: text.en.trueFaceThird, zh: text.zh.trueFaceThird },
  };
  if (labels[key]) return labels[key][locale];
  const separator = key.indexOf(".");
  if (separator >= 0) {
    const featureKey = key.slice(separator + 1);
    const measurementLabel = measurementNames[featureKey]?.[locale];
    if (measurementLabel) return measurementLabel;
  }
  return locale === "zh" ? "其他特征" : "Other feature";
}

function localizeFeatureStatus(value: string, locale: Locale): string {
  const dict = text[locale];
  return {
    available: dict.availableStatus,
    estimated: dict.estimatedStatus,
    unavailable: dict.unavailableStatus,
  }[value] ?? dict.unavailableStatus;
}

function localizeFeatureSource(value: string, locale: Locale): string {
  const dict = text[locale];
  return {
    automatic: dict.landmarkSource,
    rule_estimate: dict.ruleSource,
    manual: dict.manualSource,
    missing: dict.missingSource,
    unavailable: dict.missingSource,
  }[value] ?? dict.missingSource;
}

function MeasurementList({
  measurements,
  locale,
  showRawValues = false,
}: {
  measurements: Record<string, Measurement>;
  locale: Locale;
  showRawValues?: boolean;
}) {
  return (
    <dl className="grid gap-3 sm:grid-cols-2">
      {Object.entries(measurements).map(([name, item]) => (
        <div key={name} className="rounded-xl bg-[#fbf8f6] px-4 py-3">
          <dt className="text-sm text-[#756661]">{measuredLabel(name, locale)}</dt>
          <dd className="mt-1 font-semibold text-[#463430]">
            {formatMeasurement(item)}
            {showRawValues && item.value !== null && (
              <span className="ml-2 text-xs font-normal text-[#8b7b74]">
                ({text[locale].rawValue}: {formatRawMeasurement(item, locale)})
              </span>
            )}
          </dd>
        </div>
      ))}
    </dl>
  );
}

function FeatureAvailabilityList({
  availability,
  locale,
}: {
  availability: AnalysisResult["profile"]["feature_availability"];
  locale: Locale;
}) {
  const dict = text[locale];
  return (
    <dl className="mt-4 grid gap-3 sm:grid-cols-2">
      {Object.entries(availability).map(([key, feature]) => (
        <div key={key} className="rounded-xl bg-[#fbf8f6] px-4 py-3">
          <dt className="font-medium">{featureAvailabilityName(key, locale)}</dt>
          <dd className="mt-2 grid grid-cols-2 gap-x-3 gap-y-1 text-xs text-[#756661]">
            <span>{dict.featureStatus}</span>
            <span>{localizeFeatureStatus(feature.status, locale)}</span>
            <span>{dict.featureSource}</span>
            <span>{localizeFeatureSource(feature.source, locale)}</span>
            <span>{dict.qualityIndicator}</span>
            <span>{feature.quality === null ? "—" : feature.quality.toFixed(3)}</span>
            <span>{dict.validRange}</span>
            <span>
              {feature.valid_range
                ? `[${feature.valid_range.join(", ")}] ${localizedUnit(feature.unit, locale)}`
                : "—"}
            </span>
          </dd>
        </div>
      ))}
    </dl>
  );
}

function ErrorMessage({ error, locale }: { error: string; locale: Locale }) {
  const dict: Record<string, string> = text[locale];
  const message = dict[error] ?? dict.generic;
  return (
    <div role="alert" className="rounded-2xl border border-red-200 bg-red-50 px-5 py-4 text-sm text-red-800">
      <p className="font-semibold">{message}</p>
      <p className="mt-1">{dict.retry}</p>
    </div>
  );
}

function localizeReliability(value: ColorEstimate["reliability"], locale: Locale): string {
  const dict = text[locale];
  return {
    low: dict.lowReliability,
    moderate: dict.moderateReliability,
    usable: dict.usableReliability,
    not_assessed: dict.notAssessed,
  }[value];
}

function localizeColorSource(value: ColorEstimate["source"], locale: Locale): string {
  const dict = text[locale];
  return {
    image_estimate: dict.autoSource,
    manual: dict.manualEstimate,
    unavailable: dict.unavailableSource,
  }[value];
}

function SummaryCard({ label, value }: { label: string; value: string }) {
  return (
    <article className="rounded-2xl bg-[#fbf8f6] p-4">
      <h4 className="text-sm text-[#756661]">{label}</h4>
      <p className="mt-2 text-lg font-semibold text-[#463430]">{value}</p>
    </article>
  );
}

function ProportionVisualization({
  proportions,
  locale,
}: {
  proportions: Record<string, Measurement>;
  locale: Locale;
}) {
  const dict = text[locale];
  const parts = [
    { key: "upper_face_fraction", label: dict.upperFace, color: "#b77d75" },
    { key: "middle_face_fraction", label: dict.middleFace, color: "#d8a99d" },
    { key: "lower_face_fraction", label: dict.lowerFace, color: "#e9cfc5" },
  ].map((part) => ({ ...part, value: proportions[part.key]?.value ?? null }));
  return (
    <div>
      <div
        className="flex h-12 w-full overflow-hidden rounded-xl bg-[#f2e9e5]"
        role="img"
        aria-label={dict.proportionDiagram}
      >
        {parts.map((part) => (
          <div
            key={part.key}
            style={{
              width: `${Math.max(0, Math.min(100, (part.value ?? 0) * 100))}%`,
              backgroundColor: part.color,
            }}
          />
        ))}
      </div>
      <div className="mt-3 grid gap-2 sm:grid-cols-3">
        {parts.map((part) => (
          <div key={part.key} className="flex items-center justify-between gap-2 text-sm">
            <span className="flex items-center gap-2 text-[#756661]">
              <span className="h-3 w-3 rounded-sm" style={{ backgroundColor: part.color }} />
              {part.label}
            </span>
            <strong>{part.value === null ? dict.proportionUnavailable : `${(part.value * 100).toFixed(1)}%`}</strong>
          </div>
        ))}
      </div>
    </div>
  );
}

export default function AnalysisWorkflow() {
  const [locale, setLocale] = useState<Locale>("en");
  const [file, setFile] = useState<File | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [consented, setConsented] = useState(false);
  const [validating, setValidating] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);
  const [matching, setMatching] = useState(false);
  const [saving, setSaving] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [validated, setValidated] = useState(false);
  const [validation, setValidation] = useState<ImageValidationResult | null>(null);
  const [result, setResult] = useState<AnalysisResult | null>(null);
  const [selectedStyle, setSelectedStyle] = useState<MakeupStyle>("natural");
  const [matchingResult, setMatchingResult] = useState<RecommendationMatchResult | null>(null);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [corrections, setCorrections] = useState<Record<string, string>>({});
  const dict = text[locale];

  useEffect(() => {
    document.documentElement.lang = locale === "zh" ? "zh-CN" : "en";
  }, [locale]);

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl);
    };
  }, [previewUrl]);

  const onFileChange = (event: ChangeEvent<HTMLInputElement>) => {
    const selected = event.target.files?.[0] ?? null;
    setError("");
    setNotice("");
    setValidated(false);
    setValidation(null);
    setResult(null);
    setMatchingResult(null);
    setCorrections({});
    setFile(selected);
    setPreviewUrl(selected ? URL.createObjectURL(selected) : null);
  };

  const validate = async () => {
    if (!file) return;
    if (!consented) {
      setError("consentNeeded");
      return;
    }
    setError("");
    setNotice("");
    setValidating(true);
    const form = new FormData();
    form.append("file", file);
    form.append("consent", "true");
    try {
      setValidation(
        await requestApi<ImageValidationResult>("/analysis/validate", {
          method: "POST",
          body: form,
        }),
      );
      setValidated(true);
    } catch (reason) {
      setValidated(false);
      setValidation(null);
      setError(reason instanceof Error ? reason.message : "generic");
    } finally {
      setValidating(false);
    }
  };

  const analyze = async () => {
    if (!file || !validated || !consented) return;
    setError("");
    setAnalyzing(true);
    const form = new FormData();
    form.append("file", file);
    form.append("consent", "true");
    try {
      setResult(await requestApi<AnalysisResult>("/analysis/face", { method: "POST", body: form }));
      setMatchingResult(null);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "generic");
    } finally {
      setAnalyzing(false);
    }
  };

  const saveCorrections = async () => {
    if (!result || Object.keys(corrections).length === 0) return;
    setSaving(true);
    setError("");
    setNotice("");
    try {
      const saved = await requestApi<{
        id: string;
        created_at: string;
        profile: AnalysisResult["profile"];
      }>(`/analysis/${result.id}`, {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ corrections }),
      });
      setResult({ ...result, profile: saved.profile });
      setMatchingResult(null);
      setNotice(dict.saveSuccess);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "generic");
    } finally {
      setSaving(false);
    }
  };

  const findRecommendations = async () => {
    if (!result) return;
    setMatching(true);
    setMatchingResult(null);
    setError("");
    try {
      const styleResponse = await requestApi<{ styles: MakeupStyle[] }>(
        "/recommendations/styles",
      );
      if (!styleResponse.styles.includes(selectedStyle)) {
        setError("generic");
        return;
      }
      const recommendations = await requestApi<RecommendationMatchResult>(
        "/recommendations/match",
        {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            analysis_id: result.id,
            selected_style: selectedStyle,
          }),
        },
      );
      setMatchingResult(recommendations);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "generic");
    } finally {
      setMatching(false);
    }
  };

  const deleteReport = async () => {
    if (!result) return;
    setDeleting(true);
    setError("");
    try {
      await requestApi(`/analysis/${result.id}`, { method: "DELETE" });
      setResult(null);
      setMatchingResult(null);
      setCorrections({});
      setFile(null);
      setPreviewUrl(null);
      setValidation(null);
      setValidated(false);
      setNotice(dict.deleted);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "generic");
    } finally {
      setDeleting(false);
    }
  };

  return (
    <main className="min-h-screen bg-[#fbf8f6] text-[#352824]">
      <header className="mx-auto flex max-w-7xl items-center justify-between px-5 py-5 sm:px-10">
        <Link href="/" className="text-lg font-semibold text-[#75474c]">
          {dict.brand}
        </Link>
        <div className="flex items-center gap-4">
          <Link href="/" className="text-sm text-[#695c56] hover:text-[#75474c]">
            {dict.back}
          </Link>
          <button
            type="button"
            onClick={() => setLocale(locale === "en" ? "zh" : "en")}
            className="rounded-full border border-[#e7d9d3] px-4 py-2 text-sm"
          >
            {dict.language}
          </button>
        </div>
      </header>

      <div className="mx-auto max-w-5xl px-5 pb-16 sm:px-10">
        <div className="mb-8">
          <p className="text-xs font-semibold tracking-[0.2em] text-[#a56f69]">
            {locale === "en" ? "PHASE 2.1 · FACIAL ANALYSIS" : "第二阶段 2.1 · 面部特征分析"}
          </p>
          <h1 className="mt-3 text-3xl font-semibold sm:text-4xl">{dict.title}</h1>
          <p className="mt-3 max-w-3xl text-sm leading-7 text-[#756661]">{dict.subtitle}</p>
        </div>

        <section className="rounded-3xl border border-[#eee5e0] bg-white p-5 shadow-sm sm:p-8">
          <label
            htmlFor="selfie"
            className="flex min-h-40 cursor-pointer flex-col items-center justify-center rounded-2xl border-2 border-dashed border-[#d9c4bb] bg-[#fdfbf9] px-5 py-8 text-center transition hover:border-[#9b5b63]"
          >
            <span className="text-lg font-semibold text-[#5f3d3d]">{dict.upload}</span>
            <span className="mt-2 text-sm text-[#8b7b74]">{dict.supported}</span>
            <input
              id="selfie"
              type="file"
              accept=".jpg,.jpeg,.png,.webp,image/jpeg,image/png,image/webp"
              onChange={onFileChange}
              className="sr-only"
              aria-describedby="upload-guidance"
            />
          </label>
          <p id="upload-guidance" className="sr-only">{dict.supported}</p>

          <label className="mt-6 flex cursor-pointer items-start gap-3 rounded-2xl bg-[#f4ece7] p-4 text-sm leading-6 text-[#66534d]">
            <input
              type="checkbox"
              checked={consented}
              onChange={(event) => {
                setConsented(event.target.checked);
                if (!event.target.checked) {
                  setValidated(false);
                  setValidation(null);
                }
                setError("");
              }}
              className="mt-1 h-4 w-4 accent-[#75474c]"
            />
            <span>{dict.consent}</span>
          </label>

          <div className="mt-5 flex flex-wrap gap-3">
            <button
              type="button"
              onClick={validate}
              disabled={!file || !consented || validating || analyzing}
              className="rounded-full border border-[#75474c] px-5 py-3 text-sm font-semibold text-[#75474c] transition hover:bg-[#fbf4f1] disabled:cursor-not-allowed disabled:opacity-45"
            >
              {validating ? dict.validating : dict.validate}
            </button>
            {validated && (
              <button
                type="button"
                onClick={analyze}
                disabled={!consented || analyzing}
                className="rounded-full bg-[#75474c] px-5 py-3 text-sm font-semibold text-white transition hover:bg-[#60383d] disabled:cursor-wait disabled:opacity-60"
              >
                {analyzing ? dict.analyzing : dict.analyze}
              </button>
            )}
            {file && (
              <button
                type="button"
                onClick={() => {
                  setFile(null);
                  setPreviewUrl(null);
                  setValidated(false);
                  setValidation(null);
                  setResult(null);
                  setError("");
                }}
                className="rounded-full px-4 py-3 text-sm text-[#756661] hover:bg-[#f8f2ef]"
              >
                {dict.remove}
              </button>
            )}
          </div>
          {!consented && file && (
            <p className="mt-3 text-sm text-[#8b6a61]">{dict.applyConsent}</p>
          )}
          {validated && !result && (
            <p role="status" className="mt-4 rounded-xl bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
              {dict.validationOk}
            </p>
          )}
          {validation && (
            <dl className="mt-4 grid grid-cols-2 gap-3 rounded-xl bg-[#f7f2ef] p-4 text-sm sm:grid-cols-4">
              <div><dt className="text-[#756661]">{dict.resolutionLabel}</dt><dd className="font-semibold">{validation.image_quality.width} × {validation.image_quality.height}</dd></div>
              <div><dt className="text-[#756661]">{dict.blurScore}</dt><dd className="font-semibold">{validation.image_quality.blur_score.toFixed(1)}</dd></div>
              <div><dt className="text-[#756661]">{dict.luminance}</dt><dd className="font-semibold">{validation.image_quality.mean_luminance.toFixed(1)}</dd></div>
              <div><dt className="text-[#756661]">{dict.detectedFaces}</dt><dd className="font-semibold">{validation.face_count}</dd></div>
            </dl>
          )}
          {error && <div className="mt-4"><ErrorMessage error={error} locale={locale} /></div>}
          {notice && <p role="status" className="mt-4 text-sm text-emerald-800">{notice}</p>}

          {previewUrl && !result && (
            <div className="mt-6">
              <h2 className="mb-3 text-sm font-semibold">{dict.preview}</h2>
              <div className="relative w-full max-w-[500px] overflow-hidden rounded-2xl bg-[#302728]">
                {/* Blob previews are local-only and do not need the remote image optimizer. */}
                {/* eslint-disable-next-line @next/next/no-img-element */}
                <img
                  src={previewUrl}
                  alt={dict.preview}
                  className="block h-auto max-h-[560px] w-full object-contain"
                />
              </div>
            </div>
          )}
        </section>

        <aside className="mt-5 rounded-2xl border border-[#eadbd2] bg-[#f4ece7] px-5 py-4">
          <h2 className="font-semibold text-[#5f3d3d]">{dict.privacy}</h2>
          <p className="mt-1 text-sm leading-6 text-[#756661]">{dict.privacyNote}</p>
          <p className="mt-2 text-xs leading-5 text-[#8b6a61]">{dict.demoPrivacy}</p>
        </aside>

        {result && (
          <section aria-labelledby="report-title" className="mt-8 space-y-5">
            <div className="flex flex-wrap items-end justify-between gap-3">
              <div>
                <h2 id="report-title" className="text-2xl font-semibold">{dict.report}</h2>
                <p className="mt-1 text-sm text-[#756661]">{dict.featureExplanation}</p>
              </div>
              <button
                type="button"
                onClick={deleteReport}
                disabled={deleting}
                className="rounded-full border border-red-200 px-4 py-2 text-sm text-red-700 hover:bg-red-50 disabled:opacity-50"
              >
                {deleting ? dict.deleting : dict.delete}
              </button>
            </div>
            <p className="rounded-xl bg-[#f4ece7] px-4 py-3 text-sm text-[#695c56]">
              {dict.savedNote}
            </p>

            <section className="rounded-3xl bg-white p-5 shadow-sm sm:p-7">
              <h3 className="mb-4 text-lg font-semibold">{dict.overview}</h3>
              <div className="grid gap-3 sm:grid-cols-3">
                <SummaryCard
                  label={dict.faceShape}
                  value={localizeCategory(result.profile.categories.face_shape, locale)}
                />
                <SummaryCard
                  label={dict.chinGeometry}
                  value={localizeCategory(result.profile.categories.chin_geometry, locale)}
                />
                <SummaryCard
                  label={dict.eyeOpening}
                  value={`${localizeCategory(result.profile.categories.left_eye_opening, locale)} · ${localizeCategory(result.profile.categories.right_eye_opening, locale)}`}
                />
              </div>
            </section>

            <section className="rounded-3xl bg-white p-5 shadow-sm sm:p-7">
              <h3 className="mb-3 text-lg font-semibold">{dict.landmarkVisualization}</h3>
              <p className="mb-4 text-sm text-[#756661]">{dict.landmarkCount}</p>
              {previewUrl && (
                <div className="relative mx-auto w-full max-w-[540px] overflow-hidden rounded-2xl bg-[#302728]">
                  {/* Blob previews are local-only and do not need the remote image optimizer. */}
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img
                    src={previewUrl}
                    alt={dict.preview}
                    className="block h-auto max-h-[600px] w-full object-contain"
                  />
                  <svg
                    aria-label={dict.landmarkTitle}
                    role="img"
                    viewBox={`0 0 ${result.profile.image_quality.width} ${result.profile.image_quality.height}`}
                    className="absolute inset-0 h-full w-full"
                    preserveAspectRatio="none"
                  >
                    {result.landmarks.map((point) => (
                      <circle
                        key={point.index}
                        cx={point.pixel_x}
                        cy={point.pixel_y}
                        r={Math.max(1.3, result.profile.image_quality.width / 400)}
                        fill="#f3a5cc"
                        opacity="0.88"
                      />
                    ))}
                    <LandmarkConnections result={result} />
                  </svg>
                </div>
              )}
              <p className="mt-3 text-xs text-[#8b7b74]">{result.landmarks.length} / 478</p>
            </section>

            <section className="rounded-3xl bg-white p-5 shadow-sm sm:p-7">
              <h3 className="mb-3 text-lg font-semibold">{dict.facialFeatures}</h3>
              <div className="grid gap-4 sm:grid-cols-2">
                <SummaryCard
                  label={dict.faceShape}
                  value={localizeCategory(result.profile.categories.face_shape, locale)}
                />
                <SummaryCard
                  label={dict.chinGeometry}
                  value={localizeCategory(result.profile.categories.chin_geometry, locale)}
                />
              </div>
              <p className="mt-4 text-sm leading-6 text-[#756661]">{dict.featureExplanation}</p>
            </section>

            <section className="rounded-3xl bg-white p-5 shadow-sm sm:p-7">
              <h3 className="mb-3 text-lg font-semibold">{dict.eyes}</h3>
              <div className="grid gap-4 sm:grid-cols-2">
                <SummaryCard
                  label={dict.leftEyeShape}
                  value={localizeCategory(result.profile.categories.left_eye_opening, locale)}
                />
                <SummaryCard
                  label={dict.rightEyeShape}
                  value={localizeCategory(result.profile.categories.right_eye_opening, locale)}
                />
              </div>
              <p className="mt-4 text-sm leading-6 text-[#756661]">
                {dict.eyeShapeCaveat} {dict.eyelidType}:{" "}
                {localizeCategory(result.profile.categories.left_eyelid_type, locale)} /{" "}
                {localizeCategory(result.profile.categories.right_eyelid_type, locale)}
              </p>
            </section>

            <section className="rounded-3xl bg-white p-5 shadow-sm sm:p-7">
              <h3 className="mb-3 text-lg font-semibold">{dict.noseLips}</h3>
              <p className="text-sm leading-6 text-[#756661]">{dict.noseLipsExplanation}</p>
            </section>

            <section className="rounded-3xl bg-white p-5 shadow-sm sm:p-7">
              <h3 className="mb-3 text-lg font-semibold">{dict.proportionDiagram}</h3>
              <ProportionVisualization proportions={result.profile.proportions} locale={locale} />
              <p className="mt-4 text-sm leading-6 text-[#756661]">{dict.proportionEstimate}</p>
            </section>

            <section className="rounded-3xl bg-white p-5 shadow-sm sm:p-7">
              <h3 className="mb-4 text-lg font-semibold">{dict.colors}</h3>
              <p className="mb-4 text-sm leading-6 text-[#756661]">{dict.colorCaveat}</p>
              <div className="grid gap-4 sm:grid-cols-3">
                {([
                  ["skin", result.profile.colors.skin],
                  ["eye", result.profile.colors.eyes],
                  ["hair", result.profile.colors.hair],
                ] as const).map(([name, color]) => (
                  <article key={name} className="rounded-2xl bg-[#fbf8f6] p-4">
                    <h4 className="font-semibold">{dict[name]}</h4>
                    <div className="mt-3 flex items-center gap-3">
                      <span
                        className="h-10 w-10 rounded-full border border-black/10"
                        style={{ backgroundColor: color.hex ?? "#ded8d3" }}
                        aria-label={color.hex ?? dict.unknown}
                      />
                      <div className="text-sm">
                        <p>{color.hex ?? dict.unknown}</p>
                        <p className="text-xs text-[#8b7b74]">{localizeCategory(color.category, locale)}</p>
                        <p className="mt-1 text-xs text-[#8b7b74]">{localizeColorSource(color.source, locale)}</p>
                      </div>
                    </div>
                    {color.rgb && (
                      <p className="mt-3 text-xs text-[#756661]">
                        RGB {color.rgb.join(", ")} · Lab {color.lab?.join(", ") ?? "—"}
                      </p>
                    )}
                    {color.quality !== null && (
                      <p className="mt-1 text-xs text-[#8b7b74]">
                        {dict.reliability}: {localizeReliability(color.reliability, locale)} ({color.quality.toFixed(2)})
                      </p>
                    )}
                    {color.note && (
                      <p className="mt-2 text-xs leading-5 text-[#756661]">
                        {localizeMessage(color.note, locale)}
                      </p>
                    )}
                  </article>
                ))}
              </div>
            </section>

            <section className="rounded-3xl bg-white p-5 shadow-sm sm:p-7">
              <h3 className="mb-4 text-lg font-semibold">{dict.makeup}</h3>
              <p className="mb-4 text-sm leading-6 text-[#756661]">{dict.recommendationNote}</p>
              <div className="grid gap-5 md:grid-cols-3">
                {(
                  [
                    ["lipstick", result.profile.makeup_color_recommendations.lipstick],
                    ["blush", result.profile.makeup_color_recommendations.blush],
                    ["eyeshadow", result.profile.makeup_color_recommendations.eyeshadow],
                  ] as const
                ).map(([key, ideas]) => (
                  <div key={key}>
                    <h4 className="mb-3 font-semibold">{dict[key]}</h4>
                    <div className="space-y-3">
                      {ideas.length === 0 && <p className="text-sm text-[#8b7b74]">{dict.unknown}</p>}
                      {ideas.map((idea) => (
                        <article key={idea.hex} className="rounded-xl bg-[#fbf8f6] p-3">
                          <div className="flex items-center gap-2">
                            <span className="h-5 w-5 rounded-full" style={{ backgroundColor: idea.hex }} />
                            <span className="text-sm font-semibold">
                              {locale === "zh" ? idea.name_zh : idea.name}
                            </span>
                            <span className="ml-auto text-xs text-[#8b7b74]">{idea.hex}</span>
                          </div>
                          <p className="mt-2 text-xs leading-5 text-[#756661]">
                            {locale === "zh" ? idea.reason_zh : idea.reason}
                          </p>
                        </article>
                      ))}
                    </div>
                  </div>
                ))}
              </div>
            </section>

            <section className="rounded-3xl bg-white p-5 shadow-sm sm:p-7">
              <h3 className="text-lg font-semibold">{dict.manualCorrection}</h3>
              <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
                <CorrectionSelect
                  label={dict.leftEyeShape}
                  value={corrections.left_eye_opening ?? result.profile.user_corrected_features.left_eye_opening ?? result.profile.categories.left_eye_opening}
                  values={["Narrow eye opening", "Average eye opening", "Round eye opening", "Uncertain"]}
                  locale={locale}
                  onChange={(value) => setCorrections({ ...corrections, left_eye_opening: value })}
                />
                <CorrectionSelect
                  label={dict.rightEyeShape}
                  value={corrections.right_eye_opening ?? result.profile.user_corrected_features.right_eye_opening ?? result.profile.categories.right_eye_opening}
                  values={["Narrow eye opening", "Average eye opening", "Round eye opening", "Uncertain"]}
                  locale={locale}
                  onChange={(value) => setCorrections({ ...corrections, right_eye_opening: value })}
                />
                <CorrectionSelect
                  label={dict.faceShape}
                  value={corrections.face_shape ?? result.profile.user_corrected_features.face_shape ?? result.profile.categories.face_shape}
                  values={["Oval", "Round", "Square", "Heart", "Oblong", "Unknown"]}
                  locale={locale}
                  onChange={(value) => setCorrections({ ...corrections, face_shape: value })}
                />
                <CorrectionSelect
                  label={dict.leftEyelid}
                  value={corrections.left_eyelid_type ?? result.profile.user_corrected_features.left_eyelid_type ?? result.profile.categories.left_eyelid_type}
                  values={["Monolid", "Double eyelid", "Hooded", "Inner double eyelid", "Uncertain", "Unconfirmed"]}
                  locale={locale}
                  onChange={(value) => setCorrections({ ...corrections, left_eyelid_type: value })}
                />
                <CorrectionSelect
                  label={dict.rightEyelid}
                  value={corrections.right_eyelid_type ?? result.profile.user_corrected_features.right_eyelid_type ?? result.profile.categories.right_eyelid_type}
                  values={["Monolid", "Double eyelid", "Hooded", "Inner double eyelid", "Uncertain", "Unconfirmed"]}
                  locale={locale}
                  onChange={(value) => setCorrections({ ...corrections, right_eyelid_type: value })}
                />
                <CorrectionSelect
                  label={dict.hairColor}
                  value={corrections.hair_color ?? result.profile.user_corrected_features.hair_color ?? "Unknown"}
                  values={["Black", "Dark brown", "Brown", "Light brown", "Blonde", "Red", "Gray", "White", "Other", "Unknown"]}
                  locale={locale}
                  onChange={(value) => setCorrections({ ...corrections, hair_color: value })}
                />
                <ColorCorrection
                  label={dict.skinHex}
                  value={corrections.skin_color_hex ?? result.profile.user_corrected_features.skin_color_hex ?? result.profile.colors.skin.hex ?? "#B87978"}
                  onChange={(value) => setCorrections({ ...corrections, skin_color_hex: value.toUpperCase() })}
                />
                <ColorCorrection
                  label={dict.eyeHex}
                  value={corrections.eye_color_hex ?? result.profile.user_corrected_features.eye_color_hex ?? result.profile.colors.eyes.hex ?? "#6B4938"}
                  onChange={(value) => setCorrections({ ...corrections, eye_color_hex: value.toUpperCase() })}
                />
              </div>
              <button
                type="button"
                onClick={saveCorrections}
                disabled={saving || Object.keys(corrections).length === 0}
                className="mt-5 rounded-full bg-[#75474c] px-5 py-3 text-sm font-semibold text-white hover:bg-[#60383d] disabled:cursor-not-allowed disabled:opacity-45"
              >
                {saving ? dict.saving : dict.saveCorrections}
              </button>
            </section>

            <section
              aria-labelledby="matching-title"
              className="rounded-3xl bg-white p-5 shadow-sm sm:p-7"
            >
              <h3 id="matching-title" className="text-lg font-semibold">
                {dict.matching}
              </h3>
              <p className="mt-2 text-sm leading-6 text-[#756661]">
                {dict.matchingDescription}
              </p>
              <p className="mt-2 text-xs leading-5 text-[#8b7b74]">
                {dict.scoreExplanation}
              </p>
              <div className="mt-4 flex flex-col gap-3 sm:flex-row sm:items-end">
                <label className="text-sm text-[#756661]">
                  {dict.chooseStyle}
                  <select
                    aria-label={dict.chooseStyle}
                    value={selectedStyle}
                    disabled={matching}
                    onChange={(event) => {
                      if (isMakeupStyle(event.target.value)) {
                        setSelectedStyle(event.target.value);
                        setMatchingResult(null);
                      }
                    }}
                    className="mt-2 block w-full min-w-48 rounded-xl border border-[#e7d9d3] bg-white px-3 py-2 text-[#352824]"
                  >
                    {makeupStyles.map((style) => (
                      <option key={style} value={style}>
                        {localizeMakeupStyle(style, locale)}
                      </option>
                    ))}
                  </select>
                </label>
                <button
                  type="button"
                  onClick={findRecommendations}
                  disabled={matching}
                  aria-busy={matching}
                  className="rounded-full bg-[#75474c] px-5 py-3 text-sm font-semibold text-white transition hover:bg-[#60383d] disabled:cursor-wait disabled:opacity-60"
                >
                  {matching ? dict.findingRecommendations : dict.findRecommendations}
                </button>
              </div>
              {matchingResult && (
                <div className="mt-5 space-y-4" aria-live="polite">
                  <p className="text-sm text-[#756661]">
                    {dict.eligibleTutorials}: {matchingResult.eligible_candidate_count}
                    {" · "}
                    {dict.syntheticBadge}
                  </p>
                  <p className="rounded-xl bg-[#f4ece7] px-4 py-3 text-sm leading-6 text-[#695c56]">
                    {dict.syntheticDisclaimer}
                  </p>
                  {matchingResult.recommendations.length === 0 ? (
                    <p role="status" className="rounded-xl bg-[#fbf8f6] p-4 text-sm">
                      {dict.noRecommendations}
                    </p>
                  ) : (
                    <div className="grid gap-4 lg:grid-cols-2">
                      {matchingResult.recommendations.map((recommendation) => (
                        <article
                          key={recommendation.tutorial_id}
                          className="rounded-2xl border border-[#eee5e0] bg-[#fdfbf9] p-4 sm:p-5"
                        >
                          <div className="flex flex-wrap items-start justify-between gap-2">
                            <div>
                              <h4 className="font-semibold text-[#5f3d3d]">
                                {localizeSyntheticTutorial(recommendation, locale)}
                              </h4>
                              <p className="mt-1 text-sm text-[#756661]">
                                {dict.creatorLabel}:{" "}
                                {localizeSyntheticCreator(
                                  recommendation.creator_display_name,
                                  locale,
                                )}
                              </p>
                            </div>
                            <span className="rounded-full bg-[#f4ece7] px-3 py-1 text-xs text-[#75474c]">
                              {dict.syntheticBadge}
                            </span>
                          </div>
                          <div className="mt-4 grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-5">
                            {[
                              [dict.matchingScore, recommendation.overall_matching_score],
                              [dict.facialSimilarity, recommendation.facial_feature_similarity],
                              [dict.styleSimilarity, recommendation.makeup_style_similarity],
                              [dict.featureCoverage, recommendation.feature_coverage],
                              [dict.qualityCoverage, recommendation.quality_weighted_coverage],
                            ].map(([label, value]) => (
                              <div
                                key={label}
                                className="rounded-xl bg-white px-3 py-2"
                              >
                                <p className="text-xs text-[#8b7b74]">{label}</p>
                                <p className="mt-1 text-sm font-semibold">
                                  {formatSimilarity(Number(value))}
                                </p>
                              </div>
                            ))}
                          </div>
                          <div className="mt-4">
                            <h5 className="text-sm font-semibold">{dict.matchReasons}</h5>
                            <ul className="mt-2 space-y-2 text-sm text-[#756661]">
                              {recommendation.explanation.map((reason) => (
                                <li key={reason.code}>
                                  <span>{localizeRecommendationReason(reason.code, locale)}</span>
                                  {reason.feature_ids.length > 0 && (
                                    <span className="ml-1 text-xs text-[#8b7b74]">
                                      (
                                      {reason.feature_ids
                                        .map((feature) =>
                                          localizeRecommendationFeature(feature, locale),
                                        )
                                        .join(" · ")}
                                      )
                                    </span>
                                  )}
                                </li>
                              ))}
                            </ul>
                          </div>
                          {recommendation.reliability_warnings.length > 0 && (
                            <details className="mt-4 rounded-xl bg-[#f4ece7] px-3 py-2">
                              <summary className="cursor-pointer text-sm font-medium">
                                {dict.reliabilityNotes}
                              </summary>
                              <ul className="mt-2 list-disc space-y-1 pl-5 text-xs leading-5 text-[#756661]">
                                {recommendation.reliability_warnings.map((warning) => (
                                  <li key={warning}>{localizeMessage(warning, locale)}</li>
                                ))}
                              </ul>
                            </details>
                          )}
                        </article>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </section>

            <InfoList
              title={dict.missing}
              values={result.profile.missing_features.map((value) => localizeMissingFeature(value, locale))}
            />
            <InfoList
              title={dict.warnings}
              values={result.profile.warnings.map((value) => localizeMessage(value, locale))}
            />
            <InfoList
              title={dict.analysisLimitations}
              values={result.profile.limitations.map((value) => localizeMessage(value, locale))}
            />

            <details className="rounded-3xl border border-[#eee5e0] bg-white p-5 shadow-sm sm:p-7">
              <summary className="cursor-pointer text-lg font-semibold">{dict.technicalDetails}</summary>
              <p className="mt-3 text-sm text-[#756661]">
                {result.profile.analysis_model} · schema {result.profile.schema_version}
              </p>
              <div className="mt-4 grid gap-5 lg:grid-cols-2">
                {Object.entries(geometryGroups).map(([group, names]) => (
                  <section key={group}>
                    <h4 className="mb-3 font-semibold">{geometryGroupTitles[group][locale]}</h4>
                    <MeasurementList
                      measurements={Object.fromEntries(
                        names.map((name) => [name, result.profile.geometry[name]]),
                      )}
                      locale={locale}
                      showRawValues
                    />
                  </section>
                ))}
              </div>
              <section className="mt-5">
                <h4 className="mb-3 font-semibold">{dict.proportions}</h4>
                <MeasurementList
                  measurements={result.profile.proportions}
                  locale={locale}
                  showRawValues
                />
              </section>
              <section className="mt-5">
                <h4 className="mb-3 font-semibold">{dict.imageQualityTitle}</h4>
                <dl className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                  {[
                    [dict.resolutionLabel, `${result.profile.image_quality.width} × ${result.profile.image_quality.height}`],
                    [dict.imageFormat, result.profile.image_quality.format],
                    [dict.blurScore, String(result.profile.image_quality.blur_score)],
                    [dict.luminance, String(result.profile.image_quality.mean_luminance)],
                    [dict.clippedPixels, String(result.profile.image_quality.clipped_pixel_fraction)],
                  ].map(([label, value]) => (
                    <div key={label} className="rounded-xl bg-[#fbf8f6] px-4 py-3">
                      <dt className="text-sm text-[#756661]">{label}</dt>
                      <dd className="mt-1 font-semibold">{value}</dd>
                    </div>
                  ))}
                </dl>
              </section>
              <section className="mt-5">
                <h4 className="font-semibold">{dict.availabilityTitle}</h4>
                <FeatureAvailabilityList
                  availability={result.profile.feature_availability}
                  locale={locale}
                />
              </section>
            </details>
          </section>
        )}
      </div>
    </main>
  );
}

function LandmarkConnections({ result }: { result: AnalysisResult }) {
  const paths = [
    [33, 160, 158, 133, 153, 144, 33],
    [362, 385, 387, 263, 373, 380, 362],
    [61, 185, 40, 39, 37, 0, 267, 269, 270, 409, 291],
  ];
  return paths.map((indices, index) => (
    <polyline
      key={index}
      points={indices.map((id) => `${result.landmarks[id].pixel_x},${result.landmarks[id].pixel_y}`).join(" ")}
      fill="none"
      stroke="#fff4fa"
      strokeWidth="1.6"
      opacity="0.9"
    />
  ));
}

function CorrectionSelect({
  label,
  value,
  values,
  locale,
  onChange,
}: {
  label: string;
  value: string;
  values: string[];
  locale: Locale;
  onChange: (value: string) => void;
}) {
  return (
    <label className="text-sm text-[#756661]">
      {label}
      <select
        value={value}
        onChange={(event) => onChange(event.target.value)}
        className="mt-2 block w-full rounded-xl border border-[#e7d9d3] bg-white px-3 py-2 text-[#352824]"
      >
        {values.map((option) => (
          <option value={option} key={option}>{localizeCategory(option, locale)}</option>
        ))}
      </select>
    </label>
  );
}

function ColorCorrection({
  label,
  value,
  onChange,
}: {
  label: string;
  value: string;
  onChange: (value: string) => void;
}) {
  return (
    <label className="text-sm text-[#756661]">
      {label}
      <div className="mt-2 flex items-center gap-3 rounded-xl border border-[#e7d9d3] px-3 py-2">
        <input
          type="color"
          value={/^#[0-9A-Fa-f]{6}$/.test(value) ? value : "#B87978"}
          onChange={(event) => onChange(event.target.value)}
          aria-label={label}
        />
        <span className="text-[#352824]">{value}</span>
      </div>
    </label>
  );
}

function InfoList({ title, values }: { title: string; values: string[] }) {
  if (values.length === 0) return null;
  return (
    <section className="rounded-3xl bg-white p-5 shadow-sm sm:p-7">
      <h3 className="text-lg font-semibold">{title}</h3>
      <ul className="mt-3 list-disc space-y-2 pl-5 text-sm leading-6 text-[#756661]">
        {values.map((value, index) => <li key={`${index}-${value}`}>{value}</li>)}
      </ul>
    </section>
  );
}
