import { type FormEvent, type KeyboardEvent, useEffect, useRef, useState } from "react";
import { type Answer, ask, type Lang } from "./api";
import { Letterbox } from "./Letterbox";
import { Slip } from "./Slip";
import { texts } from "./texts";

export type Entry = { id: number; question: string; lang: Lang; reply?: Answer; failed?: boolean };

const LIMIT = 500;

export function App() {
  const [lang, setLang] = useState<Lang>(navigator.language.startsWith("de") ? "de" : "en");
  const [text, setText] = useState("");
  const [entries, setEntries] = useState<Entry[]>([]);
  const nextId = useRef(1);
  const t = texts[lang];
  const waiting = entries.some((e) => !e.reply && !e.failed);
  const ready = text.trim().length >= 3 && !waiting;

  useEffect(() => {
    document.documentElement.lang = lang;
  }, [lang]);

  const update = (id: number, change: Partial<Entry>) =>
    setEntries((all) => all.map((e) => (e.id === id ? { ...e, ...change } : e)));

  async function load(entry: Entry) {
    update(entry.id, { failed: false });
    try {
      update(entry.id, { reply: await ask(entry.question, entry.lang) });
    } catch {
      update(entry.id, { failed: true });
    }
  }

  function send(question: string) {
    const entry = { id: nextId.current++, question: question.trim(), lang };
    setEntries((all) => [entry, ...all]);
    setText("");
    load(entry);
  }

  function submit(event: FormEvent) {
    event.preventDefault();
    if (ready) send(text);
  }

  function onKey(event: KeyboardEvent) {
    if (event.key === "Enter" && !event.shiftKey && !event.nativeEvent.isComposing) submit(event);
  }

  return (
    <div className="mx-auto flex min-h-dvh max-w-2xl flex-col px-4 pb-8 pt-[max(1rem,env(safe-area-inset-top))] sm:pt-10">
      <Letterbox lang={lang} onLang={setLang} tagline={t.tagline}>
        <form onSubmit={submit} className="rounded-b-md bg-paper px-4 pb-4 pt-5 sm:px-6">
          <label htmlFor="question" className="text-lg font-bold">
            {t.label}
          </label>
          <textarea
            id="question"
            rows={3}
            maxLength={LIMIT}
            value={text}
            onChange={(e) => setText(e.target.value)}
            onKeyDown={onKey}
            placeholder={t.placeholder}
            className="mt-2 block w-full resize-none border-b-2 border-line bg-transparent py-1 text-base leading-7 placeholder:text-soft focus:border-ink focus:outline-none"
          />
          <div className="mt-3 flex items-center justify-between gap-4">
            <p className="text-sm text-soft">{t.privacy}</p>
            <button
              disabled={!ready}
              className="min-h-11 shrink-0 cursor-pointer rounded-md bg-ink px-5 font-bold text-white disabled:cursor-default disabled:bg-line disabled:text-soft"
            >
              {t.send}
            </button>
          </div>
        </form>
      </Letterbox>

      <main className="mt-6 flex-1 space-y-5" aria-live="polite">
        {entries.length === 0 && (
          <ul className="space-y-2">
            {t.examples.map((example) => (
              <li key={example}>
                <button
                  onClick={() => send(example)}
                  className="min-h-11 w-full cursor-pointer rounded-md border border-line px-4 py-2 text-left hover:border-ink"
                >
                  {example}
                </button>
              </li>
            ))}
          </ul>
        )}
        {entries.map((entry) => (
          <Slip key={entry.id} entry={entry} onRetry={() => load(entry)} />
        ))}
      </main>

      <footer className="mt-10 space-y-1 text-sm text-soft">
        <p>{t.footer}</p>
        <p>{t.license}</p>
      </footer>
    </div>
  );
}
