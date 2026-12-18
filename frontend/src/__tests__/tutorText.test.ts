import { describe, expect, it } from "vitest";
import { formatTime, parseInline, parseTutorText } from "../utils/tutorText";

describe("formatTime", () => {
  it("writes times the YouTube way", () => {
    expect(formatTime(0)).toBe("0:00");
    expect(formatTime(95.7)).toBe("1:35");
    expect(formatTime(3723)).toBe("1:02:03");
  });
});

describe("parseInline", () => {
  it("finds bold, code and cited times", () => {
    expect(parseInline("See **chlorophyll** at [4:32] and `x = 1` [1:02:03].")).toEqual([
      { kind: "text", text: "See " },
      { kind: "bold", text: "chlorophyll" },
      { kind: "text", text: " at " },
      { kind: "time", label: "4:32", seconds: 272 },
      { kind: "text", text: " and " },
      { kind: "code", text: "x = 1" },
      { kind: "text", text: " " },
      { kind: "time", label: "1:02:03", seconds: 3723 },
      { kind: "text", text: "." },
    ]);
  });

  it("leaves things that only look like times alone", () => {
    expect(parseInline("A [9:99] screen, 16:9, [link](x)")).toEqual([
      { kind: "text", text: "A [9:99] screen, 16:9, [link](x)" },
    ]);
  });
});

describe("parseTutorText", () => {
  it("splits paragraphs, lists and code blocks", () => {
    const blocks = parseTutorText(
      "First line\nsecond line\n\n- one [0:15]\n- two\n1. first\n2) second\n```\ncode()\n```\n### Heading"
    );
    expect(blocks.map((b) => b.kind)).toEqual(["paragraph", "list", "list", "code", "paragraph"]);
    expect(blocks[0]).toEqual({
      kind: "paragraph",
      inlines: [{ kind: "text", text: "First line\nsecond line" }],
    });
    expect(blocks[1]).toMatchObject({ kind: "list", ordered: false });
    expect(blocks[1].kind === "list" && blocks[1].items[0]).toEqual([
      { kind: "text", text: "one " },
      { kind: "time", label: "0:15", seconds: 15 },
    ]);
    expect(blocks[2]).toMatchObject({ kind: "list", ordered: true });
    expect(blocks[3]).toEqual({ kind: "code", text: "code()" });
    expect(blocks[4]).toEqual({ kind: "paragraph", inlines: [{ kind: "bold", text: "Heading" }] });
  });

  it("keeps HTML as text", () => {
    expect(parseTutorText("<img src=x onerror=alert(1)>")).toEqual([
      { kind: "paragraph", inlines: [{ kind: "text", text: "<img src=x onerror=alert(1)>" }] },
    ]);
  });
});
