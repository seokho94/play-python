import { useState } from "react";
import { ConfirmModal } from "./ConfirmModal";
import { Icon } from "./Icon";

export const FIRST_HINT_MESSAGE =
  "힌트를 열면 이번 스테이지에서 받을 수 있는 별이 1개로 줄어든다. 이미 받은 최고 별점은 그대로다.";

interface Props {
  opened: string[];
  total: number;
  onOpen: () => Promise<void>;
}

export function HintPanel({ opened, total, onOpen }: Props) {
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
      <h3>
        힌트 ({opened.length}/{total})
      </h3>
      <ol>
        {opened.map((hint, i) => (
          <li key={i}>{hint}</li>
        ))}
      </ol>
      {opened.length < total && (
        <button type="button" className="small" onClick={onClick} disabled={busy}>
          <Icon name="hint" size={14} />
          다음 힌트 열기 ({opened.length + 1}/{total})
        </button>
      )}
      {confirming && (
        <ConfirmModal
          message={FIRST_HINT_MESSAGE}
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
