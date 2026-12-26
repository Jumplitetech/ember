import { useEffect, useRef } from "react";

// Draws on every frame at the real pixels of the screen. Both visualizers did this on their own.
// At rest nothing is drawn: this window stays open behind games.
export const useCanvas = (draw: (ctx: CanvasRenderingContext2D, width: number, height: number) => void, moving: () => boolean) => {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const drawRef = useRef(draw);
  drawRef.current = draw;
  const movingRef = useRef(moving);
  movingRef.current = moving;
  const still = useRef(0);
  still.current = 0; // Something else changed, so draw again.
  useEffect(() => {
    let request = 0;
    let last = 0;
    const frame = (now: number) => {
      request = requestAnimationFrame(frame);
      if (now - last < 30) return;
      still.current = movingRef.current() ? 0 : still.current + 1;
      if (still.current > 2 && now - last < 1000) return;
      last = now;
      const canvas = canvasRef.current;
      const ctx = canvas?.getContext("2d");
      if (!canvas || !ctx) return;
      const scale = window.devicePixelRatio || 1;
      const { clientWidth: width, clientHeight: height } = canvas;
      if (canvas.width !== Math.round(width * scale) || canvas.height !== Math.round(height * scale)) {
        canvas.width = Math.round(width * scale);
        canvas.height = Math.round(height * scale);
      }
      ctx.setTransform(scale, 0, 0, scale, 0, 0);
      ctx.clearRect(0, 0, width, height);
      drawRef.current(ctx, width, height);
    };
    request = requestAnimationFrame(frame);
    return () => cancelAnimationFrame(request);
  }, []);
  return canvasRef;
};
