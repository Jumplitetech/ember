import { createContext, useContext } from "react";
import { type SocketStatus, type WSMessage } from "../../protocol/types";

type SocketContextType = {
  socketStatus: SocketStatus;
  sendMessage: (message: WSMessage) => void;
};

export const SocketContext = createContext<SocketContextType>({
  socketStatus: "disconnected",
  sendMessage: () => {},
});

export const useSocketContext = () => useContext(SocketContext);
