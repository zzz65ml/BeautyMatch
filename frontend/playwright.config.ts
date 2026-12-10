import { defineConfig, devices } from "@playwright/test";
import { randomBytes } from "node:crypto";
import path from "node:path";

const root = path.resolve(__dirname, "..");
const backendDirectory = path.join(root, "backend");
const backendPython = path.join(backendDirectory, ".venv", "Scripts", "python.exe");
const backendModel = path.join(backendDirectory, "models", "face_landmarker.task");

export default defineConfig({
  testDir: "./tests/e2e",
  fullyParallel: false,
  reporter: "list",
  timeout: 90_000,
  expect: { timeout: 10_000 },
  use: {
    baseURL: "http://127.0.0.1:3000",
    trace: "retain-on-failure",
  },
  projects: [{ name: "chromium", use: { ...devices["Desktop Chrome"] } }],
  webServer: [
    {
      command: `"${backendPython}" -m uvicorn app.main:app --host 127.0.0.1 --port 8000`,
      cwd: backendDirectory,
      url: "http://127.0.0.1:8000/api/v1/health",
      reuseExistingServer: !process.env.CI,
      timeout: 60_000,
      env: {
        APP_ENV: "development",
        SESSION_SECRET: randomBytes(32).toString("hex"),
        FRONTEND_ORIGINS: "http://127.0.0.1:3000",
        DATABASE_URL:
          process.env.TEST_DATABASE_URL ??
          process.env.DATABASE_URL ??
          "sqlite:///:memory:",
        FACE_LANDMARKER_MODEL_PATH: backendModel,
      },
    },
    {
      command: "npm run dev",
      cwd: path.join(root, "frontend"),
      url: "http://127.0.0.1:3000/analysis",
      reuseExistingServer: !process.env.CI,
      timeout: 120_000,
      env: {
        NEXT_PUBLIC_API_BASE_URL: "/api/v1",
        BEAUTYMATCH_API_ORIGIN: "http://127.0.0.1:8000",
      },
    },
  ],
});
