import { FC } from "react";

type ButtonProps = React.ButtonHTMLAttributes<HTMLButtonElement> & { tone?: "main" | "plain" | "stop" };

const TONES = {
  main: "bg-cyan text-navy font-semibold hover:bg-white",
  plain: "bg-panel text-ink border border-line hover:border-cyan",
  stop: "bg-[#ff5a5a] text-navy font-semibold hover:bg-[#ff8080]",
};

export const Button: FC<ButtonProps> = ({ children, className, tone = "plain", ...props }) => (
  <button
    className={`rounded-lg px-3 py-2 disabled:cursor-not-allowed disabled:opacity-45 ${TONES[tone]} ${className ?? ""}`}
    {...props}
  >
    {children}
  </button>
);
