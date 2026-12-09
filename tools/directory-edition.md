<!-- block:draw-intro -->
## 3. 스펙 쓰고 그리기: 템플릿을 베끼고 상태만 바꾼다

그림은 JSON 스펙 하나로 정한다. `docs/analogy/<주제>.json`에 먼저 쓰고, 그 스펙대로 템플릿을 고쳐 그린다.

<!-- block:draw-how -->
그림은 `templates/` 안의 템플릿을 베껴서 만든다. 템플릿에는 부위마다 세 가지 모양(`-ok`, `-warn`, `-broken`)이 이미 그려져 있고 하나만 보이게 되어 있다. 새로 그리는 것은 라벨뿐이다. 도형의 좌표는 고치지 않는다.

1. **베끼기**: 스펙의 `template`에 맞는 파일(예: `templates/building/house.svg`)을 `docs/analogy/<주제>.svg`로 복사한다.
2. **상태 바꾸기**: `state`에 적은 부위마다 `<g id="<부위>-ok">`에 `display="none"`을 넣고, `<g id="<부위>-<상태>" display="none">`에서 `display="none"`을 지운다. 한 부위에서 보이는 모양은 항상 하나다.
3. **번짐 금 켜기**: `spread`의 쌍마다 `<polyline id="spread-<a>-<b>" …>`에서 `display="none"`을 지운다. id의 순서는 parts.md에 적힌 쌍의 순서다(스펙에 거꾸로 적었어도 같다).
4. **라벨 쓰기**: `<g id="tags"></g>` 안에 아래 조각을 넣는다. 좌표는 [references/parts.md](references/parts.md)에서 읽는다. `AX`, `AY`는 그 부위의 "라벨 점", `LX`는 그 템플릿의 "라벨 칸 x"다.
   - 라벨을 붙일 부위: `tags`에 있는 부위 전부(문제 라벨), 그리고 `map`에 `name`이 있는데 tag가 없는 부위(이름표).
   - 순서와 높이: `AY`가 작은 것부터 쓴다. 첫 라벨의 `LY`는 자기 `AY`다. 그다음부터는 자기 `AY`와 "앞 라벨의 `LY` + 간격" 중 큰 쪽이다. 간격은 앞 라벨이 문제 라벨이면 32, 이름표면 20이다. 번호(`n`)는 고칠 순서라서 그림에서는 위부터 차례대로가 아닐 수 있다.
   - 라벨은 한 줄로 쓰고 줄을 나누지 않는다. 글자는 `LX`에서 시작한다.
   - `LX-8`, `AY+4` 같은 식은 계산한 숫자로 적는다. 글자 속 `&`, `<`, `>`는 `&amp;`, `&lt;`, `&gt;`로 적는다.

   문제 라벨. `N`은 tag의 `n`이다. `name`이 없으면 `이름 · `을 빼고, `ref`가 없으면 마지막 줄을 뺀다.

   ```svg
   <polyline points="AX,AY LX-8,LY LX-2,LY" fill="none" stroke="#232327" stroke-width="0.8"/>
   <circle cx="AX" cy="AY" r="8" fill="#232327"/>
   <text x="AX" y="AY+4" text-anchor="middle" font-family="Pretendard, 'Apple SD Gothic Neo', 'Malgun Gothic', sans-serif" font-size="11" font-weight="600" fill="#FFFFFF">N</text>
   <text x="LX" y="LY+4" font-family="Pretendard, 'Apple SD Gothic Neo', 'Malgun Gothic', sans-serif" font-size="12" font-weight="600" fill="#232327">N 이름 · 상태: 원인</text>
   <text x="LX" y="LY+18" font-family="ui-monospace, Consolas, monospace" font-size="11" fill="#6E6E76">근거</text>
   ```

   이름표 (멀쩡한 부위).

   ```svg
   <polyline points="AX,AY LX-8,LY LX-2,LY" fill="none" stroke="#A4A4AC" stroke-width="0.6"/>
   <circle cx="AX" cy="AY" r="1.8" fill="#A4A4AC"/>
   <text x="LX" y="LY+4" font-family="Pretendard, 'Apple SD Gothic Neo', 'Malgun Gothic', sans-serif" font-size="11" fill="#6E6E76">이름</text>
   ```
5. **틀 넓히기** (넘칠 때만): 라벨 칸의 너비는 170이다. 글자 폭을 한글 한 자 12, 그 밖의 글자 7로 어림해서(근거 줄은 글자 종류와 상관없이 한 자 7) 번호와 이름까지 넣은 가장 긴 줄이 158을 넘으면, 넘는 만큼 `<svg>`의 `width`, `viewBox`의 셋째 값, 바탕 `<rect>`의 `width`를 똑같이 늘린다. 마지막 라벨의 아래 끝(근거가 있으면 `LY+28`, 없으면 `LY+14`)이 그림 틀의 아래(`viewBox`의 둘째 값 + 넷째 값)를 넘으면, 넘는 만큼 `height`, `viewBox`의 넷째 값, `<rect>`의 `height`를 늘린다.
6. **대응표 쓰기**: `docs/analogy/<주제>.md`를 [examples/house.md](examples/house.md)와 같은 꼴로 쓴다. 번호 표(문제 부위만, 번호 순), 그림 링크와 번짐, "고를 수 있는 공사" 표(`options`가 있는 부위만, 부위마다 A부터), 정상 부위 한 줄(parts.md 표의 순서대로) 순서다. 칸에는 스펙의 값을 줄이거나 바꾸지 않고 그대로 옮긴다. 번짐이 없으면 번짐은 적지 않는다. 표 칸 안의 `|`는 `\|`로 적는다.
7. **확인**: 부위마다 보이는 모양이 하나인지, 라벨 글자가 서로 겹치지 않는지, 그림의 번호가 표의 번호와 같은지 본다.

부위 id는 parts.md의 표에 있는 것만 쓴다. 완성된 모습은 [examples/house.svg](examples/house.svg)를 참고한다.

<!-- block:draw-source -->
`docs/analogy/*.json`이 원본이다. 그림을 바꿀 때는 스펙을 먼저 고치고, `.svg`와 `.md`를 스펙에 맞춰 다시 만든다.

<!-- block:show -->
1. **요약 그림** (항상): 만든 `.svg`의 내용을 대화의 SVG 표시 도구(인라인 시각화, 위젯, 아티팩트 등)로 띄운다. 띄울 때는 `<svg>`의 `width`와 `height`를 `width="100%"` 하나로 바꿔 폭에 맞춘다. 그런 도구가 없으면 `.svg` 파일 링크를 준다.

<!-- block:redraw -->
6. **그림과 대응표 갱신**: 스펙에서 고친 부위의 state·spread·tag를 지우고, `map`의 `target`이 바뀌었으면 고친 뒤, 3장의 순서대로 `.svg`와 `.md`를 다시 만든다. 새로 생긴 문제가 있으면 그것도 넣는다. 이 그림이 곧 "고친 뒤 그림"이다.

<!-- block:values -->
값은 아래 표와 같다.
