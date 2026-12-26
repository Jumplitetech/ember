import { FC, useState } from "react";
import { Button } from "../../../../components/Button/Button";
import { Settings as Values } from "../../../../protocol/types";
import { useSocketContext } from "../../SocketContext";

const Choice: FC<{ label: string; value: string; options: [string, string][]; disabled?: boolean; onChange: (value: string) => void }> = ({
  label, value, options, disabled, onChange,
}) => (
  <label className="block text-sm">
    <span className="text-dim">{label}</span>
    <select
      className="mt-1 w-full rounded-lg border border-line bg-navy px-2 py-2 text-ink outline-none focus:border-cyan disabled:opacity-45"
      value={value}
      disabled={disabled}
      onChange={e => onChange(e.target.value)}
    >
      {options.map(([key, name]) => (
        <option key={key} value={key}>{name}</option>
      ))}
    </select>
  </label>
);

export const Settings: FC<{ values: Values; busy: boolean }> = ({ values, busy }) => {
  const { sendMessage } = useSocketContext();
  const [sure, setSure] = useState(false);
  const change = (data: Record<string, unknown>) => sendMessage({ type: "metadata", data });
  const named = (names: string[], chosen: string): [string, string][] => [
    ["", "The one Windows uses"],
    ...[...new Set([...names, ...(chosen ? [chosen] : [])])].map((n): [string, string] => [n, n]),
  ];
  return (
    <div className="space-y-3">
      <Choice label="Microphone" value={values.microphone} options={named(values.microphones, values.microphone)} onChange={v => change({ microphone: v })} />
      <Choice label="Speaker" value={values.speaker} options={named(values.speakers, values.speaker)} onChange={v => change({ speaker: v })} />
      <div className="flex gap-2">
        <Button className="flex-1 text-sm" onClick={() => change({ test_sound: true })} disabled={!values.reply_voice}>Test the sound</Button>
        <Button className="flex-1 text-sm" onClick={() => change({ find_devices: true })}>Find devices</Button>
      </div>
      <label className="flex items-center gap-2 text-sm">
        <input type="checkbox" className="h-4 w-4 accent-[#00d4ff]" checked={values.reply_voice} onChange={e => change({ reply_voice: e.target.checked })} />
        Read replies aloud
      </label>
      <label className="flex items-center gap-2 text-sm">
        <input type="checkbox" className="h-4 w-4 accent-[#00d4ff]" checked={values.others} onChange={e => change({ others: e.target.checked })} />
        Use another speaker if mine freezes
      </label>
      <Choice label="Ember's voice" value={values.voice} disabled={busy} options={values.voices} onChange={v => change({ voice: v })} />
      <Choice label="Brain" value={values.model} disabled={busy} options={[["fast", "Fast (Sonnet)"], ["best", "Strongest (Opus)"], ["local", "Qwen abliterated (local)"], ["gemma", "Gemma abliterated (local)"], ["hermes", "Qwen Hermes (local)"], ["coder", "Qwen Coder 7B (local)"], ["qwen4b", "Qwen 4B (local)"], ["qwen2b", "Qwen 2B (local)"], ["deixis", "Deixis 0.8B (local)"]]} onChange={v => change({ model: v })} />
      <Button
        className="w-full text-sm"
        onBlur={() => setSure(false)}
        onClick={() => {
          if (sure) sendMessage({ type: "control", action: "restart" });
          setSure(!sure);
        }}
      >
        {sure ? "Press again to delete this history" : "New conversation"}
      </Button>
    </div>
  );
};
