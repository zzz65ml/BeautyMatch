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

test("authorized real-face analysis is shown, corrected, persisted, and deleted", async ({ page }) => {
  const imagePath = process.env.BEAUTYMATCH_REAL_FACE_IMAGE;
  test.skip(
    !imagePath ||
      process.env.BEAUTYMATCH_REAL_FACE_CONSENT !== "1" ||
      !fs.existsSync(imagePath),
    "Blocked: set BEAUTYMATCH_REAL_FACE_IMAGE and confirm permission with BEAUTYMATCH_REAL_FACE_CONSENT=1.",
  );
  if (!imagePath) return;

  await page.goto("/analysis");
  await page.getByRole("checkbox").check();
  await page.locator("#selfie").setInputFiles(imagePath);
  await page.getByRole("button", { name: "Validate photo" }).click();
  await expect(page.getByRole("status")).toContainText("Photo passed validation.", {
    timeout: 60_000,
  });

  const analysisResponse = page.waitForResponse(
    (response) =>
      response.url().endsWith("/analysis/face") &&
      response.request().method() === "POST",
  );
  await page.getByRole("button", { name: "Start facial analysis" }).click();
  const response = await analysisResponse;
  expect(response.status()).toBe(200);
  const result = await response.json();
  expect(result.landmarks).toHaveLength(478);
  expect(result.profile.colors.skin.status).toBe("estimated");
  expect(result.profile.colors.eyes.status).toBe("estimated");

  await expect(page.getByRole("heading", { name: "Your analysis at a glance" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Face map" })).toBeVisible();
  await expect(page.getByRole("img", { name: "Detected face landmarks" })).toBeVisible();
  await expect(page.getByText(/\d+\.\d%/).first()).toBeVisible();
  await expect(page.getByRole("heading", { name: "Estimated image colors" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "Makeup color ideas" })).toBeVisible();
  await page.getByText("Advanced technical details").click();
  await expect(page.getByText("Face length / width").first()).toBeVisible();

  await page.getByLabel("Left eyelid").selectOption("Double eyelid");
  await page.getByRole("button", { name: "Save corrections" }).click();
  await expect(
    page.getByRole("status").filter({ hasText: "Your corrections were saved." }),
  ).toBeVisible();

  const recommendationResponse = page.waitForResponse(
    (response) =>
      response.url().endsWith("/recommendations/match") &&
      response.request().method() === "POST",
  );
  await page.getByLabel("Choose a makeup style").selectOption("party");
  await page.getByRole("button", { name: "Find matching tutorials" }).click();
  const matchingResponse = await recommendationResponse;
  expect(matchingResponse.status()).toBe(200);
  const matching = await matchingResponse.json();
  expect(matching.profile_schema_version).toBe("2.0");
  expect(matching.selected_style).toBe("party");
  expect(matching.recommendations.length).toBeLessThanOrEqual(5);
  await expect(page.getByText("Synthetic demo").first()).toBeVisible();
  await expect(page.getByText(/Overall match/).first()).toBeVisible();

  await page.setViewportSize({ width: 390, height: 844 });
  const hasHorizontalOverflow = await page.evaluate(
    () => document.documentElement.scrollWidth > document.documentElement.clientWidth,
  );
  expect(hasHorizontalOverflow).toBe(false);
  await page.setViewportSize({ width: 1280, height: 900 });

  const persisted = await page.evaluate(async (analysisId: string) => {
    const response = await fetch(
      `http://127.0.0.1:8000/api/v1/analysis/${analysisId}`,
      { credentials: "include" },
    );
    return response.json();
  }, result.id);
  expect(persisted.profile.categories.left_eyelid_type).toBe("Double eyelid");

  await page.getByRole("button", { name: "中文" }).click();
  await expect(page.getByRole("heading", { name: "分析结果一览" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "面部特征图" })).toBeVisible();
  await expect(page.getByRole("heading", { name: "个性化妆容教程匹配" })).toBeVisible();
  await expect(page.getByText("合成示例").first()).toBeVisible();

  await page.getByRole("button", { name: "删除已保存报告" }).click();
  await expect(
    page.getByRole("status").filter({ hasText: "已删除保存的报告。" }),
  ).toBeVisible();
  await expect(page.getByRole("heading", { name: "分析结果一览" })).toHaveCount(0);
  const deletedLookup = await page.evaluate(async (analysisId: string) => {
    const response = await fetch(
      `http://127.0.0.1:8000/api/v1/analysis/${analysisId}`,
      { credentials: "include" },
    );
    return response.status;
  }, result.id);
  expect(deletedLookup).toBe(404);
});
