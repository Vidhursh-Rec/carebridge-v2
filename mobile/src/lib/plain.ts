// App-side guard: strip markdown the AI may add (**bold**, *italic*, "# ", "* " bullets) before showing text.
// The backend already cleans it; this catches anything older or missed. Letters and digits are never changed.
const PAIRS = /(\*\*|__|\*|`)(?=\S)(.+?)(?<=\S)\1/g;
const LINE_MARKS = /^\s*(?:#{1,6}\s+|[*\-•]\s+)/gm;

export function plain(text: string | null | undefined): string {
  if (!text) return "";
  let out = text;
  for (let i = 0; i < 3; i++) {
    const next = out.replace(PAIRS, "$2");
    if (next === out) break;
    out = next;
  }
  return out.replace(LINE_MARKS, "").replace(/\*\*|__/g, "").replace(/[ \t]{2,}/g, " ").trim();
}
