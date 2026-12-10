import { expect, test } from "@playwright/test";
import fs from "node:fs";
import type { Page } from "@playwright/test";

async function createGeometricScene(page: Page): Promise<Buffer> {
  const pngBase64 = await page.evaluate(async () => {
    const canvas = document.createElement("canvas");
    canvas.width = 512;
    canvas.height = 512;
    const context = canvas.getContext("2d");
    if (!context) throw new Error("Canvas is unavailable.");
    context.fillStyle = "#bfc4c8";
    context.fillRect(0, 0, canvas.width, canvas.height);
    for (let y = 0; y < 512; y += 16) {
      for (let x = 0; x < 512; x += 16) {
        context.fillStyle = (x / 16 + y / 16) % 2 === 0 ? "#535b63" : "#e4d8c8";
        context.fillRect(x, y, 16, 16);
      }
    }
    context.fillStyle = "#d75428";
    context.fillRect(30, 120, 70, 260);
    context.fillStyle = "#2776bc";
    context.fillRect(410, 95, 55, 300);
    const blob = await new Promise<Blob>((resolve, reject) =>
      canvas.toBlob(
        (value) => value ? resolve(value) : reject(new Error("PNG encode failed.")),
        "image/png",
      ),
    );
    return await new Promise<string>((resolve, reject) => {
      const reader = new FileReader();
      reader.onload = () => resolve(String(reader.result).split(",")[1]);
      reader.onerror = () => reject(new Error("PNG read failed."));
      reader.readAsDataURL(blob);
    });
  });
  return Buffer.from(pngBase64, "base64");
}

test("consent, selfie preview, and real backend validation are connected", async ({ page }) => {
  await page.goto("/analysis");
  await expect(page.getByRole("heading", { name: "Your makeup feature report" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Validate photo" })).toBeDisabled();

  await page.getByRole("checkbox").check();
  await page.locator("#selfie").setInputFiles({
    name: "geometric-scene.png",
    mimeType: "image/png",
    buffer: await createGeometricScene(page),
  });
  await expect(page.getByRole("img", { name: "Photo preview" })).toBeVisible();
  await page.getByRole("button", { name: "Validate photo" }).click();
  await expect(page.getByRole("alert").filter({ hasText: "No face was detected." })).toContainText(
    "No face was detected. Use a clear, front-facing selfie.",
    { timeout: 60_000 },
  );
  await page.getByRole("button", { name: "中文" }).click();
  await expect(page.getByRole("heading", { name: "你的面部特征分析报告" })).toBeVisible();
  await expect(
    page.locator("div[role='alert']").filter({ hasText: "未检测到人脸。" }),
  ).toContainText("未检测到人脸。请使用清晰、正对镜头的自拍。");
  await page.getByRole("button", { name: "English" }).click();
  await expect(page.getByRole("heading", { name: "Your makeup feature report" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Analysis report" })).toHaveCount(0);
});

test("language selection persists across refreshes and page navigation", async ({ page }) => {
  await page.goto("/");
  await expect(
    page.getByRole("heading", { name: "Makeup inspiration that starts with you." }),
  ).toBeVisible();
  await page.getByRole("button", { name: "中文" }).click();
  await expect(
    page.getByRole("heading", { name: "从了解自己开始，找到心仪妆容。" }),
  ).toBeVisible();
  await expect(page.locator("html")).toHaveAttribute("lang", "zh-CN");
  await page.reload();
  await expect(
    page.getByRole("heading", { name: "从了解自己开始，找到心仪妆容。" }),
  ).toBeVisible();

  await page.getByRole("link", { name: "体验面部特征分析" }).click();
  await expect(page.getByRole("heading", { name: "你的面部特征分析报告" })).toBeVisible();
  await page.getByRole("button", { name: "English" }).click();
  await expect(page.getByRole("heading", { name: "Your makeup feature report" })).toBeVisible();
  await page.getByRole("link", { name: "Home" }).click();
  await expect(
    page.getByRole("heading", { name: "Makeup inspiration that starts with you." }),
  ).toBeVisible();
  await page.getByRole("link", { name: "Explore the catalog" }).click();
  await expect(
    page.getByRole("heading", { name: "Explore creators, tutorials, and products." }),
  ).toBeVisible();
  await page.getByRole("button", { name: "中文" }).click();
  await expect(page.getByRole("heading", { name: "探索创作者、教程与产品。" })).toBeVisible();
  await page.reload();
  await expect(page.getByRole("heading", { name: "探索创作者、教程与产品。" })).toBeVisible();
});

test("catalog supports bilingual browsing, sourced prices, and a currency-specific budget", async ({
  page,
}) => {
  let productQuery = new URLSearchParams();
  await page.route("**/catalog/creators**", (route) =>
    route.fulfill({
      json: { total: 0, limit: 20, offset: 0, items: [] },
    }),
  );
  await page.route("**/catalog/tutorials**", (route) =>
    route.fulfill({
      json: { total: 0, limit: 20, offset: 0, items: [] },
    }),
  );
  await page.route("**/catalog/products**", (route) => {
    productQuery = new URL(route.request().url()).searchParams;
    return route.fulfill({
      json: {
        total: 1,
        limit: 20,
        offset: 0,
        items: [
          {
            id: "local-product",
            brand: "Example Studio",
            name: "Sample Lip Color",
            category: "lipstick",
            shade: "Rose",
            locale: "en",
            tags: [],
            data_source: "editorial",
            source_url: "https://example.com/product",
            feature_profile: {
              schema_version: "1.0",
              shade_code: "R-01",
              representative_color: {
                source: "manual_estimate",
                hex: "#C06080",
                rgb: [192, 96, 128],
                lab: [52.98, 42.02, -0.02],
                color_family: "rose",
                source_url: null,
              },
              finish_tags: ["satin"],
              texture_tags: ["cream"],
              makeup_style_tags: ["natural"],
              compatibility_attributes: {
                documented_color_families: [],
                documented_facial_feature_claims: [],
                proposed_rules: [],
              },
              feature_availability: {},
              verification_status: "reviewed",
              last_verified_at: "2026-01-02T00:00:00Z",
            },
            shopping_links: [
              {
                merchant: "Example Shop",
                url: "https://shop.example.com/product",
                region: "US",
                last_checked_at: "2026-01-02T00:00:00Z",
              },
            ],
            reference_prices: [
              {
                amount: "12.50",
                currency: "USD",
                source_name: "Published price listing",
                source_url: "https://example.com/price",
                observed_at: "2026-01-02T00:00:00Z",
              },
            ],
            alternatives: [],
          },
        ],
      },
    });
  });
  await page.route("**/recommendations/demo-candidates", (route) =>
    route.fulfill({
      json: {
        dataset_version: "test",
        data_source: "synthetic",
        creator_count: 0,
        tutorial_count: 0,
        tutorials: [],
      },
    }),
  );

  await page.goto("/catalog");
  await expect(
    page.getByRole("heading", { name: "Explore creators, tutorials, and products." }),
  ).toBeVisible();
  await expect(page.getByText("Sample Lip Color")).toBeVisible();
  await expect(page.getByText("Representative color: #C06080 · Rose")).toBeVisible();
  await expect(page.getByText("Finish: Satin")).toBeVisible();
  await expect(page.getByText("Texture: Cream")).toBeVisible();
  await expect(page.getByText(/Last checked:/)).toBeVisible();
  await expect(
    page.getByText(/does not guarantee its appearance or shade match on skin/),
  ).toBeVisible();
  await expect(page.getByText("$12.50")).toBeVisible();
  await page.getByLabel("Maximum price").fill("15");
  await page.getByRole("button", { name: "Apply filter" }).click();
  await expect.poll(() => productQuery.get("max_price")).toBe("15");
  await expect.poll(() => productQuery.get("currency")).toBe("USD");

  await page.getByRole("button", { name: "中文" }).click();
  await expect(page.getByRole("heading", { name: "探索创作者、教程与产品。" })).toBeVisible();
  await expect(page.getByText("代表色: #C06080 · 玫瑰色")).toBeVisible();
  await expect(page.getByText("妆效: 缎光")).toBeVisible();
  await expect(page.getByText("质地: 霜状")).toBeVisible();
  await expect(page.getByText(/最近核查:/)).toBeVisible();
  await expect(page.getByText(/不保证实际上脸效果或与肤色的精确匹配/)).toBeVisible();
  await expect(page.getByText(/参考价格: US\$12\.50/)).toBeVisible();
  await expect.poll(() => productQuery.get("locale")).toBe("zh");

  await page.setViewportSize({ width: 390, height: 844 });
  expect(
    await page.evaluate(
      () => document.documentElement.scrollWidth > document.documentElement.clientWidth,
    ),
  ).toBe(false);
});

test("authorized real-face analysis is shown, corrected, persisted, and deleted", async ({ page }) => {
  const imagePath = process.env.BEAUTYMATCH_REAL_FACE_IMAGE;
  test.skip(
    !imagePath ||
      process.env.BEAUTYMATCH_REAL_FACE_CONSENT !== "1" ||
      !fs.existsSync(imagePath),
    "Blocked: set BEAUTYMATCH_REAL_FACE_IMAGE and confirm permission with BEAUTYMATCH_REAL_FACE_CONSENT=1.",
  );
  if (!imagePath) return;
  expect(
    (process.env.TEST_DATABASE_URL ?? process.env.DATABASE_URL ?? "").startsWith(
      "postgresql+psycopg://",
    ),
  ).toBe(true);

  await page.goto("/analysis");
  await page.getByRole("button", { name: "中文" }).click();
  await expect(page.getByRole("heading", { name: "你的面部特征分析报告" })).toBeVisible();
  await page.getByRole("checkbox").check();
  await page.locator("#selfie").setInputFiles(imagePath);
  await expect(page.getByRole("img", { name: "图片预览" })).toBeVisible();
  await page.getByRole("button", { name: "验证图片" }).click();
  await expect(page.getByRole("status")).toContainText("图片验证通过，可以开始分析。", {
    timeout: 60_000,
  });

  const analysisResponse = page.waitForResponse(
    (response) =>
      response.url().endsWith("/analysis/face") &&
      response.request().method() === "POST",
  );
  await page.getByRole("button", { name: "开始面部分析" }).click();
  const response = await analysisResponse;
  expect(response.status()).toBe(200);
  expect(new URL(response.url()).origin).toBe(new URL(page.url()).origin);
  const result = await response.json();
  expect(result.landmarks).toHaveLength(478);
  expect(result.profile.schema_version).toBe("2.0");
  expect(result.profile.colors.skin.status).toBe("estimated");
  expect(result.profile.colors.eyes.status).toBe("estimated");
  expect(result.profile.geometry.face_length_width_ratio.value).toEqual(expect.any(Number));
  expect(result.profile.feature_availability).toBeTruthy();
  expect(result.landmarks[0].x).toBeGreaterThanOrEqual(0);
  expect(result.landmarks[0].x).toBeLessThanOrEqual(1);

  await expect(page.getByRole("heading", { name: "分析结果一览" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "面部特征图" })).toBeVisible();
  await expect(page.getByRole("img", { name: "检测到的面部关键点" })).toBeVisible();
  await expect(page.getByText(/\d+\.\d%/).first()).toBeVisible();
  await expect(page.getByRole("heading", { name: "估计的图像颜色" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "美妆配色建议" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "个性化妆容教程匹配" })).toBeVisible();
  const reportText = await page.locator("body").innerText();
  expect(reportText).not.toContain("face_width_fraction");
  expect(reportText).not.toContain("image_lightness_midrange");
  await page.getByText("高级技术数据").click();
  await expect(page.getByText("脸长 / 脸宽").first()).toBeVisible();

  await page.getByLabel("左眼眼睑").selectOption("Double eyelid");
  await page.getByRole("button", { name: "保存修正" }).click();
  await expect(
    page.getByRole("status").filter({ hasText: "已保存你的修正。" }),
  ).toBeVisible();

  const recommendationResponse = page.waitForResponse(
    (response) =>
      response.url().endsWith("/recommendations/match") &&
      response.request().method() === "POST",
  );
  await page.getByLabel("选择妆容风格").selectOption("party");
  await page.getByRole("button", { name: "查找匹配教程" }).click();
  const matchingResponse = await recommendationResponse;
  expect(matchingResponse.status()).toBe(200);
  const matching = await matchingResponse.json();
  expect(matching.profile_schema_version).toBe("2.0");
  expect(matching.selected_style).toBe("party");
  expect(matching.recommendations.length).toBeLessThanOrEqual(5);
  await expect(page.getByText("合成示例").first()).toBeVisible();
  await expect(page.getByText(/综合匹配度/).first()).toBeVisible();

  await page.setViewportSize({ width: 390, height: 844 });
  const hasHorizontalOverflow = await page.evaluate(
    () => document.documentElement.scrollWidth > document.documentElement.clientWidth,
  );
  expect(hasHorizontalOverflow).toBe(false);
  await page.setViewportSize({ width: 1280, height: 900 });

  const persisted = await page.evaluate(async (analysisId: string) => {
    const response = await fetch(
      `/api/v1/analysis/${analysisId}`,
    );
    return response.json();
  }, result.id);
  expect(persisted.profile.categories.left_eyelid_type).toBe("Double eyelid");

  await page.getByRole("button", { name: "删除已保存报告" }).click();
  await expect(
    page.getByRole("status").filter({ hasText: "已删除保存的报告。" }),
  ).toBeVisible();
  await expect(page.getByRole("heading", { name: "分析结果一览" })).toHaveCount(0);
  const deletedLookup = await page.evaluate(async (analysisId: string) => {
    const response = await fetch(
      `/api/v1/analysis/${analysisId}`,
    );
    return response.status;
  }, result.id);
  expect(deletedLookup).toBe(404);

  await page.getByRole("link", { name: "返回首页" }).click();
  await expect(page.getByRole("heading", { name: "从了解自己开始，找到心仪妆容。" })).toBeVisible();
  await page.getByRole("link", { name: "浏览美妆目录" }).click();
  await expect(page.getByRole("heading", { name: "探索创作者、教程与产品。" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "产品" })).toBeVisible();
  await page.getByRole("button", { name: "English" }).click();
  await expect(
    page.getByRole("heading", { name: "Explore creators, tutorials, and products." }),
  ).toBeVisible();
  await expect(page.locator("html")).toHaveAttribute("lang", "en");
  await page.reload();
  await expect(
    page.getByRole("heading", { name: "Explore creators, tutorials, and products." }),
  ).toBeVisible();
});
