import { FC, useEffect, useRef } from "react";
import { Action, Entry } from "../../../../protocol/types";

type TextDisplayProps = { entries: Entry[]; partial: string; ask: (text: string) => void; children?: React.ReactNode };

const time = (at: number) => new Date(at * 1000).toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
const day = (at: number) =>
  new Date(at * 1000).toLocaleDateString([], { weekday: "long", month: "long", day: "numeric" });

const MARK = { running: "…", done: "✓", failed: "✕" };
const COLOR = { running: "text-cyan", done: "text-[#5be08a]", failed: "text-[#ff8a8a]" };

const Step: FC<{ action: Action }> = ({ action }) => (
  <li>
    <details>
      <summary className="flex cursor-pointer list-none gap-2 rounded px-1 hover:bg-line/50">
        <span className={`w-4 shrink-0 text-center ${COLOR[action.state]}`}>{MARK[action.state]}</span>
        <span className="min-w-0 break-words">{action.label}</span>
      </summary>
      {(action.detail || action.error) && (
        <pre className="ml-7 mt-1 max-h-40 overflow-auto whitespace-pre-wrap break-words rounded bg-navy p-2 text-xs text-dim">
          {[action.detail, action.error].filter(Boolean).join("\n\n")}
        </pre>
      )}
    </details>
  </li>
);

const EXAMPLES = ["What can you do for me?", "What meetings do I have today?", "What videos do we have ready?", "Look at my screen and explain it"];

const note = (entry: Entry) => {
  if (entry.status === "queued") return "Waiting for the current job";
  if (entry.status === "cancelled") return "Stopped";
  if (entry.status === "failed") return "Did not finish";
  if (entry.status === "working") return "Working";
  return entry.who === "you" && entry.by === "voice" ? "Spoken" : "";
};

export const TextDisplay: FC<TextDisplayProps> = ({ entries, partial, ask, children }) => {
  const box = useRef<HTMLDivElement>(null);
  const atEnd = useRef(true);
  const height = useRef(0);

  // Follow new text, unless the person has scrolled up to read.
  useEffect(() => {
    if (atEnd.current && box.current) box.current.scrollTop = box.current.scrollHeight;
  });

  useEffect(() => {
    const observer = new ResizeObserver(() => {
      if (atEnd.current && box.current) box.current.scrollTop = box.current.scrollHeight;
    });
    observer.observe(box.current!);
    return () => observer.disconnect();
  }, []);

  return (
    <div
      ref={box}
      className="scrollbar min-w-0 flex-1 p-5"
      role="log"
      aria-label="Conversation"
      onScroll={() => {
        const el = box.current!;
        // A window that gets smaller moves the text too. Only the person's own scrolling counts.
        if (el.clientHeight !== height.current) {
          height.current = el.clientHeight;
          return;
        }
        atEnd.current = el.scrollHeight - el.scrollTop - el.clientHeight < 60;
      }}
    >
      <div className="mx-auto max-w-3xl space-y-4">
      {entries.length === 0 && !partial && (
        <div className="mt-12 text-center">
          <p className="text-xl">Hi, I'm Ember. How can I help?</p>
          <p className="mt-2 text-dim">Type below, or press Talk and speak normally.</p>
          <div className="mt-6 flex flex-wrap justify-center gap-2">
            {EXAMPLES.map(text => (
              <button key={text} className="rounded-full border border-line bg-panel px-4 py-2 text-sm hover:border-cyan" onClick={() => ask(text)}>
                {text}
              </button>
            ))}
          </div>
        </div>
      )}
      {entries.map((entry, i) => (
        <div key={entry.id}>
          {(i === 0 || day(entries[i - 1].at) !== day(entry.at)) && (
            <p className="mb-4 text-center text-xs text-dim">{day(entry.at)}</p>
          )}
          <div className={`flex ${entry.who === "you" ? "justify-end" : ""}`}>
            <div
              className={`max-w-[85%] rounded-2xl px-4 py-3 ${
                entry.who === "you" ? "rounded-br-sm bg-[#12466b]" : "rounded-bl-sm border border-line bg-panel"
              }`}
            >
              {!!entry.actions?.length && (
                <ul className="mb-2 space-y-1 text-sm text-dim">
                  {entry.actions.map(action => (
                    <Step key={action.id} action={action} />
                  ))}
                </ul>
              )}
              <p className="select-text whitespace-pre-wrap break-words">
                {entry.text.trim() || (entry.status === "working" ? "…" : "")}
              </p>
              <p className="mt-1 text-xs text-dim">
                {[entry.who === "you" ? "You" : "Ember", time(entry.at), note(entry)].filter(Boolean).join(" · ")}
              </p>
            </div>
          </div>
        </div>
      ))}
      {partial && (
        <div className="flex justify-end">
          <p className="max-w-[85%] rounded-2xl rounded-br-sm border border-dashed border-cyan px-4 py-3">{partial}</p>
        </div>
      )}
      {children}
      </div>
    </div>
  );
};
