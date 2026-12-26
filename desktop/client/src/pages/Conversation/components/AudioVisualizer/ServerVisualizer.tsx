import { FC } from "react";
import { Level } from "../../hooks/audioUtils";
import { useCanvas } from "./useCanvas";

type ServerVisualizerProps = { level: Level; active: boolean; busy: boolean };

// PersonaPlex's circle: the ring is the limit, the disc grows with the voice, the core shows that it is on.
export const ServerVisualizer: FC<ServerVisualizerProps> = ({ level, active, busy }) => {
  const canvasRef = useCanvas((ctx, width, height) => {
    const size = Math.min(width, height);
    const [x, y, max] = [width / 2, height / 2, size * 0.47];
    const disc = (radius: number, color: string) => {
      ctx.beginPath();
      ctx.arc(x, y, radius, 0, 2 * Math.PI);
      ctx.fillStyle = color;
      ctx.fill();
    };
    disc(max * (0.36 + 0.6 * level.get()), "#0b6f8c");
    disc(max / 3, active || busy ? "#00d4ff" : "#4a5a80");
    ctx.beginPath();
    ctx.arc(x, y, max, 0, 2 * Math.PI);
    ctx.strokeStyle = "#2b3a63";
    ctx.lineWidth = size / 50;
    ctx.stroke();
    if (busy) {
      const turn = performance.now() / 500;
      ctx.beginPath();
      ctx.arc(x, y, max, turn, turn + 1.3);
      ctx.strokeStyle = "#00d4ff";
      ctx.stroke();
    }
  }, () => busy || level.get() > 0.01);
  return <canvas ref={canvasRef} className="h-full w-full" aria-hidden />;
};
