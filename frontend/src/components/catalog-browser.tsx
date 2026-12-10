"use client";

import { useEffect, useState } from "react";
import Link from "next/link";

import { useLocale } from "@/components/locale-provider";
import { API_BASE_URL, type MakeupStyle } from "@/lib/analysis";
import {
  type CatalogPage,
  type CreatorRecord,
  type ProductRecord,
  type SyntheticDemoCatalog,
  type TutorialRecord,
} from "@/lib/catalog";

const copy = {
  en: {
    brand: "BeautyMatch",
    back: "Home",
    analysis: "Facial analysis",
    navigation: "Main navigation",
    language: "中文",
    directoryEyebrow: "AUTHORIZED BEAUTY DIRECTORY",
    title: "Explore creators, tutorials, and products.",
    intro:
      "Catalog entries are shown only with the required listing authorization and source information. External links leave BeautyMatch.",
    creators: "Creators",
    tutorials: "Tutorials",
    products: "Products",
    noCreators: "No authorized creator listings are available yet.",
    noTutorials: "No authorized tutorial listings are available yet.",
    noProducts: "No verified product listings are available yet.",
    noProductsUnderBudget: "No listed products match this budget and currency.",
    loading: "Loading the catalog…",
    loadError: "The catalog could not be loaded. Check the backend connection and try again.",
    visitProfile: "Visit profile",
    watchTutorial: "Open tutorial",
    shop: "Visit merchant",
    shade: "Shade",
    shadeCode: "Shade code",
    color: "Representative color",
    colorEstimateNote:
      "A product swatch is informational and does not guarantee its appearance or shade match on skin.",
    finish: "Finish",
    texture: "Texture",
    styles: "Styles",
    source: "Source",
    checked: "Last checked",
    referencePrice: "Reference price",
    observedAt: "Observed",
    priceSource: "Price source",
    alternative: "Alternative",
    maxPrice: "Maximum price",
    currency: "Currency",
    applyBudget: "Apply filter",
    clearBudget: "Clear",
    noPrices: "No sourced reference price is available.",
    directoryNote:
      "No retail price, stock status, checkout, or payment is provided. Product links are informational and availability can change.",
    syntheticTitle: "Synthetic examples",
    syntheticBadge: "Synthetic demo",
    syntheticNote:
      "Generated fixtures for local prototype testing only; these do not represent real creators or tutorials and are not part of the authorized catalog.",
    creatorCount: "generated creators",
    tutorialCount: "generated tutorials",
    sourceCreator: "Creator submitted",
    sourceEditorial: "Editorially reviewed",
    sourceYoutube: "YouTube metadata",
    natural: "Natural",
    neutral: "Neutral",
    party: "Party",
    cute: "Cute",
    lipstick: "Lipstick",
    lip_gloss: "Lip gloss",
    blush: "Blush",
    eyeshadow: "Eyeshadow",
    foundation: "Foundation",
    concealer: "Concealer",
    eyeliner: "Eyeliner",
    mascara: "Mascara",
    contour: "Contour",
    highlighter: "Highlighter",
    eyebrow: "Eyebrow products",
    setting_powder: "Setting powder",
    other: "Other",
    finishTags: {
      matte: "Matte",
      satin: "Satin",
      glossy: "Glossy",
      shimmer: "Shimmer",
      metallic: "Metallic",
      natural: "Natural",
      dewy: "Dewy",
    },
    textureTags: {
      cream: "Cream",
      liquid: "Liquid",
      powder: "Powder",
      gel: "Gel",
      stick: "Stick",
      balm: "Balm",
    },
    colorFamilies: {
      red: "Red",
      pink: "Pink",
      coral: "Coral",
      peach: "Peach",
      orange: "Orange",
      brown: "Brown",
      nude: "Nude",
      mauve: "Mauve",
      purple: "Purple",
      berry: "Berry",
      rose: "Rose",
      bronze: "Bronze",
      gold: "Gold",
      champagne: "Champagne",
      neutral: "Neutral",
      unknown: "Unknown",
    },
    colorSources: {
      manufacturer_provided: "Manufacturer swatch",
      source_derived_approximate: "Approximate source-derived color",
      manual_estimate: "Manual estimate",
      synthetic: "Synthetic fixture",
      unknown: "Unknown color",
    },
    syntheticCreator: "Synthetic Creator",
    syntheticTutorial: "tutorial example",
    footer: "BeautyMatch is a local prototype; catalog records require documented authorization.",
  },
  zh: {
    brand: "BeautyMatch",
    back: "返回首页",
    analysis: "面部特征分析",
    navigation: "主导航",
    language: "English",
    directoryEyebrow: "已授权的美妆目录",
    title: "探索创作者、教程与产品。",
    intro:
      "只有具备相应展示授权并记录来源的目录内容才会显示。打开外部链接后将离开 BeautyMatch。",
    creators: "创作者",
    tutorials: "教程",
    products: "产品",
    noCreators: "目前还没有可展示的已授权创作者。",
    noTutorials: "目前还没有可展示的已授权教程。",
    noProducts: "目前还没有来源已核实的产品目录。",
    noProductsUnderBudget: "没有符合该预算及币种的已列出产品。",
    loading: "正在加载目录…",
    loadError: "目录加载失败，请检查后端连接后重试。",
    visitProfile: "查看主页",
    watchTutorial: "打开教程",
    shop: "访问商家",
    shade: "色号",
    shadeCode: "色号代码",
    color: "代表色",
    colorEstimateNote:
      "商品色卡仅供参考，不保证实际上脸效果或与肤色的精确匹配。",
    finish: "妆效",
    texture: "质地",
    styles: "妆容风格",
    source: "来源",
    checked: "最近核查",
    referencePrice: "参考价格",
    observedAt: "记录时间",
    priceSource: "价格来源",
    alternative: "替代选项",
    maxPrice: "最高价格",
    currency: "币种",
    applyBudget: "应用筛选",
    clearBudget: "清除",
    noPrices: "暂无可追溯来源的参考价格。",
    directoryNote:
      "本目录不提供零售价、库存、结账或支付功能。产品链接仅供参考，商品可售情况可能变化。",
    syntheticTitle: "合成示例",
    syntheticBadge: "合成演示",
    syntheticNote:
      "仅用于本地原型测试的生成数据，不代表真实创作者或教程，也不属于已授权目录。",
    creatorCount: "个生成创作者",
    tutorialCount: "个生成教程",
    sourceCreator: "创作者提交",
    sourceEditorial: "编辑核验",
    sourceYoutube: "YouTube 元数据",
    natural: "自然",
    neutral: "中性",
    party: "派对",
    cute: "可爱",
    lipstick: "口红",
    lip_gloss: "唇彩",
    blush: "腮红",
    eyeshadow: "眼影",
    foundation: "粉底",
    concealer: "遮瑕",
    eyeliner: "眼线",
    mascara: "睫毛膏",
    contour: "修容",
    highlighter: "高光",
    eyebrow: "眉部产品",
    setting_powder: "定妆粉",
    other: "其他",
    finishTags: {
      matte: "哑光",
      satin: "缎光",
      glossy: "亮泽",
      shimmer: "珠光",
      metallic: "金属光",
      natural: "自然妆效",
      dewy: "水光",
    },
    textureTags: {
      cream: "霜状",
      liquid: "液体",
      powder: "粉状",
      gel: "凝胶",
      stick: "棒状",
      balm: "膏状",
    },
    colorFamilies: {
      red: "红色",
      pink: "粉色",
      coral: "珊瑚色",
      peach: "蜜桃色",
      orange: "橙色",
      brown: "棕色",
      nude: "裸色",
      mauve: "豆沙紫",
      purple: "紫色",
      berry: "莓果色",
      rose: "玫瑰色",
      bronze: "古铜色",
      gold: "金色",
      champagne: "香槟色",
      neutral: "中性色",
      unknown: "未知",
    },
    colorSources: {
      manufacturer_provided: "品牌提供色卡",
      source_derived_approximate: "来源估算色值",
      manual_estimate: "人工估算",
      synthetic: "合成测试数据",
      unknown: "颜色未知",
    },
    syntheticCreator: "合成创作者",
    syntheticTutorial: "教程示例",
    footer: "BeautyMatch 是本地原型；目录内容必须具备可追溯的授权记录。",
  },
} as const;

type CatalogData = {
  creators: CatalogPage<CreatorRecord>;
  tutorials: CatalogPage<TutorialRecord>;
  products: CatalogPage<ProductRecord>;
  demo: SyntheticDemoCatalog;
};

export default function CatalogBrowser() {
  const { locale, setLocale } = useLocale();
  const [catalog, setCatalog] = useState<CatalogData | null>(null);
  const [error, setError] = useState(false);
  const [budgetDraft, setBudgetDraft] = useState("");
  const [budget, setBudget] = useState("");
  const [currency, setCurrency] = useState("USD");
  const copyForLocale = copy[locale];

  useEffect(() => {
    const controller = new AbortController();
    const localeParam = `locale=${locale}`;
    const budgetParams =
      budget && Number.isFinite(Number(budget)) && Number(budget) > 0
        ? `&max_price=${encodeURIComponent(budget)}&currency=${currency}`
        : "";
    const endpoints = [
      `${API_BASE_URL}/catalog/creators?limit=20&${localeParam}`,
      `${API_BASE_URL}/catalog/tutorials?limit=20&${localeParam}`,
      `${API_BASE_URL}/catalog/products?limit=20&${localeParam}${budgetParams}`,
      `${API_BASE_URL}/recommendations/demo-candidates`,
    ];

    async function loadCatalog() {
      try {
        const responses = await Promise.all(
          endpoints.map((endpoint) =>
            fetch(endpoint, { cache: "no-store", signal: controller.signal }),
          ),
        );
        if (responses.some((response) => !response.ok)) {
          throw new Error("Catalog request failed.");
        }
        const [creators, tutorials, products, demo] = await Promise.all(
          responses.map((response) => response.json()),
        );
        setCatalog({ creators, tutorials, products, demo });
      } catch {
        if (!controller.signal.aborted) setError(true);
      }
    }

    void loadCatalog();
    return () => controller.abort();
  }, [budget, currency, locale]);

  return (
    <main className="min-h-screen bg-[#fbf8f6] text-[#352824]">
      <header className="mx-auto flex w-full max-w-7xl items-center justify-between px-6 py-6 sm:px-10">
        <Link href="/" className="text-xl font-semibold tracking-tight text-[#6e3f45]">
          {copyForLocale.brand}
        </Link>
        <nav
          className="flex items-center gap-3 sm:gap-6"
          aria-label={copyForLocale.navigation}
        >
          <Link href="/" className="text-sm font-medium text-[#695c56] hover:text-[#9b5b63]">
            {copyForLocale.back}
          </Link>
          <Link
            href="/analysis"
            className="hidden text-sm font-medium text-[#695c56] hover:text-[#9b5b63] sm:inline"
          >
            {copyForLocale.analysis}
          </Link>
          <button
            type="button"
            onClick={() => setLocale(locale === "en" ? "zh" : "en")}
            className="rounded-full border border-[#e7d9d3] px-4 py-2 text-sm font-medium text-[#695c56] transition hover:border-[#c89a91]"
            aria-label={`Switch language to ${copyForLocale.language}`}
          >
            {copyForLocale.language}
          </button>
        </nav>
      </header>

      <section className="mx-auto max-w-7xl px-6 pb-10 pt-8 sm:px-10 sm:pt-12">
        <p className="text-xs font-semibold tracking-[0.2em] text-[#a56f69]">
          {copyForLocale.directoryEyebrow}
        </p>
        <h1 className="mt-4 max-w-3xl text-4xl font-semibold leading-tight tracking-tight text-[#382825] sm:text-5xl">
          {copyForLocale.title}
        </h1>
        <p className="mt-5 max-w-3xl text-base leading-8 text-[#756661]">
          {copyForLocale.intro}
        </p>
        {error && (
          <p role="alert" className="mt-6 rounded-2xl bg-[#f7e8e4] p-4 text-sm text-[#8b3f42]">
            {copyForLocale.loadError}
          </p>
        )}
        {!catalog && !error && (
          <p role="status" className="mt-6 text-sm text-[#756661]">
            {copyForLocale.loading}
          </p>
        )}
      </section>

      {catalog && (
        <div className="mx-auto grid max-w-7xl gap-8 px-6 pb-16 sm:px-10">
          <CatalogSection title={copyForLocale.creators} count={catalog.creators.total}>
            {catalog.creators.items.length === 0 ? (
              <EmptyState>{copyForLocale.noCreators}</EmptyState>
            ) : (
              <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
                {catalog.creators.items.map((creator) => (
                  <article key={creator.id} className={cardClass}>
                    <h3 className="text-lg font-semibold text-[#463430]">
                      {creator.display_name}
                    </h3>
                    <p className="mt-2 text-sm leading-6 text-[#756661]">
                      {creator.bio}
                    </p>
                    <p className="mt-4 text-xs text-[#8b7b74]">
                      {copyForLocale.source}: {sourceLabel(creator.data_source, copyForLocale)}
                    </p>
                    {creator.public_url && (
                      <ExternalLink href={creator.public_url}>
                        {copyForLocale.visitProfile}
                      </ExternalLink>
                    )}
                  </article>
                ))}
              </div>
            )}
          </CatalogSection>

          <CatalogSection title={copyForLocale.tutorials} count={catalog.tutorials.total}>
            {catalog.tutorials.items.length === 0 ? (
              <EmptyState>{copyForLocale.noTutorials}</EmptyState>
            ) : (
              <div className="grid gap-4 md:grid-cols-2">
                {catalog.tutorials.items.map((tutorial) => (
                  <article key={tutorial.id} className={cardClass}>
                    <p className="text-xs font-medium text-[#a56f69]">
                      {tutorial.creator_display_name}
                    </p>
                    <h3 className="mt-2 text-lg font-semibold text-[#463430]">
                      {tutorial.title}
                    </h3>
                    <p className="mt-2 text-sm leading-6 text-[#756661]">
                      {tutorial.description}
                    </p>
                    <p className="mt-3 text-xs text-[#8b7b74]">
                      {copyForLocale.styles}: {tutorial.makeup_style_tags.map((style) => styleLabel(style, copyForLocale)).join(" · ")}
                    </p>
                    <ExternalLink href={tutorial.canonical_url}>
                      {copyForLocale.watchTutorial}
                    </ExternalLink>
                  </article>
                ))}
              </div>
            )}
          </CatalogSection>

          <CatalogSection title={copyForLocale.products} count={catalog.products.total}>
            <form
              className="mb-5 flex flex-wrap items-end gap-3 rounded-2xl bg-white p-4"
              onSubmit={(event) => {
                event.preventDefault();
                setBudget(budgetDraft);
              }}
            >
              <label className="grid gap-1 text-xs font-medium text-[#695c56]">
                {copyForLocale.maxPrice}
                <input
                  type="number"
                  min="0.01"
                  step="0.01"
                  inputMode="decimal"
                  value={budgetDraft}
                  onChange={(event) => setBudgetDraft(event.target.value)}
                  className="min-h-10 rounded-xl border border-[#e7d9d3] px-3 text-sm text-[#352824]"
                />
              </label>
              <label className="grid gap-1 text-xs font-medium text-[#695c56]">
                {copyForLocale.currency}
                <select
                  value={currency}
                  onChange={(event) => setCurrency(event.target.value)}
                  className="min-h-10 rounded-xl border border-[#e7d9d3] bg-white px-3 text-sm text-[#352824]"
                >
                  {["USD", "CNY", "EUR", "GBP", "JPY", "AUD", "CAD", "HKD", "KRW", "SGD"].map(
                    (code) => (
                      <option key={code} value={code}>
                        {code}
                      </option>
                    ),
                  )}
                </select>
              </label>
              <button
                type="submit"
                className="min-h-10 rounded-xl bg-[#75474c] px-4 text-sm font-semibold text-white hover:bg-[#60383d]"
              >
                {copyForLocale.applyBudget}
              </button>
              {budget && (
                <button
                  type="button"
                  onClick={() => {
                    setBudget("");
                    setBudgetDraft("");
                  }}
                  className="min-h-10 rounded-xl border border-[#d9c4bb] px-4 text-sm font-medium text-[#75474c]"
                >
                  {copyForLocale.clearBudget}
                </button>
              )}
            </form>
            {catalog.products.items.length === 0 ? (
              <EmptyState>
                {budget ? copyForLocale.noProductsUnderBudget : copyForLocale.noProducts}
              </EmptyState>
            ) : (
              <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
                {catalog.products.items.map((product) => (
                  <article key={product.id} className={cardClass}>
                    <p className="text-xs font-medium text-[#a56f69]">
                      {product.brand} · {categoryLabel(product.category, copyForLocale)}
                    </p>
                    <h3 className="mt-2 text-lg font-semibold text-[#463430]">
                      {product.name}
                    </h3>
                    {product.shade && (
                      <p className="mt-2 text-sm text-[#756661]">
                        {copyForLocale.shade}: {product.shade}
                      </p>
                    )}
                    {product.feature_profile && (
                      <div className="mt-3 space-y-2 text-sm text-[#756661]">
                        {product.feature_profile.shade_code && (
                          <p>
                            {copyForLocale.shadeCode}:{" "}
                            {product.feature_profile.shade_code}
                          </p>
                        )}
                        {product.feature_profile.representative_color.hex && (
                          <p className="flex items-center gap-2">
                            <span
                              aria-hidden="true"
                              className="inline-block h-5 w-5 rounded-full border border-[#d9c4bb]"
                              style={{
                                backgroundColor:
                                  product.feature_profile.representative_color.hex,
                              }}
                            />
                            {copyForLocale.color}:{" "}
                            {product.feature_profile.representative_color.hex}
                            {product.feature_profile.representative_color.color_family !==
                              "unknown" &&
                              ` · ${
                                copyForLocale.colorFamilies[
                                  product.feature_profile.representative_color
                                    .color_family
                                ]
                              }`}
                          </p>
                        )}
                        {product.feature_profile.finish_tags.length > 0 && (
                          <p>
                            {copyForLocale.finish}:{" "}
                            {product.feature_profile.finish_tags
                              .map((tag) => copyForLocale.finishTags[tag])
                              .join(" · ")}
                          </p>
                        )}
                        {product.feature_profile.texture_tags.length > 0 && (
                          <p>
                            {copyForLocale.texture}:{" "}
                            {product.feature_profile.texture_tags
                              .map((tag) => copyForLocale.textureTags[tag])
                              .join(" · ")}
                          </p>
                        )}
                        {product.feature_profile.makeup_style_tags.length > 0 && (
                          <p>
                            {copyForLocale.styles}:{" "}
                            {product.feature_profile.makeup_style_tags
                              .map((style) => styleLabel(style, copyForLocale))
                              .join(" · ")}
                          </p>
                        )}
                        {product.feature_profile.representative_color.source !==
                          "unknown" && (
                          <p className="text-xs text-[#8b7b74]">
                            {
                              copyForLocale.colorSources[
                                product.feature_profile.representative_color.source
                              ]
                            }
                            . {copyForLocale.colorEstimateNote}
                          </p>
                        )}
                      </div>
                    )}
                    {product.reference_prices.length > 0 ? (
                      <div className="mt-4 space-y-2 border-t border-[#eee5e0] pt-3">
                        {product.reference_prices.map((price) => (
                          <p
                            key={`${product.id}-${price.currency}-${price.observed_at}`}
                            className="text-sm text-[#695c56]"
                          >
                            {copyForLocale.referencePrice}:{" "}
                            {new Intl.NumberFormat(locale === "zh" ? "zh-CN" : "en-US", {
                              style: "currency",
                              currency: price.currency,
                            }).format(Number(price.amount))}
                            <span className="block text-xs text-[#8b7b74]">
                              {copyForLocale.priceSource}:{" "}
                              <ExternalLink href={price.source_url}>
                                {price.source_name}
                              </ExternalLink>{" "}
                              ·{" "}
                              {copyForLocale.observedAt}:{" "}
                              {new Date(price.observed_at).toLocaleDateString(
                                locale === "zh" ? "zh-CN" : "en-US",
                              )}
                            </span>
                          </p>
                        ))}
                      </div>
                    ) : (
                      <p className="mt-3 text-xs text-[#8b7b74]">
                        {copyForLocale.noPrices}
                      </p>
                    )}
                    {product.shopping_links.map((link) => (
                      <div key={`${product.id}-${link.merchant}-${link.region}`}>
                        <ExternalLink href={link.url}>
                          {copyForLocale.shop} · {link.merchant}
                        </ExternalLink>
                        {link.last_checked_at && (
                          <p className="text-xs text-[#8b7b74]">
                            {copyForLocale.checked}:{" "}
                            {new Date(link.last_checked_at).toLocaleDateString(
                              locale === "zh" ? "zh-CN" : "en-US",
                            )}
                          </p>
                        )}
                      </div>
                    ))}
                    {product.alternatives.map((alternative) => (
                      <p
                        key={`${product.id}-${alternative.id}`}
                        className="mt-3 text-xs leading-5 text-[#756661]"
                      >
                        {copyForLocale.alternative}: {alternative.brand} {alternative.name}.{" "}
                        {alternative.rationale}
                      </p>
                    ))}
                  </article>
                ))}
              </div>
            )}
            <p className="mt-4 text-xs leading-6 text-[#8b7b74]">
              {copyForLocale.directoryNote}
            </p>
          </CatalogSection>

          <section className="rounded-3xl border border-[#eadbd4] bg-white p-6 sm:p-8">
            <div className="flex flex-wrap items-start justify-between gap-4">
              <div>
                <h2 className="text-xl font-semibold text-[#463430]">
                  {copyForLocale.syntheticTitle}
                </h2>
                <p className="mt-2 max-w-3xl text-sm leading-6 text-[#756661]">
                  {copyForLocale.syntheticNote}
                </p>
              </div>
              <span className="rounded-full bg-[#f4ece7] px-3 py-1 text-xs font-semibold text-[#75474c]">
                {copyForLocale.syntheticBadge}
              </span>
            </div>
            <p className="mt-4 text-xs text-[#8b7b74]">
              {catalog.demo.creator_count} {copyForLocale.creatorCount} ·{" "}
              {catalog.demo.tutorial_count} {copyForLocale.tutorialCount}
            </p>
            <div className="mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
              {catalog.demo.tutorials.slice(0, 6).map((tutorial) => (
                <article
                  key={tutorial.tutorial_id}
                  className="rounded-2xl bg-[#fdfbf9] p-4"
                >
                  <p className="text-xs text-[#a56f69]">
                    {syntheticCreatorLabel(tutorial.creator_id, copyForLocale)}
                  </p>
                  <p className="mt-2 text-sm font-medium text-[#463430]">
                    {styleLabel(tutorial.makeup_style_tags[0] ?? "natural", copyForLocale)}{" "}
                    {copyForLocale.syntheticTutorial}
                  </p>
                  <p className="mt-2 text-xs text-[#8b7b74]">
                    {tutorial.data_source === "synthetic" && tutorial.is_synthetic
                      ? copyForLocale.syntheticBadge
                      : ""}
                  </p>
                </article>
              ))}
            </div>
          </section>
        </div>
      )}

      <footer className="mx-auto max-w-7xl px-6 py-8 text-center text-xs leading-6 text-[#8b7b74] sm:px-10">
        {copyForLocale.footer}
      </footer>
    </main>
  );
}

const cardClass = "rounded-3xl border border-[#eee5e0] bg-white p-6";

function CatalogSection({
  title,
  count,
  children,
}: {
  title: string;
  count: number;
  children: React.ReactNode;
}) {
  return (
    <section className="rounded-3xl bg-[#f4ece7] p-5 sm:p-7">
      <div className="mb-5 flex items-center justify-between gap-4">
        <h2 className="text-2xl font-semibold text-[#463430]">{title}</h2>
        <span className="rounded-full bg-white px-3 py-1 text-xs text-[#756661]">
          {count}
        </span>
      </div>
      {children}
    </section>
  );
}

function EmptyState({ children }: { children: React.ReactNode }) {
  return (
    <p className="rounded-2xl border border-dashed border-[#d9c4bb] bg-white/70 px-5 py-6 text-sm leading-6 text-[#756661]">
      {children}
    </p>
  );
}

function ExternalLink({ href, children }: { href: string; children: React.ReactNode }) {
  return (
    <a
      href={href}
      target="_blank"
      rel="noopener noreferrer"
      className="mt-4 inline-flex text-sm font-semibold text-[#75474c] underline decoration-[#c89a91] underline-offset-4 hover:text-[#60383d]"
    >
      {children}
    </a>
  );
}

function styleLabel(style: MakeupStyle, dictionary: (typeof copy)["en"] | (typeof copy)["zh"]) {
  return dictionary[style];
}

function categoryLabel(
  category: ProductRecord["category"],
  dictionary: (typeof copy)["en"] | (typeof copy)["zh"],
) {
  return dictionary[category];
}

function sourceLabel(
  source: CreatorRecord["data_source"],
  dictionary: (typeof copy)["en"] | (typeof copy)["zh"],
) {
  if (source === "creator_submitted") return dictionary.sourceCreator;
  if (source === "youtube_data_api") return dictionary.sourceYoutube;
  return dictionary.sourceEditorial;
}

function syntheticCreatorLabel(
  creatorId: string,
  dictionary: (typeof copy)["en"] | (typeof copy)["zh"],
) {
  const number = creatorId.match(/\d+$/)?.[0] ?? "";
  return `${dictionary.syntheticCreator} ${number}`;
}
