import { expect, test } from "vitest";
import { parse, spans } from "./markup";

test("bold text", () => {
  expect(spans("Open **Settings** now")).toEqual([
    { text: "Open ", bold: false },
    { text: "Settings", bold: true },
    { text: " now", bold: false },
  ]);
});

test("steps are grouped into one list", () => {
  const blocks = parse("Do this:\n1. Open it\n2. Close it\n\nDone.");
  expect(blocks.map((b) => [b.kind, b.lines.length])).toEqual([
    ["text", 1],
    ["steps", 2],
    ["text", 1],
  ]);
});

test("html stays text", () => {
  expect(parse("<img src=x onerror=alert(1)>")[0]?.lines[0]?.[0]?.text).toBe("<img src=x onerror=alert(1)>");
});
