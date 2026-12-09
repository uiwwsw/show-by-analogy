# 부위 표 (자동 생성: tools/build.py, 직접 고치지 않음)

스펙(`state`, `tags`, `map`)에 쓰는 부위 id와 `spread`에 쓰는 쌍이에요. 좌표는 `scripts/render.py`가 계산해요.

## `building/house` 단독주택

언제: 한 덩어리 앱 (모놀리스)

| id | 그림 | 뜻 |
|---|---|---|
| `foundation` | 기초 | 런타임·프레임워크·DB |
| `pipe` | 배관 | 데이터 흐름·큐 |
| `pillar-1` | 기둥 1 | 핵심 모듈 (왼쪽부터 계층 순) |
| `pillar-2` | 기둥 2 | 핵심 모듈 (왼쪽부터 계층 순) |
| `pillar-3` | 기둥 3 | 핵심 모듈 (왼쪽부터 계층 순) |
| `door` | 출입문 | 외부 API·인증 |
| `floor` | 층 바닥 | 공유 계층 (공통 유틸, 전역 상태) |
| `roof` | 지붕 | UI·진입점 |

spread 쌍: `["pillar-1", "pillar-2"]`, `["pillar-2", "pillar-3"]`, `["pillar-1", "pillar-3"]`, `["door", "pillar-1"]`

## `building/complex` 아파트 단지

언제: 여러 서비스로 쪼갠 구조 (마이크로서비스)

| id | 그림 | 뜻 |
|---|---|---|
| `foundation` | 공용 부지 | 공용 인프라·공유 DB |
| `net-1` | 도로 1 | 1동↔2동 호출 |
| `net-2` | 도로 2 | 2동↔3동 호출 |
| `svc-1` | 1동 | 핵심 서비스 |
| `svc-2` | 2동 | 서비스 2 |
| `svc-3` | 3동 | 서비스 3 |
| `door` | 정문 | 게이트웨이·외부 진입 |

spread 쌍: `["svc-1", "svc-2"]`, `["svc-2", "svc-3"]`, `["svc-1", "svc-3"]`, `["door", "svc-1"]`

## `building/mixed-use` 상가주택

언제: 프론트엔드와 백엔드가 나뉜 구조

| id | 그림 | 뜻 |
|---|---|---|
| `foundation` | 기초 | 런타임·DB |
| `pipe` | 배관 | 데이터 흐름 |
| `shop` | 1층 상가 | 프론트엔드 |
| `awning` | 차양 | (장식, 대응 개념 없음) |
| `door` | 출입문 | 사용자 진입 |
| `stairs` | 계단 | 프론트↔백 API |
| `floor` | 층 바닥 | 공유 타입·API 계약 |
| `office` | 2층 사무실 | 백엔드 |
| `roof` | 옥상 | 배포·호스팅 |

spread 쌍: `["door", "stairs"]`, `["shop", "office"]`, `["stairs", "office"]`

## `detail/module` 기둥 확대

언제: 고장 난 부위 하나를 크게: 안쪽 파일·클래스 여섯 개까지

| id | 그림 | 뜻 |
|---|---|---|
| `base` | 받침 | 이 모듈이 기대는 것 (프레임워크, DB 연결) |
| `body` | 기둥 몸통 | 모듈 전체 |
| `brick-1` | 벽돌 1 | 파일 또는 클래스 하나 (위가 상위 계층) |
| `brick-2` | 벽돌 2 | 파일 또는 클래스 하나 (위가 상위 계층) |
| `brick-3` | 벽돌 3 | 파일 또는 클래스 하나 (위가 상위 계층) |
| `brick-4` | 벽돌 4 | 파일 또는 클래스 하나 (위가 상위 계층) |
| `brick-5` | 벽돌 5 | 파일 또는 클래스 하나 (위가 상위 계층) |
| `brick-6` | 벽돌 6 | 파일 또는 클래스 하나 (위가 상위 계층) |

spread 쌍: `["brick-1", "brick-2"]`, `["brick-1", "brick-3"]`, `["brick-1", "brick-4"]`, `["brick-1", "brick-5"]`, `["brick-1", "brick-6"]`, `["brick-2", "brick-3"]`, `["brick-2", "brick-4"]`, `["brick-2", "brick-5"]`, `["brick-2", "brick-6"]`, `["brick-3", "brick-4"]`, `["brick-3", "brick-5"]`, `["brick-3", "brick-6"]`, `["brick-4", "brick-5"]`, `["brick-4", "brick-6"]`, `["brick-5", "brick-6"]`
