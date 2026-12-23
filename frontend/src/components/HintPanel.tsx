import { useState } from "react";
import { Button } from "./Button";
import { ConfirmModal } from "./ConfirmModal";
import { CardTitle } from "./InfoCard";

export const FIRST_HINT_MESSAGE =
  "힌트를 열면 이번 스테이지에서 받을 수 있는 별이 1개 줄어든다. 이미 받은 최고 별점은 그대로다.";

interface Props {
  opened: string[];
  total: number;
  onOpen: () => Promise<void>;
  /** 첫 힌트 확인 문구. 던전 방은 완벽 클리어 안내(M15) */
  confirmMessage?: string;
}

export function HintPanel({ opened, total, onOpen, confirmMessage = FIRST_HINT_MESSAGE }: Props) {
  const [confirming, setConfirming] = useState(false);
  const [busy, setBusy] = useState(false);

  const open = async () => {
    setBusy(true);
    try {
      await onOpen();
    } finally {
      setBusy(false);
    }
  };

  const onClick = () => {
    // 스테이지에서 첫 힌트를 열 때만 확인한다
    if (opened.length === 0) setConfirming(true);
    else void open();
  };

  return (
    <section className="hints">
      <CardTitle>
        힌트 ({opened.length}/{total})
      </CardTitle>
      <ol>
        {opened.map((hint, i) => (
          <li key={i}>{hint}</li>
        ))}
      </ol>
      {opened.length < total && (
        <Button size="sm" icon="hint" onClick={onClick} disabled={busy}>
          다음 힌트 열기 ({opened.length + 1}/{total})
        </Button>
      )}
      {confirming && (
        <ConfirmModal
          message={confirmMessage}
          confirmLabel="힌트 열기"
          onCancel={() => setConfirming(false)}
          onConfirm={() => {
            setConfirming(false);
            void open();
          }}
        />
      )}
    </section>
  );
}
