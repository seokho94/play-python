import { Button } from "./Button";
import { Modal, ModalActions } from "./Modal";

interface Props {
  message: string;
  confirmLabel: string;
  onConfirm: () => void;
  onCancel: () => void;
}

/** window.confirm 대신 쓰는 확인 창. 시험에서 확인·취소를 누를 수 있다. */
export function ConfirmModal({ message, confirmLabel, onConfirm, onCancel }: Props) {
  return (
    <Modal label="확인" onEscape={onCancel}>
      <p>{message}</p>
      <ModalActions>
        <Button onClick={onCancel}>취소</Button>
        <Button variant="primary" onClick={onConfirm}>
          {confirmLabel}
        </Button>
      </ModalActions>
    </Modal>
  );
}
