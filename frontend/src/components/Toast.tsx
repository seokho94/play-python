/** 화면 오른쪽 아래의 짧은 알림(M7 정의서 4절). 표시 시간은 부르는 쪽이 정한다 */
export function Toast({ message, tone = "danger" }: { message: string; tone?: "danger" | "info" }) {
  return (
    <div className={`toast ${tone}`} role="status">
      {message}
    </div>
  );
}
