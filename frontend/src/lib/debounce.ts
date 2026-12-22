export interface Debouncer<T> {
  schedule(value: T): void;
  /** 대기 중인 값을 바로 보낸다. 대기 중이 아니면 아무것도 하지 않는다. */
  flush(): void;
  cancel(): void;
  /** 대기 중인 값을 꺼내고 예약을 취소한다. 없으면 null. */
  take(): T | null;
  pending(): boolean;
}

export function createDebouncer<T>(fn: (value: T) => void, delayMs: number): Debouncer<T> {
  let timer: ReturnType<typeof setTimeout> | null = null;
  let latest: { value: T } | null = null;

  const run = () => {
    timer = null;
    if (latest) {
      const { value } = latest;
      latest = null;
      fn(value);
    }
  };

  return {
    schedule(value) {
      latest = { value };
      if (timer) clearTimeout(timer);
      timer = setTimeout(run, delayMs);
    },
    flush() {
      if (timer) clearTimeout(timer);
      run();
    },
    cancel() {
      if (timer) clearTimeout(timer);
      timer = null;
      latest = null;
    },
    take() {
      if (timer) clearTimeout(timer);
      timer = null;
      const value = latest ? latest.value : null;
      latest = null;
      return value;
    },
    pending() {
      return latest !== null;
    },
  };
}
