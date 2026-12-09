# show-by-analogy

코드 구조나 문제를 비개발자도 한눈에 볼 수 있게 **일상 비유 그림(SVG)**과 **근거 블록**으로 보여 주는 Claude Code 스킬이에요.

![예시: 순환 의존](plugin/skills/show-by-analogy/examples/house.svg)

## 설치

```
/plugin marketplace add uiwwsw/show-by-analogy
/plugin install show-by-analogy@show-by-analogy
```

### 스킬만 따로 쓰기

플러그인 없이 스킬로도 동작해요. `python3 tools/build.py`를 돌리면 저장소 루트에 `show-by-analogy.zip`이 생겨요.

- claude.ai / Claude 앱: 설정 → 기능(Capabilities) → 스킬에서 zip 업로드
- Claude Code: zip을 풀어 `~/.claude/skills/show-by-analogy/`에 두기

## 지금 되는 것

- 건물 세계, 세 가지 모양: 단독주택(모놀리스), 아파트 단지(마이크로서비스), 상가주택(프론트·백 분리)
- 상태 표시: 흔들림(warn), 고장(broken), 번짐 금, 번호 라벨, 부위 이름표. 어두운 화면에서도 보여요. JSON 스펙 하나로 그림과 대응표가 같이 생겨요
- 거꾸로 시키기: 문제 부위마다 비유로 된 선택지("엉킨 철근 끊기" 등)를 고르면, 짝으로 저장된 실제 코드 작업으로 옮겨서 고쳐요

주방(데이터 파이프라인)과 자동차(성능) 세계는 준비 중이에요.

## 구조

- `plugin/skills/show-by-analogy/SKILL.md`: 세계와 모양 고르는 규칙, 부위 대응표
- `plugin/skills/show-by-analogy/scripts/render.py`: 스펙(JSON) → 그림(SVG) + 대응표(MD). 표준 라이브러리만 써요
- `tools/build.py`: 템플릿, 부위 표, 예시, 아이콘 생성 (플러그인에는 포함되지 않아요)
- `references/style.md`: 공통 스타일 가이드
- `tests/`: 렌더러 테스트. `python3 -B -m unittest discover -s tests`

## 라이선스

MIT
