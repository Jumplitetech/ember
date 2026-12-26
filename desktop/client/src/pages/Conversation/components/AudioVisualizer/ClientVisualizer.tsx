import { FC } from "react";
import { Level } from "../../hooks/audioUtils";
import { useCanvas } from "./useCanvas";

type ClientVisualizerProps = { level: Level; active: boolean };

const BARS = 20;

// PersonaPlex's level meter, laid on its side: cyan is a good voice level, amber and red are too loud.
export const ClientVisualizer: FC<ClientVisualizerProps> = ({ level, active }) => {
  const canvasRef = useCanvas((ctx, width, height) => {
    const gap = 3;
    const bar = (width - gap * (BARS - 1)) / BARS;
    const lit = active ? Math.round(level.get() * BARS) : 0;
    for (let i = 0; i < BARS; i++) {
      ctx.fillStyle = i >= lit ? "#1c2747" : i < 15 ? "#00d4ff" : i < 18 ? "#ffb020" : "#ff5a5a";
      ctx.fillRect(i * (bar + gap), 0, bar, height);
    }
  }, () => active && level.get() > 0.01);
  return <canvas ref={canvasRef} className="h-4 w-full" aria-hidden />;
};
