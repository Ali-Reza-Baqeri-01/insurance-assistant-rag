import { ref } from "vue";
import type { components } from "../api-types";

type Schemas = components["schemas"];
export type Answer = Schemas["Answer"];
export type ClientDetail = Schemas["ClientDetail"];
export type ClientName = Schemas["ClientName"];
export type ClientRow = Schemas["ClientRow"];
export type Connections = Schemas["Connections"];
export type DocumentOut = Schemas["DocumentOut"];
export type Health = Schemas["Health"];
export type Invoice = Schemas["InvoiceOut"];
export type Me = Schemas["Me"];
export type Message = Schemas["MessageOut"];
export type Plan = Schemas["Plan"];
export type Problem = Schemas["ProblemOut"];
export type Source = Schemas["Source"];
export type Suggestion = Schemas["Suggestion"];

/** The customer you are looking at. The demo has no login, so the page tells the API who it is. */
export const demoClient = ref(sessionStorage.getItem("client") ?? "giulia");

export function chooseClient(id: string) {
  demoClient.value = id;
  sessionStorage.setItem("client", id);
}

async function call<T>(method: string, path: string, body?: unknown): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`/api${path}`, {
      method,
      headers: { "Content-Type": "application/json", "X-Demo-Client": demoClient.value },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new Error("The app can’t reach the server. Please try again.");
  }
  if (response.status === 204) return undefined as T;
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    throw new Error(typeof data?.detail === "string" ? data.detail : "Something went wrong. Please try again.");
  }
  return data as T;
}

export const api = {
  health: () => call<Health>("GET", "/health"),
  demoClients: () => call<ClientName[]>("GET", "/demo/clients"),
  reset: () => call<void>("POST", "/demo/reset"),

  me: () => call<Me>("GET", "/me"),
  documents: () => call<DocumentOut[]>("GET", "/me/documents"),
  invoices: () => call<Invoice[]>("GET", "/me/invoices"),
  messages: () => call<Message[]>("GET", "/me/messages"),
  ask: (text: string) => call<Message>("POST", "/me/messages", { text }),
  rate: (id: number, rating: "helps" | "asked") => call<Message>("POST", `/me/messages/${id}/rating`, { rating }),

  clients: () => call<ClientRow[]>("GET", "/admin/clients"),
  client: (id: string) => call<ClientDetail>("GET", `/admin/clients/${id}`),
  connections: () => call<Connections>("GET", "/admin/connections"),
  saveSteps: (steps: { key: string; is_on: boolean }[]) => call<Connections>("PUT", "/admin/connections", { steps }),
  changePercent: (ruleId: number, pay_percent: number) =>
    call<Connections>("PATCH", `/admin/rules/${ruleId}`, { pay_percent }),
  problems: () => call<Problem[]>("GET", "/admin/problems"),
  suggest: (id: number) => call<Suggestion>("POST", `/admin/problems/${id}/suggest`),
  approve: (id: number, text: string) => call<Problem>("POST", `/admin/problems/${id}/answer`, { text }),
  nextVersion: (id: number, fix_in_next_version: boolean) =>
    call<Problem>("PATCH", `/admin/problems/${id}`, { fix_in_next_version }),
  split: (id: number, messageId: number) => call<Problem>("POST", `/admin/problems/${id}/split/${messageId}`),
};

/** Runs a call, and keeps its error message and "busy" state for the page. */
export function useCall() {
  const error = ref("");
  const busy = ref(false);
  async function run<T>(action: () => Promise<T>): Promise<T | undefined> {
    busy.value = true;
    error.value = "";
    try {
      return await action();
    } catch (problem) {
      error.value = problem instanceof Error ? problem.message : "Something went wrong.";
    } finally {
      busy.value = false;
    }
  }
  return { error, busy, run };
}
