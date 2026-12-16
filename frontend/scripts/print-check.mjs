// Checks that "Print / Save PDF" really prints the Passport. Layout bugs like this cannot be caught by the
// jsdom tests, so this drives a real headless Chrome: it loads the sample data, opens the Passport, switches
// to print media and prints to PDF. Needs both dev servers running and Chrome installed.
//
//   npm run check:print            (set CHROME_PATH if Chrome is somewhere unusual)
import { spawn } from "node:child_process";
import { existsSync, mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const APP = process.env.APP_URL ?? "http://localhost:5173";
const API = process.env.API_URL ?? "http://localhost:8787";
const PORT = 9333;
const CHROME = [
  process.env.CHROME_PATH,
  "C:/Program Files/Google/Chrome/Application/chrome.exe",
  "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
  "/usr/bin/google-chrome",
  "/usr/bin/chromium",
].find((p) => p && existsSync(p));
if (!CHROME) throw new Error("Chrome not found. Set CHROME_PATH.");

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const post = async (path) => (await fetch(`${API}${path}`, { method: "POST" })).json();

const uid = (await post("/api/users")).user_id;
await post(`/api/users/${uid}/demo`);
const profile = mkdtempSync(join(tmpdir(), "nammakam-print-"));
const chrome = spawn(CHROME, ["--headless=new", "--disable-gpu", `--remote-debugging-port=${PORT}`, `--user-data-dir=${profile}`, "about:blank"]);

let failure = null;
try {
  let page;
  for (let i = 0; i < 40 && !page; i++) {
    await sleep(250);
    page = await fetch(`http://127.0.0.1:${PORT}/json/list`).then((r) => r.json(), () => []).then((list) => list.find((t) => t.type === "page"));
  }
  const socket = new WebSocket(page.webSocketDebuggerUrl);
  await new Promise((resolve) => (socket.onopen = resolve));
  const pending = new Map();
  let id = 0;
  socket.onmessage = (event) => {
    const message = JSON.parse(event.data);
    pending.get(message.id)?.(message.result ?? message.error);
  };
  const send = (method, params = {}) => new Promise((resolve) => {
    pending.set(++id, resolve);
    socket.send(JSON.stringify({ id, method, params }));
  });
  const evaluate = async (expression) => (await send("Runtime.evaluate", { expression, returnByValue: true })).result?.value;

  await send("Page.navigate", { url: APP });
  await sleep(1500);
  await evaluate(`localStorage.setItem("nammakam_user_v1", "${uid}")`);
  await send("Page.navigate", { url: `${APP}/#passport` });
  await send("Page.reload");
  for (let i = 0; i < 80 && !(await evaluate(`!!document.querySelector("article")`)); i++) await sleep(500);

  await send("Emulation.setEmulatedMedia", { media: "print" });
  await send("Emulation.setDeviceMetricsOverride", { width: 794, height: 1123, deviceScaleFactor: 1, mobile: false });
  await sleep(300);
  const box = await evaluate(`(() => { const r = document.querySelector("article")?.getBoundingClientRect(); return r ? [Math.round(r.width), Math.round(r.height)] : null; })()`);
  const chat = await evaluate(`document.querySelector('[aria-label="నమ్మకం చాట్"]')?.getBoundingClientRect().height ?? 0`);
  const pdf = Buffer.from((await send("Page.printToPDF", { preferCSSPageSize: true })).data, "base64");
  const pages = (pdf.toString("latin1").match(/\/Type\s*\/Page[^s]/g) ?? []).length;
  socket.close();

  console.log(`Passport in print media: ${box ? `${box[0]} x ${box[1]} px` : "missing"}; chat height ${chat}; PDF ${pages} page(s), ${pdf.length} bytes`);
  if (!box || box[0] < 500 || box[1] < 1500) failure = "the Passport is not visible when printing";
  else if (chat > 0) failure = "the chat is still visible when printing";
  else if (pages < 2) failure = "the printed PDF is too short to contain the Passport";
} finally {
  chrome.kill();
  await fetch(`${API}/api/users/${uid}`, { method: "DELETE" });
  await sleep(500);
  rmSync(profile, { recursive: true, force: true, maxRetries: 5 });
}
if (failure) {
  console.error(`FAIL: ${failure}`);
  process.exit(1);
}
console.log("PASS");
