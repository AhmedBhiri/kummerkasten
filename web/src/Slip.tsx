import type { Source } from "./api";
import type { Entry } from "./App";
import { type Block, parse, type Span } from "./markup";
import { texts } from "./texts";
import { TicketDraft } from "./TicketDraft";

function Line({ spans }: { spans: Span[] }) {
  return spans.map((s, i) => (s.bold ? <strong key={i}>{s.text}</strong> : s.text));
}

function Text({ block }: { block: Block }) {
  if (block.kind === "text") return block.lines.map((line, i) => <p key={i}><Line spans={line} /></p>);
  const List = block.kind === "steps" ? "ol" : "ul";
  return (
    <List className={`space-y-1 pl-6 ${block.kind === "steps" ? "list-decimal" : "list-disc"}`}>
      {block.lines.map((line, i) => (
        <li key={i}>
          <Line spans={line} />
        </li>
      ))}
    </List>
  );
}

function Sources({ list }: { list: Source[] }) {
  return (
    <ul className="mt-1 space-y-1">
      {list.map((s) => (
        <li key={s.id}>
          <a href={s.url} target="_blank" rel="noreferrer" title={s.text} className="text-link underline underline-offset-2">
            {s.title === s.heading ? s.title : `${s.title}: ${s.heading}`}
          </a>
        </li>
      ))}
    </ul>
  );
}

export function Slip({ entry, onRetry }: { entry: Entry; onRetry: () => void }) {
  const { question, reply, failed, lang } = entry;
  const t = texts[lang];
  return (
    <article lang={lang} className="slip rounded-md bg-paper p-4 shadow-sm sm:p-6">
      <h2 className="border-b border-line pb-3 font-bold wrap-anywhere">{question}</h2>
      <div className="mt-3 space-y-4 leading-relaxed">
        {!reply && !failed && (
          <div>
            <p className="dots">
              {t.waiting}
              <span>.</span>
              <span>.</span>
              <span>.</span>
            </p>
            <p className="text-sm text-soft">{t.waitingHint}</p>
          </div>
        )}
        {failed && (
          <div>
            <p>{t.failed}</p>
            <button onClick={onRetry} className="mt-1 min-h-11 cursor-pointer font-bold underline underline-offset-4">
              {t.retry}
            </button>
          </div>
        )}
        {reply?.answered && (
          <>
            <div className="space-y-3">{parse(reply.answer).map((b, i) => <Text key={i} block={b} />)}</div>
            <div>
              <h3 className="text-sm font-bold">{t.sources}</h3>
              <Sources list={reply.sources} />
            </div>
          </>
        )}
        {reply && !reply.answered && (
          <div>
            <p className="text-lg font-bold">{t.unknown}</p>
            <p>{t.unknownHint}</p>
            <Sources list={reply.related} />
          </div>
        )}
        {reply && <TicketDraft problem={question} lang={lang} />}
      </div>
    </article>
  );
}
