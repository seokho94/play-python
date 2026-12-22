/** 게임 API 9개 함수 설명(02 문서 5절) */
export const GAME_API: { name: string; returns: string; description: string; costs: boolean }[] = [
  { name: "move()", returns: "없음", description: "바라보는 방향으로 한 칸 걷는다. 앞이 벽·맵 밖·몬스터면 부딪혀 멈춘다", costs: true },
  { name: "turn_left()", returns: "없음", description: "왼쪽으로 90도 돈다", costs: true },
  { name: "turn_right()", returns: "없음", description: "오른쪽으로 90도 돈다", costs: true },
  { name: "attack()", returns: "없음", description: "앞 칸의 몬스터를 물리친다. 몬스터가 없으면 헛손질", costs: true },
  { name: "pick()", returns: "없음", description: "지금 칸의 동전을 줍는다. 동전이 없으면 헛손질", costs: true },
  { name: "front_is_clear()", returns: "True/False", description: "앞 칸으로 걸어갈 수 있는가", costs: false },
  { name: "front_is_monster()", returns: "True/False", description: "앞 칸에 몬스터가 있는가", costs: false },
  { name: "on_coin()", returns: "True/False", description: "지금 칸에 동전이 있는가", costs: false },
  { name: "at_exit()", returns: "True/False", description: "지금 칸이 출구인가", costs: false },
];

export function GameApiHelp() {
  return (
    <div className="game-api">
      <table className="cases">
        <thead>
          <tr>
            <th>함수</th>
            <th>돌려주는 값</th>
            <th>설명</th>
            <th>행동 수</th>
          </tr>
        </thead>
        <tbody>
          {GAME_API.map((f) => (
            <tr key={f.name}>
              <td>
                <code>{f.name}</code>
              </td>
              <td>{f.returns}</td>
              <td>{f.description}</td>
              <td>{f.costs ? "1" : "0"}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="muted">import 없이 바로 쓴다. 행동 수가 상한을 넘으면 멈춘다.</p>
    </div>
  );
}
