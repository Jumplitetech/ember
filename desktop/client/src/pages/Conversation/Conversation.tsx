import { FC, useCallback, useRef, useState } from "react";
import { Button } from "../../components/Button/Button";
import { Autonomy, Entry, Metadata, Question, SessionState, Settings as Values, WSMessage } from "../../protocol/types";
import { Approval } from "./components/Approval/Approval";
import { AutonomySwitch } from "./components/AutonomySwitch/AutonomySwitch";
import { ServerVisualizer } from "./components/AudioVisualizer/ServerVisualizer";
import { Settings } from "./components/Settings/Settings";
import { TextDisplay } from "./components/TextDisplay/TextDisplay";
import { TextInput } from "./components/TextInput/TextInput";
import { Level } from "./hooks/audioUtils";
import { useSocket } from "./hooks/useSocket";
import { SocketContext } from "./SocketContext";

const keyName = (key: string) =>
  key.split("+").map(part => part[0].toUpperCase() + part.slice(1)).join(" + ");

export const Conversation: FC = () => {
  const you = useRef(new Level()).current;
  const assistant = useRef(new Level()).current;
  const [entries, setEntries] = useState<Entry[]>([]);
  const [state, setState] = useState<SessionState>({});
  const [partial, setPartial] = useState("");
  const [question, setQuestion] = useState<Question | null>(null);
  const [notice, setNotice] = useState("");
  const [settings, setSettings] = useState<Values | null>(null);
  const [autonomy, setAutonomy] = useState<Autonomy | null>(null);

  const [open, setOpen] = useState(false);

  const onMetadata = useCallback((data: Metadata) => {
    if (data.history) setEntries(data.history);
    if (data.entry) {
      const entry = data.entry;
      setEntries(old => (old.some(e => e.id === entry.id) ? old.map(e => (e.id === entry.id ? entry : e)) : [...old, entry]));
    }
    if (data.state) setState(data.state);
    if (data.partial !== undefined) setPartial(data.partial);
    if (data.question !== undefined) setQuestion(data.question);
    if (data.notice !== undefined) setNotice(data.notice);
    if (data.settings) setSettings(data.settings);
    if (data.autonomy) setAutonomy(data.autonomy);
  }, []);

  const onMessage = useCallback(
    (message: WSMessage) => {
      if (message.type === "audio") (message.who === "you" ? you : assistant).set(message.rms);
      else if (message.type === "metadata") onMetadata(message.data);
    },
    [onMetadata, you, assistant],
  );
  const { socketStatus, sendMessage } = useSocket(onMessage);

  const talking = state.mic_muted === false;
  const listening = !!state.listening;
  const busy = !!(state.acting || state.thinking);
  const status = question
    ? "Needs your OK"
    : state.stopping ? "Stopping"
    : state.speaking ? "Speaking"
    : busy ? "Working"
    : listening ? "Listening"
    : talking ? "Starting mic"
    : "Ready";

  const talkKey = settings?.talk_key ? keyName(settings.talk_key) : "";
  const connected = socketStatus === "connected";
  const light = !connected ? "bg-[#ff5a5a]" : question ? "bg-[#ffb020]" : listening || busy ? "bg-cyan" : "bg-dim";

  return (
    <SocketContext.Provider value={{ socketStatus, sendMessage }}>
      <div className="flex h-screen flex-col">
        <header className="flex items-center gap-3 border-b border-line px-4 py-2">
          <div className="h-11 w-11 shrink-0">
            <ServerVisualizer level={assistant} active={!!state.speaking} busy={busy} />
          </div>
          <div className="min-w-0">
            <h1 className="font-display text-lg leading-tight">Ember</h1>
            <p className="flex items-center gap-1.5 text-xs text-dim">
              <span className={`h-2 w-2 shrink-0 rounded-full ${light}`} />
              <span role="status" className="truncate">{connected ? status : "Starting"}</span>
            </p>
          </div>
          <div className="ml-auto flex shrink-0 items-center gap-2">
            {autonomy && <AutonomySwitch value={autonomy} />}
            <Button className="text-sm" aria-expanded={open} onClick={() => setOpen(!open)}>Settings</Button>
          </div>
        </header>
        {settings?.old_bar && (
          <div className="flex items-center gap-3 border-b border-line bg-panel px-5 py-2 text-sm">
            <span className="flex-1">The old localdive bar is still open. Ember replaces it.</span>
            <Button className="py-1" onClick={() => sendMessage({ type: "metadata", data: { close_old: true } })}>Close the old bar</Button>
          </div>
        )}
        {notice && (
          <div className="flex items-start gap-3 border-b border-line bg-[#3a2c0c] px-5 py-2 text-sm" role="alert">
            <span className="flex-1 break-words">{notice}</span>
            <button className="underline" onClick={() => setNotice("")}>Close</button>
          </div>
        )}
        <div className="relative flex min-h-0 flex-1">
          <TextDisplay entries={entries} partial={partial} ask={text => sendMessage({ type: "text", data: text })}>
            {question && <Approval question={question} />}
          </TextDisplay>
          {open && settings && (
            <aside className="scrollbar absolute inset-y-0 right-0 w-80 max-w-full border-l border-line bg-panel p-5" aria-label="Settings">
              <div className="mb-3 flex items-center justify-between">
                <h2 className="font-semibold">Settings</h2>
                <button className="text-sm underline" onClick={() => setOpen(false)}>Close</button>
              </div>
              <Settings values={settings} busy={busy} />
              <p className="mt-4 text-xs text-dim">
                {talkKey && `${talkKey} starts and stops listening in any program. `}Escape twice stops the work.
              </p>
            </aside>
          )}
        </div>
        <TextInput
          busy={busy} talking={talking} listening={listening} speaking={!!state.speaking} connected={connected} level={you} talkKey={talkKey}
        />
      </div>
    </SocketContext.Provider>
  );
};
