import { FC } from "react";
import { Button } from "../../../../components/Button/Button";
import { Question } from "../../../../protocol/types";
import { useSocketContext } from "../../SocketContext";

export const Approval: FC<{ question: Question }> = ({ question }) => {
  const { sendMessage } = useSocketContext();
  return (
    <div className="rounded-2xl border-2 border-[#ffb020] bg-panel p-4" role="alertdialog" aria-label="Your OK is needed">
      <p className="font-semibold text-[#ffb020]">Your OK is needed</p>
      <p className="mt-1 break-words">{question.prompt}</p>
      {question.detail && (
        <pre className="mt-2 max-h-48 select-text overflow-auto whitespace-pre-wrap break-words rounded bg-navy p-2 text-xs">
          {question.detail}
        </pre>
      )}
      <div className="mt-3 flex flex-wrap gap-2">
        {question.options.map((option, i) => (
          <Button
            key={option}
            tone={i === 0 ? "main" : "plain"}
            onClick={() => sendMessage({ type: "metadata", data: { id: question.response_id, answer: option } })}
          >
            {option}
          </Button>
        ))}
      </div>
      {question.voice && <p className="mt-2 text-xs text-dim">You can also say yes or no.</p>}
    </div>
  );
};
