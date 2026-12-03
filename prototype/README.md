# Hairline 시제품: fault

[Hairline](https://github.com/lucasmarkes/hairline)(MIT, Lucas Markes)의 엔진과 그림 규칙으로 그린 "고장 난 정자" 그림이에요. 플러그인에는 아직 포함되지 않았어요.

- `fault.js`: 그림 코드. 맨 위 `PIERS` 세 줄만 바꾸면 다른 코드베이스를 그릴 수 있어요 (`sev`: 0 정상, 0.4 정도 위험, 1 고장).
- `hairline-fault.html`: 브라우저에서 바로 열리는 결과물. 슬라이더로 심각도를, 마우스로 기둥을 골라요.
- `fault-broken.svg`: PR이나 문서에 붙일 정지 그림 (심각도 최대, 고장 기둥을 고른 상태).

다시 만들기: Hairline 스킬을 설치한 뒤 `node <hairline-create>/build.mjs fault.js`.

`hairline-fault.html`에는 Hairline 엔진(kernel)이 그대로 들어 있고, 그 부분의 저작권은 원작자에게 있어요 (MIT).
