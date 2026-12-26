import { useCallback, useEffect, useRef, useState } from "react";
import { SocketStatus, WSMessage } from "../../../protocol/types";

type Bridge = { send: (text: string) => void; message: { connect: (f: (text: string) => void) => void } };
declare global {
  interface Window {
    qt?: { webChannelTransport: unknown };
    QWebChannel?: new (transport: unknown, ready: (channel: { objects: { bridge: Bridge } }) => void) => unknown;
  }
}

// PersonaPlex opened a web socket here. The engine now lives in the same program as the window.
export const useSocket = (onMessage: (message: WSMessage) => void) => {
  const bridge = useRef<Bridge | null>(null);
  const handler = useRef(onMessage);
  handler.current = onMessage;
  const [socketStatus, setSocketStatus] = useState<SocketStatus>("connecting");

  const sendMessage = useCallback((message: WSMessage) => {
    bridge.current?.send(JSON.stringify(message));
  }, []);

  useEffect(() => {
    if (!window.QWebChannel || !window.qt || bridge.current) {
      if (!window.qt) setSocketStatus("disconnected");
      return;
    }
    new window.QWebChannel(window.qt.webChannelTransport, channel => {
      bridge.current = channel.objects.bridge;
      bridge.current.message.connect(text => {
        const message = JSON.parse(text) as WSMessage;
        if (message.type === "handshake") setSocketStatus("connected");
        handler.current(message);
      });
      sendMessage({ type: "handshake" });
    });
  }, [sendMessage]);

  return { socketStatus, sendMessage };
};
