---
name: show-by-analogy
description: 코드 구조나 문제를 비개발자도 한눈에 보게 일상 비유 그림(SVG)과 근거 블록으로 보여 준다. 결과물 종류에 맞는 세계와 건물 모양을 고르고, 미리 만든 템플릿에 상태(위험·금·연기·공사중)와 라벨만 입힌다. "그림으로 보여줘", "시각화해줘", "비유 그림", "구조 그려줘", "한눈에 보이게", "show by analogy", "visualize" 키워드에 발동. 글로 된 비유 설명은 explain-by-analogy.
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

부위 id, 각 부위의 뜻, 라벨·연기를 놓을 좌표는 [references/parts.md](references/parts.md)에 있다. 표에 없는 개념은 부위에 붙이지 않는다. 맞는 모양이 없으면(서버리스, CLI, 라이브러리 등) 글 비유로 대신한다.

## 3. 그리기: 템플릿을 복사하고 정해진 것만 바꾼다

템플릿을 결과 경로(예: `docs/analogy/<주제>.svg`)로 복사한다. 도형 좌표는 절대 바꾸지 않는다. 바꿀 수 있는 건 아래 넷뿐이다.

**위험 (버그·장애 지점)**: 해당 `<g id="부위">` 안에서만 색을 바꾼다.
`#EEEAE2→#F6C9C5`, `#D9D3C7→#EBA39D`, `#C4BDAF→#DC8178`, `stroke="#4A4A4A"→stroke="#B3261E"`, `stroke-width="1.25"→"2"`.
선 부위(`pipe`, `net-*`)는 `stroke` 색을 `#DC8178`로 바꾼다. `stairs`는 안쪽 `stairs-0..5` 전부 바꾼다.

**공사중 (미완성·TODO)**: 같은 방식으로 `#EEEAE2→#F8E7B0`, `#D9D3C7→#EFD58A`, `#C4BDAF→#E2C266`, 그리고 그 `<g>`에 `stroke-dasharray="5 3"`을 넣는다.

**금 (순환 의존·강결합)**: `<g id="fx">` 안에 넣는다. (ax, ay)는 parts.md의 라벨 점.
```svg
<path d="M{ax-6},{ay-22} l7,9 l-6,7 l8,10 l-5,8 l6,9" fill="none" stroke="#B3261E" stroke-width="2" stroke-linecap="round"/>
```

**연기 (성능·과부하)**: `<g id="fx">` 안에 넣는다. (tx, ty)는 parts.md의 연기 점.
```svg
<circle cx="{tx}" cy="{ty-10}" r="9" fill="#8E8E8E" fill-opacity="0.55"/>
<circle cx="{tx+10}" cy="{ty-24}" r="12" fill="#8E8E8E" fill-opacity="0.55"/>
<circle cx="{tx+22}" cy="{ty-40}" r="8" fill="#8E8E8E" fill-opacity="0.55"/>
```

**라벨**: `<g id="tags">` 안에 강조한 부위마다 하나씩 넣는다. lx는 parts.md의 라벨 칸 x. ly는 처음엔 ay이고, 라벨이 여럿이면 ay 순으로 정렬한 뒤 앞 라벨보다 최소 32 아래로 내린다.
```svg
<circle cx="{ax}" cy="{ay}" r="3" fill="#B3261E"/>
<polyline points="{ax},{ay} {lx-8},{ly} {lx-2},{ly}" fill="none" stroke="#B3261E" stroke-width="1"/>
<text x="{lx}" y="{ly+4}" font-family="sans-serif" font-size="12" font-weight="600" fill="#B3261E">(순환 의존)</text>
<text x="{lx}" y="{ly+18}" font-family="monospace" font-size="11" fill="#666666">src/order.ts:42</text>
```

라벨은 괄호 태그 하나에 12자 이내로 쓴다. 강조는 실제 문제 수만큼만 한다. 완성 예시는 `examples/`에 있다.

## 4. 출력

```
**비유로**
[그림](docs/analogy/order-cycle.svg)
한두 문장으로 장면을 설명한다. 괄호 태그를 빼도 읽히게 쓴다.

**실제로는**
산문 위주로 쓴다. 파일:라인, 명령어, 에러 원문은 그대로 둔다.
```

## 5. 움직이는 버전 (선택): Hairline

사용자가 "움직이게", "인터랙티브", "슬라이더로" 같은 걸 원하거나 위험도를 단계로 보여 주고 싶을 때 쓴다. 지금은 **단독주택(모놀리스)에 기둥 셋** 구조만 된다.

색과 글자 대신 모양으로 위험을 보여 준다. 조금 위험한 기둥은 지붕과 틈이 벌어지고, 고장 난 기둥은 내려앉고 금이 가고 조각이 떨어지며 지붕이 기운다. 마우스를 올리면 지붕이 들리고 오른쪽 위에 근거(파일:라인)가 뜬다. 슬라이더는 전체 심각도를 0부터 최대까지 조절한다.

1. Hairline 스킬이 있는지 본다(`hairline-create` 폴더, 보통 `~/.claude/skills/` 아래). 없으면 사용자에게 설치를 묻는다: `npx skills add lucasmarkes/hairline`. 사용자가 원하지 않으면 3번까지의 정지 그림만 낸다.
2. [references/hairline-fault.md](references/hairline-fault.md)의 코드 블록을 `<주제>.js`로 저장하고 `PIERS` 세 줄만 바꾼다. 다른 줄은 건드리지 않는다.
3. `hairline-create` 폴더의 스크립트로 만들고 검사한다: `node <hairline-create>/build.mjs <주제>.js`, 그다음 `node <hairline-create>/validate.mjs hairline-<이름>.html`. 검사를 통과하지 못한 파일은 넘기지 않는다.
4. 결과물은 `hairline-<이름>.html`이다. 브라우저에서 열어 슬라이더와 마우스 동작을 확인한다. PR이나 채팅용 정지 그림은 3번의 건물 템플릿으로 따로 만든다. 고장 상태 예시는 `examples/fault-broken.svg`에 있다.

Hairline 엔진은 Lucas Markes의 MIT 라이선스 작업이다. 결과물을 공유할 때 출처를 밝힌다.

스타일 값은 [references/style.md](references/style.md)에 있다.
