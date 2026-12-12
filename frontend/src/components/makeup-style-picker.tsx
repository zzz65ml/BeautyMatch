"use client";

import { useLocale } from "@/components/locale-provider";
import { activeStyles, styleDetails, optionalTags, type ActiveStyle, type OptionalTag } from "@/lib/makeup-taxonomy";

export function MakeupStylePicker({ value, tags, disabled, onChange, onTagsChange }: {
  value: ActiveStyle; tags: OptionalTag[]; disabled: boolean;
  onChange: (value: ActiveStyle) => void; onTagsChange: (tags: OptionalTag[]) => void;
}) {
  const { locale } = useLocale();
  return <div className="my-4 min-w-0">
    <fieldset disabled={disabled}>
      <legend className="text-sm font-semibold">{locale === "zh" ? "选择一种主妆容风格" : "Choose one primary makeup style"}</legend>
      <div className="mt-3 grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {activeStyles.map(style => {
          const detail = styleDetails[style];
          return <label key={style} className={`relative cursor-pointer rounded-2xl border-2 p-4 ${value === style ? "border-[#75474c] bg-[#faf0ed]" : "border-[#eee3dd] bg-white"}`}>
            <input type="radio" name="makeup-style" value={style} checked={value === style} onChange={() => onChange(style)} className="mr-2 accent-[#75474c]" />
            <span className="font-semibold">{detail[locale]}</span>
            <svg viewBox="0 0 180 66" aria-hidden="true" className="my-2 h-16 w-full" fill="none">
              <path d="M22 28 Q48 9 76 28 M104 28 Q130 9 158 28" stroke={detail.color} strokeWidth={style === "baddie" ? 6 : 3} strokeLinecap="round" />
              <ellipse cx="48" cy="39" rx="20" ry="7" fill={detail.color} opacity={style === "cute" ? .5 : .18} />
              <ellipse cx="132" cy="39" rx="20" ry="7" fill={detail.color} opacity={style === "cute" ? .5 : .18} />
              <path d="M72 51 Q90 43 108 51 Q90 65 72 51" fill={detail.color} />
            </svg>
            <span className="block text-sm leading-6 text-[#756661]">{detail.description[locale]}</span>
          </label>;
        })}
      </div>
    </fieldset>
    <details className="mt-4 rounded-xl bg-[#fbf8f6] p-4">
      <summary className="cursor-pointer text-sm font-semibold">{locale === "zh" ? "可选妆容标签（可多选）" : "Optional makeup tags (select any)"}</summary>
      <p className="mt-2 text-xs text-[#756661]">{locale === "zh" ? "标签表示妆容偏好，不是面部测量。缺少审核证据时仅使用主风格。" : "Tags describe preferences, not facial measurements. Missing reviewed evidence falls back to primary style."}</p>
      {(["aesthetic", "technique", "preference"] as const).map((group, index) => <fieldset key={group} disabled={disabled} className="mt-4">
        <legend className="text-sm">{locale === "zh" ? ["美学灵感", "化妆技法", "个人偏好"][index] : ["Aesthetics", "Techniques", "Preferences"][index]}</legend>
        <div className="mt-2 flex flex-wrap gap-2">{optionalTags.filter(tag => tag[0].startsWith(group + ":")).map(([id, en, zh]) => <label key={id} className="rounded-lg border border-[#e7d9d3] px-3 py-2 text-sm">
          <input type="checkbox" checked={tags.includes(id)} onChange={() => onTagsChange(tags.includes(id) ? tags.filter(tag => tag !== id) : [...tags, id])} className="mr-2 accent-[#75474c]" />{locale === "zh" ? zh : en}
        </label>)}</div>
      </fieldset>)}
    </details>
  </div>;
}
