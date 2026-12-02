let player: HTMLAudioElement | null = null;

/** An id is an original recording ("a01-04-01" -> /audio/a01-04-01.mp3) or a file path with extension (generated scenes). */
const src = (id: string) => `/audio/${id.includes(".") ? id : `${id}.mp3`}`;

/** Play a recording. One shared player, so a new clip stops the previous one. */
export function playAudio(audioId: string | null | undefined, onEnd?: () => void) {
  if (!audioId || typeof window === "undefined") return;
  if (!player) player = new Audio();
  seqToken++; // a single tap cancels a running dialogue
  player.onended = onEnd ? () => onEnd() : null;
  player.pause();
  player.src = src(audioId);
  player.currentTime = 0;
  player.play().catch(() => {
    /* autoplay blocked or file missing: ignore, the user can tap again */
  });
}

/** Current playback position in ms (for syllable sync), or 0. */
export function playerTimeMs() {
  return player ? player.currentTime * 1000 : 0;
}

export function stopAudio() {
  player?.pause();
}

let seqToken = 0;

/** Play several clips one after another. onLine(i) is called as each starts, onLine(-1) at the end or on stop. */
export function playSequence(audioIds: string[], onLine: (i: number) => void, gapMs = 400) {
  if (typeof window === "undefined" || !audioIds.length) return;
  const token = ++seqToken;
  if (!player) player = new Audio();
  const p = player;
  const playAt = (i: number) => {
    if (token !== seqToken) return;
    if (i >= audioIds.length) { onLine(-1); return; }
    onLine(i);
    p.onended = () => setTimeout(() => playAt(i + 1), gapMs);
    p.src = src(audioIds[i]);
    p.currentTime = 0;
    p.play().catch(() => onLine(-1));
  };
  p.pause();
  playAt(0);
}

export function stopSequence() {
  seqToken++;
  if (player) { player.onended = null; player.pause(); }
}
