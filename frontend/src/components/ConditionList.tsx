import { Icon } from "./Icon";

/** 성공 창의 조건 목록: 만족한 조건은 체크, 아닌 조건은 X */
export function ConditionList({ items }: { items: { label: string; ok: boolean }[] }) {
  return (
    <ul className="star-conditions">
      {items.map((c) => (
        <li key={c.label} className={c.ok ? "pass" : "fail"}>
          <Icon name={c.ok ? "check" : "x"} /> {c.label}
        </li>
      ))}
    </ul>
  );
}
