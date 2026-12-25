/** The model may use numbered lists, bullets and bold. Everything else is shown as plain text. */

export type Span = { text: string; bold: boolean };
export type Block = { kind: "text" | "steps" | "bullets"; lines: Span[][] };

export function spans(line: string): Span[] {
  return line
    .split(/\*\*(.+?)\*\*/)
    .map((text, i) => ({ text, bold: i % 2 === 1 }))
    .filter((span) => span.text);
}

export function parse(answer: string): Block[] {
  const blocks: Block[] = [];
  for (const line of answer.split("\n").map((l) => l.trim())) {
    if (!line) continue;
    const step = line.match(/^\d+[.)]\s+(.*)/);
    const bullet = line.match(/^[-*•]\s+(.*)/);
    const kind = step ? "steps" : bullet ? "bullets" : "text";
    const content = spans((step ?? bullet)?.[1] ?? line);
    const last = blocks.at(-1);
    if (last && last.kind === kind && kind !== "text") last.lines.push(content);
    else blocks.push({ kind, lines: [content] });
  }
  return blocks;
}
