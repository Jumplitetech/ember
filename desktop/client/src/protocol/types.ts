// The message types of PersonaPlex. They travel as JSON inside the window instead of as bytes
// over a web socket, so no other program or web page can reach the assistant.
export type ControlAction = "start" | "endTurn" | "pause" | "restart";

export type WSMessage =
  | { type: "handshake" }
  | { type: "audio"; who: Speaker; rms: number }
  | { type: "text"; data: string }
  | { type: "control"; action: ControlAction }
  | { type: "metadata"; data: Metadata };

export type SocketStatus = "connected" | "disconnected" | "connecting";
export type Speaker = "you" | "assistant";

export type Action = {
  id: string;
  label: string;
  detail: string;
  kind: string;
  state: "running" | "done" | "failed";
  error?: string;
};

export type Entry = {
  id: string;
  who: Speaker;
  at: number;
  text: string;
  by?: "voice" | "text";
  status: "sent" | "queued" | "working" | "completed" | "failed" | "cancelled" | "asked";
  actions?: Action[];
  seconds?: number;
};

export type SessionState = {
  listening?: boolean;
  speaking?: boolean;
  thinking?: boolean;
  acting?: boolean;
  stopping?: boolean;
  mic_muted?: boolean;
  voice?: "off" | "loading" | "ready" | "unavailable";
};

export type Question = {
  response_id: string;
  prompt: string;
  options: string[];
  detail?: string;
  voice?: boolean;
};

export type Settings = {
  microphone: string;
  speaker: string;
  microphones: string[];
  speakers: string[];
  reply_voice: boolean;
  voice: string;
  others: boolean;
  voices: [string, string][];
  model: string;
  talk_key: string;
  show_key: string;
  old_bar: boolean;
};

export type Autonomy = { on: boolean; ends: string };

// What the engine tells the window, and what the window asks for.
export type Metadata = {
  history?: Entry[];
  entry?: Entry;
  state?: SessionState;
  partial?: string;
  question?: Question | null;
  notice?: string;
  settings?: Settings;
  autonomy?: Autonomy;
} & { [request: string]: unknown };
