export const activeStyles = ["natural", "clean_girl", "soft_glam", "cute", "cool_tone", "baddie"] as const;
export type ActiveStyle = typeof activeStyles[number];
export const styleDetails = {
  natural: { en: "Natural / No-Makeup", zh: "日常自然妆", description: { en: "Sheer base, subtle eyes and natural lips.", zh: "轻薄底妆、柔和眼妆与自然唇色。" }, color: "#c9947f" },
  clean_girl: { en: "Clean Girl", zh: "清透干净妆", description: { en: "Fresh skin, neat brows and a luminous finish.", zh: "清新底妆、整洁眉形与清透光泽。" }, color: "#c7a892" },
  soft_glam: { en: "Soft Glam", zh: "精致轻柔美妆", description: { en: "Blended eyeshadow, soft contour and defined lashes.", zh: "晕染眼影、柔和修容与分明睫毛。" }, color: "#a4777c" },
  cute: { en: "Cute / Sweetheart", zh: "甜美少女妆", description: { en: "Rosy cheeks, pink or peach tones and delicate eyes.", zh: "红润双颊、粉桃色彩与精巧眼妆。" }, color: "#d488a0" },
  cool_tone: { en: "Cool Tone", zh: "冷调氛围妆", description: { en: "Muted pink, mauve, gray-brown and cool rose.", zh: "柔雾粉、藕紫、灰棕与冷玫瑰色。" }, color: "#9a829f" },
  baddie: { en: "Baddie / It Girl", zh: "辣妹网感妆", description: { en: "Sculpted contour, bold liner, lashes and defined lips.", zh: "立体修容、鲜明眼线、睫毛与清晰唇妆。" }, color: "#875766" },
};
export const optionalTags = [
  ["aesthetic:korean_inspired", "Korean inspired", "韩系灵感"],
  ["aesthetic:douyin_inspired", "Douyin inspired", "抖音灵感"],
  ["aesthetic:thai_inspired", "Thai inspired", "泰系灵感"],
  ["aesthetic:japanese_inspired", "Japanese inspired", "日系灵感"],
  ["aesthetic:mood_makeup", "Mood makeup", "氛围妆"],
  ["aesthetic:bambi_eyes", "Bambi eyes", "小鹿眼"],
  ["aesthetic:doll_eyes", "Doll eyes", "娃娃眼"],
  ["technique:winged_eyeliner", "Winged eyeliner", "上扬眼线"],
  ["technique:eye_brightening", "Eye brightening", "眼部提亮"],
  ["technique:rosy_cheeks", "Rosy cheeks", "红润腮红"],
  ["technique:glossy_lips", "Glossy lips", "水光唇"],
  ["technique:lip_overlining", "Lip overlining", "外扩唇线"],
  ["technique:soft_contour", "Soft contour", "柔和修容"],
  ["technique:defined_lashes", "Defined lashes", "分明睫毛"],
  ["technique:nose_shading", "Nose shading", "鼻影"],
  ["technique:dewy_base", "Dewy base", "水光底妆"],
  ["technique:matte_base", "Matte base", "哑光底妆"],
  ["preference:beginner_friendly", "Beginner friendly", "新手友好"],
  ["preference:no_foundation", "No foundation", "无粉底"],
  ["preference:everyday", "Everyday", "日常"],
  ["preference:party_ready", "Party ready", "派对适用"],
  ["preference:eye_focused", "Eye focused", "突出眼妆"],
  ["preference:lip_focused", "Lip focused", "突出唇妆"],
  ["preference:warm_tone", "Warm tone", "暖色偏好"],
  ["preference:cool_tone", "Cool tone", "冷色偏好"],
] as const;
export type OptionalTag = typeof optionalTags[number][0];
