export const euro = (cents: number) =>
  new Intl.NumberFormat("en-GB", { style: "currency", currency: "EUR" }).format(cents / 100);

/** "2027-03-14" -> "14 March 2027" */
export const longDate = (day: string) => format(day, { day: "numeric", month: "long", year: "numeric" });

/** "2027-03-01" -> "March 2027" */
export const monthYear = (day: string) => format(day, { month: "long", year: "numeric" });

const format = (day: string, options: Intl.DateTimeFormatOptions) =>
  new Intl.DateTimeFormat("en-GB", { ...options, timeZone: "UTC" }).format(new Date(day));

export const initials = (name: string) => name.split(" ").map((word) => word[0]).join("");

export const customers = (count: number) => (count === 1 ? "1 customer" : `${count} customers`);

export const paragraphs = (text: string) => text.split("\n\n");

/** Rules can be long. This keeps the paragraphs with the marked words, or the first one. */
export function excerpt(text: string, marks: string[] = []): string {
  const found = paragraphs(text).filter((part) => marks.some((mark) => mark && part.includes(mark)));
  return found.length ? found.join(" ") : paragraphs(text)[0]!;
}

export type Piece = { text: string; marked: boolean };

/** Cuts a text around the words to highlight. */
export function pieces(text: string, marks: string[] = []): Piece[] {
  let result: Piece[] = [{ text, marked: false }];
  for (const mark of marks) {
    result = result.flatMap((piece) => {
      const start = piece.marked ? -1 : piece.text.indexOf(mark);
      if (start < 0 || !mark) return [piece];
      const parts = [
        { text: piece.text.slice(0, start), marked: false },
        { text: mark, marked: true },
        { text: piece.text.slice(start + mark.length), marked: false },
      ];
      return parts.filter((part) => part.text);
    });
  }
  return result;
}
