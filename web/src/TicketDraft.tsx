import { useState } from "react";
import { draftTicket, type Lang, type Ticket } from "./api";
import { texts } from "./texts";

const FIELD = "mt-1 block w-full rounded-md border border-line px-3 py-2 text-base";

export function TicketDraft({ problem, lang }: { problem: string; lang: Lang }) {
  const t = texts[lang];
  const [state, setState] = useState<"closed" | "busy" | "failed">("closed");
  const [ticket, setTicket] = useState<Ticket>();
  const [copied, setCopied] = useState(false);

  async function draft() {
    setState("busy");
    try {
      setTicket(await draftTicket(problem, lang));
      setState("closed");
    } catch {
      setState("failed");
    }
  }

  if (!ticket) {
    return (
      <div>
        {state === "failed" && <p>{t.failed}</p>}
        <button
          onClick={draft}
          disabled={state === "busy"}
          className="min-h-11 cursor-pointer rounded-md border-2 border-ink px-4 font-bold disabled:cursor-default disabled:border-line disabled:text-soft"
        >
          {state === "busy" ? `${t.ticketBusy} …` : t.ticket}
        </button>
      </div>
    );
  }

  const change = (part: Partial<Ticket>) => {
    setTicket({ ...ticket, ...part });
    setCopied(false);
  };

  async function copy() {
    await navigator.clipboard.writeText(`${ticket!.subject}\n\n${ticket!.description}`);
    setCopied(true);
  }

  return (
    <div className="space-y-3 border-t border-line pt-4">
      <label className="block text-sm font-bold">
        {t.subject}
        <input value={ticket.subject} onChange={(e) => change({ subject: e.target.value })} className={`${FIELD} font-normal`} />
      </label>
      <label className="block text-sm font-bold">
        {t.description}
        <textarea
          rows={4}
          value={ticket.description}
          onChange={(e) => change({ description: e.target.value })}
          className={`${FIELD} font-normal`}
        />
      </label>
      {ticket.missing.length > 0 && (
        <div>
          <h3 className="text-sm font-bold">{t.missing}</h3>
          <ul className="list-disc pl-6">
            {ticket.missing.map((m) => (
              <li key={m}>{m}</li>
            ))}
          </ul>
        </div>
      )}
      <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
        <button onClick={copy} className="min-h-11 cursor-pointer rounded-md bg-ink px-5 font-bold text-white">
          {copied ? t.copied : t.copy}
        </button>
        <p className="text-sm text-soft">{t.notSent}</p>
      </div>
    </div>
  );
}
