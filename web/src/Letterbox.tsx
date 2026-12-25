import type { ReactNode } from "react";
import type { Lang } from "./api";

type Props = { lang: Lang; onLang: (lang: Lang) => void; tagline: string; children: ReactNode };

export function Letterbox({ lang, onLang, tagline, children }: Props) {
  return (
    <header className="rounded-xl bg-post p-3 shadow-[0_3px_0_var(--color-post-dark)] sm:p-4">
      <div className="flex items-start justify-between gap-4 px-1 sm:px-2">
        <div>
          <h1 className="text-3xl font-extrabold tracking-tight sm:text-4xl">Kummerkasten</h1>
          <p className="mt-1 max-w-md leading-snug">{tagline}</p>
        </div>
        <div className="flex shrink-0 rounded-md border-2 border-ink" role="group" aria-label="Sprache / Language">
          {(["de", "en"] as const).map((code) => (
            <button
              key={code}
              onClick={() => onLang(code)}
              aria-pressed={lang === code}
              aria-label={code === "de" ? "Deutsch" : "English"}
              className="min-h-10 min-w-11 cursor-pointer font-bold uppercase aria-pressed:bg-ink aria-pressed:text-post"
            >
              {code}
            </button>
          ))}
        </div>
      </div>
      {/* The slot. The paper hangs out of it. */}
      <div className="mt-4 h-3 rounded-full bg-ink" />
      <div className="mx-3 -mt-1.5 shadow-md">{children}</div>
    </header>
  );
}
