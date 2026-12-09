# 주문 시스템 · 2026-12-05 · building/house

<!-- 자동 생성: scripts/render.py. 고칠 때는 같은 이름의 .json을 고치고 다시 만든다. -->

| 번호 | 부위 | 상태 | 실제 대상 | 원인 | 먼저 할 일 |
|---|---|---|---|---|---|
| 1 | `pillar-3` 기둥 3 (주문) | 고장 | `src/order/` | 주문↔결제 순환 의존 (`order.ts:42`) | 결제 호출을 이벤트로 분리 |
| 2 | `pillar-1` 기둥 1 (장바구니) | 흔들림 | `src/cart/` | 1번에 묶임 | 1번을 고치면 같이 풀림 |

그림: [house.svg](house.svg) · 번짐: spread-pillar-1-pillar-3

## 고를 수 있는 공사 (비유 → 실제)

| 번호 | 부위 | 고르기 | 공사 (비유) | 실제 작업 | 바뀌는 파일 |
|---|---|---|---|---|---|
| 1 | `pillar-3` | A | 엉킨 철근 끊고 우편함 두기 | `payment.charge()` 직접 호출 → `OrderPlaced` 이벤트 | order.ts, payment.ts, events.ts |
| 1 | `pillar-3` | B | 두 기둥 사이에 받침대 하나 끼우기 | `PaymentPort` 인터페이스로 뒤집고 주입 | order.ts, payment.ts, ports.ts |

정상 부위: `pillar-2` 기둥 2 (회원) = `src/user/`, `roof` 지붕 (화면) = `src/pages/`
