// Record the README media from the shipped index.html (optional tool, not needed to use the study).
//
// Needs Node >= 18, playwright-core and a Chromium or Chrome headless-shell binary. Nothing is
// downloaded: the page is opened through file:// in an offline context and any non-file request
// is aborted and reported as a failure, as are console errors and page errors.
//
//   NODE_PATH="$(npm root -g)" CHROMIUM_PATH=/path/to/chromium node tools/capture_media.mjs [FRAME_DIR]
//   python tools/make_gif.py FRAME_DIR docs/tour.gif
//
// FRAME_DIR defaults to .media-frames/ (git-ignored). The script also rewrites docs/detail.png.
// The page clock is faked and paused (page.clock), so the frame list does not depend on machine
// speed: frame 0 is taken right after pressing Play and each further frame advances the clock by
// exactly 100 ms (requestAnimationFrame then fires every 16 ms of page time).

import { createRequire } from "node:module";
import { mkdirSync, readdirSync, rmSync } from "node:fs";
import path from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";

const require = createRequire(import.meta.url);
const { chromium } = require("playwright-core");

const repo = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const frameDir = path.resolve(process.argv[2] || path.join(repo, ".media-frames"));
const pageUrl = pathToFileURL(path.join(repo, "index.html")).href;
const FRAMES = 80; // 8 s at 10 frames per second
const STEP_MS = 100;
const VIEWPORT = { width: 1040, height: 1000 };

mkdirSync(frameDir, { recursive: true });
for (const name of readdirSync(frameDir)) if (/^frame_\d+\.png$/.test(name)) rmSync(path.join(frameDir, name));

const browser = await chromium.launch({
  executablePath: process.env.CHROMIUM_PATH || undefined,
  headless: true,
  args: ["--no-sandbox"],
});
const problems = [];

async function openViewer() {
  const context = await browser.newContext({ viewport: VIEWPORT, deviceScaleFactor: 1, offline: true });
  await context.route("**/*", (route) => {
    const url = route.request().url();
    if (url.startsWith("file:")) return route.continue();
    problems.push("non-file request: " + url);
    return route.abort();
  });
  const page = await context.newPage();
  page.on("console", (m) => {
    if (m.type() === "error" || m.type() === "warning") problems.push(`console ${m.type()}: ${m.text()}`);
  });
  page.on("pageerror", (e) => problems.push("page error: " + e.message));
  await page.clock.install({ time: 0 });
  await page.goto(pageUrl);
  await page.clock.pauseAt(60000); // from here on, page time only moves with clock.runFor()
  return { context, page };
}

// 1. Tour: "Pitch motion", 50 rows/s, Play. Clip = 3D board and playback chart down to the tilt readout.
{
  const { context, page } = await openViewer();
  await page.click('#jump button[data-i="2600"]');
  await page.selectOption("#rate", "50");
  await page.click("#play");
  const top = await page.locator(".hero").evaluate((e) => e.getBoundingClientRect().top);
  const bottom = await page.locator("#angle").evaluate((e) => e.getBoundingClientRect().bottom);
  const clip = { x: 0, y: Math.floor(top), width: VIEWPORT.width, height: Math.ceil(bottom + 14 - top) };
  if (clip.y + clip.height > VIEWPORT.height) throw new Error("clip does not fit the viewport");
  for (let k = 0; k < FRAMES; k++) {
    if (k) await page.clock.runFor(STEP_MS);
    const name = `frame_${String(k).padStart(3, "0")}.png`;
    await page.screenshot({ path: path.join(frameDir, name), clip });
  }
  const last = await page.locator("#meta").textContent();
  console.log(`tour: ${FRAMES} frames of ${clip.width}x${clip.height} px, last readout: ${last}`);
  await context.close();
}

// 2. Detail: the byte inspector at the default cursor, converted row 2,460 (raw row 2,461).
{
  const { context, page } = await openViewer();
  await page.locator("#method").screenshot({ path: path.join(repo, "docs", "detail.png") });
  console.log("detail: docs/detail.png");
  await context.close();
}

await browser.close();
if (problems.length) {
  console.error(problems.join("\n"));
  process.exit(1);
}
console.log("no console errors, no page errors, no non-file requests");
