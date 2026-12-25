export type Lang = "de" | "en";

export type Source = { id: string; title: string; heading: string; text: string; url: string };

export type Answer = { answered: boolean; answer: string; sources: Source[]; related: Source[] };

export type Ticket = { subject: string; description: string; category: string; missing: string[] };

async function post<T>(path: string, text: string, lang: Lang): Promise<T> {
  const response = await fetch(`/api/${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text, lang }),
  });
  if (!response.ok) throw new Error(String(response.status));
  return response.json();
}

export const ask = (text: string, lang: Lang) => post<Answer>("ask", text, lang);
export const draftTicket = (text: string, lang: Lang) => post<Ticket>("ticket", text, lang);
