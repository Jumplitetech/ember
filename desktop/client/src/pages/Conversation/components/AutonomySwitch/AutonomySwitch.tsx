import { FC } from "react";
import { Autonomy } from "../../../../protocol/types";
import { useSocketContext } from "../../SocketContext";

export const AutonomySwitch: FC<{ value: Autonomy }> = ({ value }) => {
  const { sendMessage } = useSocketContext();
  return (
    <button
      role="switch"
      aria-checked={value.on}
      title={value.on ? `Ember works without asking. Ends ${value.ends}.` : "Ember asks before it acts. On lasts 4 hours."}
      className={`flex items-center gap-2 rounded-lg border px-3 py-2 text-sm ${value.on ? "border-[#ffb020] text-[#ffb020]" : "border-line hover:border-cyan"}`}
      onClick={() => sendMessage({ type: "metadata", data: { switch_autonomy: !value.on } })}
    >
      <span>
        Full autonomy<span className="wide-only">{value.on ? ` until ${value.ends}` : ""}</span>
      </span>
      <span className={`flex h-5 w-9 shrink-0 items-center rounded-full p-0.5 ${value.on ? "justify-end bg-[#ffb020]" : "bg-line"}`}>
        <span className={`h-4 w-4 rounded-full ${value.on ? "bg-navy" : "bg-ink"}`} />
      </span>
    </button>
  );
};
