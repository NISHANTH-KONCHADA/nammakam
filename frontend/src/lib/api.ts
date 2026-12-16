import type { Health, Message, Overview, Passport, SendResult } from "../types";

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, init);
  if (!res.ok) throw new ApiError(res.status, await res.text());
  return res.json() as Promise<T>;
}

export type Outgoing = { text?: string; action?: string; file?: Blob; filename?: string };

export const api = {
  health: () => request<Health>("/api/health"),
  createUser: () => request<{ user_id: string; messages: Message[] }>("/api/users", { method: "POST" }),
  messages: (uid: string) => request<Message[]>(`/api/users/${uid}/messages`),
  send: (uid: string, { text, action, file, filename }: Outgoing) => {
    const form = new FormData();
    if (text) form.append("text", text);
    if (action) form.append("action", action);
    if (file) form.append("file", file, filename ?? "upload");
    return request<SendResult>(`/api/users/${uid}/messages`, { method: "POST", body: form });
  },
  overview: (uid: string) => request<Overview>(`/api/users/${uid}/overview`),
  passport: (uid: string) => request<Passport>(`/api/users/${uid}/passport`),
  loadDemo: (uid: string) => request<Message>(`/api/users/${uid}/demo`, { method: "POST" }),
  deleteData: (uid: string) => request<{ messages: Message[] }>(`/api/users/${uid}`, { method: "DELETE" }),
  deleteTransaction: (uid: string, id: string) =>
    request<{ deleted: string }>(`/api/users/${uid}/transactions/${id}`, { method: "DELETE" }),
};
