/** Colour is never the only sign: every badge also has words. */
export const TONES = {
  yes: "bg-yes text-yes-ink",
  no: "bg-no text-no-ink",
  limit: "bg-limit text-limit-ink",
  depends: "bg-limit text-limit-ink",
  info: "bg-info text-info-ink",
};
export type Tone = keyof typeof TONES;
