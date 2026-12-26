export const clamp = (value: number, min: number, max: number) => Math.max(min, Math.min(max, value));

// Loudness as people hear it: 0 for silence (-60 dB), 1 for a loud voice (-14 dB).
export const loudness = (rms: number) => clamp((20 * Math.log10(Math.max(rms, 1e-6)) + 60) / 46, 0, 1);

// A level that jumps up at once and falls slowly, so short sounds stay visible.
export class Level {
  private value = 0;
  private at = 0;
  set(rms: number) {
    this.value = Math.max(loudness(rms), this.get());
    this.at = performance.now();
  }
  get() {
    return this.value * Math.exp(-(performance.now() - this.at) / 180);
  }
}
