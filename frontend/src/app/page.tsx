"use client";

import Link from "next/link";

import { useLocale } from "@/components/locale-provider";

const copy = {
  en: {
    nav: "BeautyMatch",
    navAbout: "How it works",
    catalog: "Catalog",
    signIn: "Member access soon",
    eyebrow: "BEAUTY, MATCHED TO YOU",
    title: "Makeup inspiration that starts with you.",
    intro:
      "Explore makeup ideas, creators, and products guided by your preferences and makeup-relevant facial features.",
    primary: "Try facial feature analysis",
    catalogCta: "Explore the catalog",
    secondary: "For your eyes only",
    stepLabel: "A thoughtful three-step experience",
    steps: [
      {
        number: "01",
        title: "Understand your features",
        text: "With your consent, a selfie can help estimate visible makeup-relevant features. Your image is not used to identify you.",
      },
      {
        number: "02",
        title: "Choose your style",
        text: "Tell us what you feel like wearing, from natural and neutral to party-ready or cute.",
      },
      {
        number: "03",
        title: "Find your inspiration",
        text: "Discover explainable creator, tutorial, and product matches, with options that fit your budget.",
      },
    ],
    noteTitle: "Built with care",
    note:
      "BeautyMatch does not rate attractiveness, recognize identity, or classify seasonal personal color. Recommendations are guidance, not guarantees.",
    footer:
      "A student project in progress · The authorized creator and product catalog is currently empty; matching examples are synthetic.",
    language: "中文",
  },
  zh: {
    nav: "BeautyMatch",
    navAbout: "了解流程",
    catalog: "美妆目录",
    signIn: "会员功能开发中",
    eyebrow: "发现适合你的美妆灵感",
    title: "从了解自己开始，找到心仪妆容。",
    intro:
      "结合你的偏好与和妆容相关的可见面部特征，探索美妆灵感、创作者与产品。",
    primary: "体验面部特征分析",
    catalogCta: "浏览美妆目录",
    secondary: "尊重你的隐私",
    stepLabel: "贴心的三步体验",
    steps: [
      {
        number: "01",
        title: "了解面部特征",
        text: "经你同意后，系统可通过自拍估计与妆容相关的可见特征，不会用于识别你的身份。",
      },
      {
        number: "02",
        title: "选择喜欢的风格",
        text: "告诉我们你今天想尝试的妆容：自然、柔和、中性、派对或可爱风格。",
      },
      {
        number: "03",
        title: "发现专属灵感",
        text: "查看清晰可解释的博主、教程与产品匹配，并按预算探索不同选择。",
      },
    ],
    noteTitle: "以负责任的方式打造",
    note:
      "BeautyMatch 不评判颜值、不识别身份，也不进行季节型个人色彩分类。推荐仅供参考，并非效果保证。",
    footer:
      "本科毕业设计开发中 · 当前已授权的创作者与产品目录为空；匹配示例为合成数据。",
    language: "English",
  },
};

export default function Home() {
  const { locale, setLocale } = useLocale();
  const content = copy[locale];

  return (
    <main className="min-h-screen overflow-hidden bg-[#fbf8f6] text-[#352824]">
      <header className="mx-auto flex w-full max-w-7xl items-center justify-between px-6 py-6 sm:px-10">
        <a
          href="#top"
          className="text-xl font-semibold tracking-tight text-[#6e3f45]"
          aria-label={locale === "en" ? "BeautyMatch home" : "BeautyMatch 首页"}
        >
          {content.nav}
        </a>
        <nav
          className="flex items-center gap-3 sm:gap-7"
          aria-label={locale === "en" ? "Main navigation" : "主导航"}
        >
          <a
            href="/analysis"
            className="hidden text-sm font-medium text-[#695c56] transition hover:text-[#9b5b63] sm:inline"
          >
            {content.navAbout}
          </a>
          <Link
            href="/catalog"
            className="hidden text-sm font-medium text-[#695c56] transition hover:text-[#9b5b63] sm:inline"
          >
            {content.catalog}
          </Link>
          <button
            type="button"
            onClick={() => setLocale(locale === "en" ? "zh" : "en")}
            className="rounded-full border border-[#e7d9d3] px-4 py-2 text-sm font-medium text-[#695c56] transition hover:border-[#c89a91]"
            aria-label={`Switch language to ${content.language}`}
          >
            {content.language}
          </button>
          <a
            href="#how-it-works"
            className="rounded-full bg-[#75474c] px-4 py-2 text-sm font-medium text-white transition hover:bg-[#60383d]"
          >
            {content.signIn}
          </a>
        </nav>
      </header>

      <section
        id="top"
        className="mx-auto grid w-full max-w-7xl items-center gap-12 px-6 pb-20 pt-12 sm:px-10 sm:pb-28 sm:pt-20 lg:grid-cols-[1.05fr_0.95fr]"
      >
        <div className="max-w-2xl">
          <p className="mb-5 text-xs font-semibold tracking-[0.22em] text-[#a56f69]">
            {content.eyebrow}
          </p>
          <h1 className="text-4xl font-semibold leading-[1.12] tracking-tight text-[#382825] sm:text-6xl">
            {content.title}
          </h1>
          <p className="mt-6 max-w-xl text-base leading-8 text-[#756661] sm:text-lg">
            {content.intro}
          </p>
          <div className="mt-9 flex flex-wrap items-center gap-4">
            <Link
              href="/analysis"
              className="rounded-full bg-[#75474c] px-6 py-3 text-sm font-semibold text-white shadow-sm transition hover:bg-[#60383d]"
            >
              {content.primary}
            </Link>
            <Link
              href="/catalog"
              className="rounded-full border border-[#d9c4bb] px-6 py-3 text-sm font-semibold text-[#75474c] transition hover:border-[#c89a91]"
            >
              {content.catalogCta}
            </Link>
            <span className="text-sm text-[#8b7b74]">{content.secondary}</span>
          </div>
        </div>

        <div
          className="relative mx-auto flex aspect-square w-full max-w-[440px] items-center justify-center rounded-full bg-[#f0e2dc] p-8 sm:p-12"
          aria-hidden="true"
        >
          <div className="absolute inset-5 rounded-full border border-[#d9c4bb]" />
          <div className="absolute inset-10 rounded-full border border-[#dfcec7]" />
          <div className="relative flex h-full w-full items-center justify-center rounded-full bg-[#e6d1c7]">
            <div className="absolute left-[22%] top-[23%] h-24 w-24 rounded-full bg-[#f5e9e3] blur-sm sm:h-32 sm:w-32" />
            <div className="absolute bottom-[18%] right-[18%] h-32 w-32 rounded-full bg-[#d2aaa0] blur-sm sm:h-44 sm:w-44" />
            <div className="relative max-w-[230px] text-center text-sm font-medium leading-7 text-[#75474c]">
              {locale === "en"
                ? "Your features. Your style. Your choices."
                : "你的特征 · 你的风格 · 你的选择"}
            </div>
          </div>
        </div>
      </section>

      <section id="how-it-works" className="bg-white px-6 py-20 sm:px-10 sm:py-24">
        <div className="mx-auto max-w-7xl">
          <p className="text-xs font-semibold tracking-[0.2em] text-[#a56f69]">
            {content.stepLabel}
          </p>
          <div className="mt-8 grid gap-5 md:grid-cols-3">
            {content.steps.map((step) => (
              <article
                key={step.number}
                className="rounded-3xl border border-[#eee5e0] bg-[#fdfbf9] p-7 sm:p-8"
              >
                <p className="text-sm font-semibold tracking-widest text-[#b77d75]">
                  {step.number}
                </p>
                <h2 className="mt-5 text-xl font-semibold text-[#463430]">
                  {step.title}
                </h2>
                <p className="mt-3 text-sm leading-7 text-[#796b66]">{step.text}</p>
              </article>
            ))}
          </div>
          <aside className="mt-8 rounded-3xl bg-[#f4ece7] px-6 py-6 sm:px-8">
            <h2 className="font-semibold text-[#5f3d3d]">{content.noteTitle}</h2>
            <p className="mt-2 max-w-4xl text-sm leading-7 text-[#756661]">
              {content.note}
            </p>
          </aside>
        </div>
      </section>

      <footer className="mx-auto max-w-7xl px-6 py-8 text-center text-xs leading-6 text-[#8b7b74] sm:px-10">
        {content.footer}
      </footer>
    </main>
  );
}
