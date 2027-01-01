import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { beforeEach, expect, test, vi } from "vitest";
import App from "./App";
import { bot, EMPTY_OVERVIEW, GREETING, PASSPORT, user } from "./test/fixtures";
import type { Message, SendResult } from "./types";

type Route = (body: FormData | null) => unknown;
let routes: Record<string, Route>;
let sent: FormData[];

const json = (data: unknown, status = 200) => new Response(JSON.stringify(data), { status });

/** Serve the app from an in-memory API. Keys are "METHOD /path"; unknown routes fail the request. */
function serve(history: Message[] = [GREETING]) {
  localStorage.setItem("nammakam_user_v1", "u1");
  routes = {
    "GET /api/users/u1/messages": () => history,
    "GET /api/users/u1/overview": () => EMPTY_OVERVIEW,
    "GET /api/users/u1/passport": () => PASSPORT,
    "GET /api/health": () => ({ gemini_key: true, sarvam_key: true, fast_models: ["fast"], smart_models: ["smart"], stt_model: "stt", tts_model: "tts" }),
  };
}

let seq = 0;
const reply = (text: string, ...bots: Message[]): SendResult => ({
  user_message: user(`u-msg-${++seq}`, text),
  bot_messages: bots.map((b) => ({ ...b, id: `${b.id}-${++seq}` })),
  reset: false,
});

beforeEach(() => {
  sent = [];
  vi.stubGlobal(
    "fetch",
    vi.fn(async (path: string, init?: RequestInit) => {
      const route = routes[`${init?.method ?? "GET"} ${path}`];
      if (!route) return json({ detail: "not found" }, 404);
      const body = init?.body instanceof FormData ? init.body : null;
      if (body) sent.push(body);
      return json(route(body));
    }),
  );
});

test("a first visit starts a conversation and shows the greeting", async () => {
  routes = { "POST /api/users": () => ({ user_id: "new", messages: [GREETING] }), "GET /api/users/new/overview": () => EMPTY_OVERVIEW };
  render(<App />);
  expect(await screen.findByText(GREETING.text!)).toBeInTheDocument();
  expect(localStorage.getItem("nammakam_user_v1")).toBe("new");
});

test("a shortcut sends its action, shows the reply with its card, and reads it aloud", async () => {
  serve();
  const card = { type: "reminders" as const, items: [{ name: "అనిత", amount: 700, days: 9, message: "మీ బాకీ ₹700 ఉంది", share_url: "https://wa.me/?text=x" }] };
  routes["POST /api/users/u1/messages"] = () => reply("💰 బాకీలు", bot("b1", "మీకు రావాల్సిన బాకీ ₹700", { cards: [card] }));
  render(<App />);
  await userEvent.click(await screen.findByRole("button", { name: "💰 బాకీలు" }));

  expect(await screen.findByText("మీకు రావాల్సిన బాకీ ₹700")).toBeInTheDocument();
  expect(sent[0].get("action")).toBe("menu:baaki");
  expect(screen.getByRole("link", { name: /WhatsApp/ })).toHaveAttribute("href", "https://wa.me/?text=x");
  await waitFor(() => expect(window.HTMLMediaElement.prototype.play).toHaveBeenCalled());
});

test("typed text is sent, and only the newest reply's buttons can be pressed", async () => {
  const old = bot("b0", "సరైనదేనా?", { buttons: [{ label: "✅ సరే", action: "confirm:old" }] });
  serve([old, user("u0", "ఇంకొకటి")]);
  routes["POST /api/users/u1/messages"] = () => reply("దారం 300", bot("b1", "ఖర్చు: దారం ₹300", { buttons: [{ label: "✅ సరే", action: "confirm:new" }] }));
  render(<App />);
  await userEvent.type(await screen.findByRole("textbox", { name: "మెసేజ్" }), "దారం 300{Enter}");

  expect(await screen.findByText("ఖర్చు: దారం ₹300")).toBeInTheDocument();
  expect(sent[0].get("text")).toBe("దారం 300");
  const [stale, fresh] = screen.getAllByRole("button", { name: "✅ సరే" });
  expect(stale).toBeDisabled();
  expect(fresh).toBeEnabled();
  await userEvent.click(fresh);
  await waitFor(() => expect(sent[1]?.get("action")).toBe("confirm:new"));
});

test("a failed send removes the pending bubble and explains in Telugu", async () => {
  serve();
  render(<App />);
  await userEvent.type(await screen.findByRole("textbox", { name: "మెసేజ్" }), "హలో{Enter}");
  expect(await screen.findByRole("alert")).toHaveTextContent("కనెక్షన్ సమస్య");
  expect(screen.queryByText("హలో")).not.toBeInTheDocument();
});

test("the document card opens the Passport with figures, sources and no misformatted values", async () => {
  const doc = { type: "document" as const, title: "నమ్మకం పాస్‌పోర్ట్", subtitle: "క్యాష్ ఫ్లో", schemes: ["ముద్ర"] };
  serve([bot("b1", "మీ పాస్‌పోర్ట్ సిద్ధం", { cards: [doc] })]);
  render(<App />);
  await userEvent.click(await screen.findByRole("button", { name: /నమ్మకం పాస్‌పోర్ట్/ }));

  const passport = within(await screen.findByRole("article"));
  expect(passport.getByText("₹2,354 a month")).toBeInTheDocument();
  expect(passport.getByText("Appears to fit · Shishu: up to ₹50,000")).toBeInTheDocument();
  expect(passport.getByRole("link", { name: /Department of Financial Services/ })).toHaveAttribute("href", PASSPORT.schemes[0].source.url);
  expect(passport.getByText("2020")).toBeInTheDocument(); // a year, not rupees
  expect(passport.getByText("₹3,45,768")).toBeInTheDocument();
  expect(passport.getByText("to be filled")).toBeInTheDocument();
});
