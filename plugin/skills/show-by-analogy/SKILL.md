---
name: show-by-analogy
description: 코드 구조나 문제를 비개발자도 한눈에 보게 일상 비유 그림(SVG)과 근거 블록으로 보여 준다. 결과물 종류에 맞는 세계와 건물 모양을 고르고, 부위마다 미리 그려 둔 정상·흔들림·고장 모습 중 지금 상태를 골라 보여 준다. "그림으로 보여줘", "시각화해줘", "비유 그림", "구조 그려줘", "한눈에 보이게", "show by analogy", "visualize" 키워드에 발동. 글로 된 비유 설명은 explain-by-analogy.
---

# Show by Analogy: 그림(비유) ‖ 근거(실제)

**비유는 SVG 그림 한 장**이고, 괄호 태그는 그림 위 라벨이 된다. **실제는 그림 아래 근거 블록**이고, 파일:라인·명칭·에러 원문을 그대로 쓴다.

## 1. 세계 고르기: 결과물 종류로 정한다

| 만드는 것 | 세계 | 상태 |
|---|---|---|
| 웹앱·서비스·API 서버 | 건물 `building` | 사용 가능 |
| 데이터 처리·배치·파이프라인 | 주방 | 준비 중 |
| 성능·실시간 중심 (게임, 스트리밍) | 자동차 | 준비 중 |

준비 중인 세계에 해당하면 건물 그림에 억지로 넣지 않는다. 그림 없이 글 비유로 대신하고, 그림 세계가 아직 없다고 한 줄 밝힌다. 그림 한 장에 세계는 하나만 쓴다.

## 2. 건물 모양 고르기: 아키텍처로 정한다

| 템플릿 | 언제 |
|---|---|
| `templates/building/house.svg` 단독주택 | 한 덩어리 앱 (모놀리스) |
| `templates/building/complex.svg` 아파트 단지 | 여러 서비스로 쪼갠 구조 (마이크로서비스) |
| `templates/building/mixed-use.svg` 상가주택 | 프론트엔드와 백엔드가 나뉜 구조 |

부위 id, 각 부위의 뜻, 라벨 좌표와 흔들 축은 [references/parts.md](references/parts.md)에 있다. 표에 없는 개념은 부위에 붙이지 않는다. 맞는 모양이 없으면(서버리스, CLI, 라이브러리 등) 글 비유로 대신한다.

## 3. 상태 고르기: 미리 그려 둔 모습 중에서 고른다

템플릿의 모든 부위는 세 가지 모습을 이미 갖고 있다. 새로 그리지 않고 **지금 상태에 맞는 모습을 켜기만** 한다.

| 상태 | 언제 | 그림 |
|---|---|---|
| `ok` 정상 | 문제 없음 | 가는 회색 선 |
| `warn` 흔들림 | 아직 돌아가지만 위험함 (강결합, 테스트 없음, 과부하, 곧 만료될 의존성) | 진한 선, 살짝 기울고 실금(점선). 애니메이션을 켜면 흔들흔들 |
| `broken` 고장 | 지금 깨져 있음 (빌드·테스트 실패, 순환 의존, 런타임 에러) | 진한 선, 내려앉고 크게 기울고 금이 끝까지 가고 조각이 떨어짐. 선 부위는 끊긴 점선 |

템플릿을 결과 경로(예: `docs/analogy/<주제>.svg`)로 복사한 뒤, 상태를 바꿀 부위마다 두 군데만 고친다.

```svg
<g id="pillar-3">
  <g id="pillar-3-ok" display="none">      <!-- 원래 보이던 것에 display="none"을 넣고 -->
  <g id="pillar-3-warn" display="none">
  <g id="pillar-3-broken">                 <!-- 고를 상태에서 display="none"을 뺀다 -->
```

도형과 좌표는 절대 고치지 않는다. 문제가 있는 부위만 바꾸고 나머지는 `ok`로 둔다. 진한 선은 문제를 뜻하므로 많아지면 아무것도 강조되지 않는다.

**흔들림 애니메이션 (선택)**: 결과 그림을 브라우저나 문서에서 볼 때는 `warn` 부위를 실제로 흔들 수 있다. 켜 둔 `<g id="부위-warn">` 바로 안쪽 첫 줄에 넣는다. (px, py)는 parts.md의 흔들 축이다.

```svg
<animateTransform attributeName="transform" type="rotate" values="-3 {px} {py};3 {px} {py};-3 {px} {py}" dur="1.1s" repeatCount="indefinite"/>
```

GitHub PR 미리보기처럼 애니메이션이 안 도는 곳에서도 기울어진 정지 모습으로 보이니 그대로 둬도 된다.

**라벨**: `<g id="tags">` 안에 문제 부위마다 하나씩 넣는다. lx는 parts.md의 라벨 칸 x, (ax, ay)는 라벨 점이다. ly는 처음엔 ay이고, 라벨이 여럿이면 ay 순으로 정렬한 뒤 앞 라벨보다 최소 32 아래로 내린다.

```svg
<circle cx="{ax}" cy="{ay}" r="2.5" fill="#232327"/>
<polyline points="{ax},{ay} {lx-8},{ly} {lx-2},{ly}" fill="none" stroke="#232327" stroke-width="0.8"/>
<text x="{lx}" y="{ly+4}" font-family="sans-serif" font-size="12" font-weight="600" fill="#232327">(고장: 순환 의존)</text>
<text x="{lx}" y="{ly+18}" font-family="monospace" font-size="11" fill="#6E6E76">order.ts:42</text>
```

라벨은 `(상태: 원인)` 꼴로 짧게 쓴다. 완성 예시는 `examples/`에 있다.

## 4. 출력

```
**비유로**
[그림](docs/analogy/order-cycle.svg)
한두 문장으로 장면을 설명한다. 어느 기둥이 흔들리고 어느 기둥이 무너졌는지. 괄호 태그를 빼도 읽히게 쓴다.

**실제로는**
산문 위주로 쓴다. 파일:라인, 명령어, 에러 원문은 그대로 둔다.
```

스타일 값은 [references/style.md](references/style.md)에 있다. 선 그림 스타일은 Lucas Markes의 [Hairline](https://github.com/lucasmarkes/hairline)(MIT)에서 영향을 받았다.
