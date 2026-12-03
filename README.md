# show-by-analogy

코드 구조나 문제를 비개발자도 한눈에 볼 수 있게 **일상 비유 그림(SVG)**과 **근거 블록**으로 보여 주는 Claude Code 스킬이에요.

![예시: 순환 의존](skills/show-by-analogy/examples/house.svg)

## 설치

```
/plugin marketplace add uiwwsw/show-by-analogy
/plugin install show-by-analogy@show-by-analogy
```

## 지금 되는 것

- 건물 세계, 세 가지 모양: 단독주택(모놀리스), 아파트 단지(마이크로서비스), 상가주택(프론트·백 분리)
- 상태 표시: 위험, 금, 연기, 공사중. 라벨은 자동으로 배치돼요

주방(데이터 파이프라인)과 자동차(성능) 세계는 준비 중이에요.

## 구조

- `skills/show-by-analogy/SKILL.md`: 세계와 모양 고르는 규칙, 부위 대응표
- `scripts/gen_templates.py`: 공통 스타일로 템플릿 생성 (템플릿은 손으로 고치지 않아요)
- `scripts/apply.py`: 스펙 JSON을 받아 상태와 라벨을 입힌 그림 출력
- `references/style.md`: 공통 스타일 가이드

## 라이선스

MIT
