# PXD — Product Experience Director

**English** · [한국어](#한국어)

PXD is a Claude Code plugin that runs a small AI product team over your web or Android app. A product strategist, a UX planner, a persona researcher, **blind synthetic users**, a CX/growth analyst, a design strategist, a product designer, a UI quality auditor, an evidence/QA analyst and an implementation agent audit the product. They design rendered A/B/C prototypes, change the code on an isolated branch, and re-test it. Every finding is tied to evidence on disk: screenshots, measurements, tester logs. Anything not checked is reported as not verified.

It combines the methods of seven open-source projects. Six are MIT (credited in `THIRD_PARTY_NOTICES.md`, commits pinned in `upstream-lock.json`). One has no license, so its ideas were re-implemented without copying anything.

## Install

```text
/plugin marketplace add junefiv/product-experience-director
/plugin install pxd@product-experience-director
```

From a local clone:

```text
/plugin marketplace add C:\path\to\product-experience-director
/plugin install pxd@product-experience-director
```

Requirements:
- **Python 3.10+**. The core tools use only the standard library.
- **Python Playwright** with Chromium, for web measurement and prototype screenshots: `pip install playwright && python -m playwright install chromium`
- **Node 18+**, for the bundled MCP servers. The browser server runs `@playwright/mcp` through `npx`. The Android server has no dependencies.
- **Android:** `adb` (Android SDK platform-tools) and one connected test device. `ADB` / `PXD_ANDROID_SERIAL` override the defaults.

## Use

```text
/pxd audit http://localhost:3000 --depth quick
/pxd simulate android:com.example.app
/pxd improve --depth standard
```

If plain `/pxd` clashes with another command, use `/pxd:pxd …`. Output goes to `.pxd/runs/<run_id>/` in your project. Add `.pxd/` to `.gitignore` unless you want to keep runs.

### Modes

| Mode | What it does | Changes code? |
|---|---|---|
| `discover` | Product value, jobs to be done, competitors and substitutes (cited), switching cost, Kano, hypotheses | no |
| `persona` | Versioned personas with patience, retries and give-up conditions, plus blind scenarios | no |
| `simulate` | Fresh blind synthetic users try real goals; flags such as TASK_FAILED, FALSE_SUCCESS, DISCOVERABILITY | no |
| `benchmark` | The same personas and goals on competitors | no |
| `ux` | Synthetic runs + cognitive walkthrough + information-architecture check | no |
| `cx` | 9-stage journey, HVA hypothesis vs observed, steps and time to value, value gap, optional analytics calibration | no |
| `ui` | Measured render (web 360/768/1280, Android uiautomator), 16-category sweep, 0-4 design review | no |
| `plan` | Opportunity tree, as-is/to-be flows, feature decisions, stories, screen specs | no |
| `design` | Design system + rendered HTML prototypes (as-is, A minimal, B UX, C redesign), re-tested by synthetic users | prototypes only |
| `compare` | 2-3 designs or versions, same tests, one winner | no |
| `audit` | Combined product, UX, UI (and CX at standard/deep) audit, score and release gate | no |
| `improve` | audit → plan → design → **your approval** → implement on `pxd/<run_id>` → re-test → loop | yes, on a branch, after approval |
| `regression` | Re-run a baseline's tests; fixed / persisting / new / regressed / not re-tested | no |
| `full` | discover → audit → cx → benchmark → plan → design → compare → report (implementation only on approval) | after approval |

Depth: `quick` (3 personas, 1 run each), `standard` (4-5 personas, 3 runs on core tasks), `deep` (6+ personas, 3 runs on all tasks).

## What makes it trustworthy

- **Blind Context Isolation.** The `synthetic-user` agent's `tools:` contain only screen-driving MCP tools: Playwright browser actions, and the PXD Android server's tap, swipe, screenshot and screen text. It has no Read, Grep, Bash or web access, so it cannot see your code even if asked. Each run is a fresh agent.
- **Personas can fail.** Patience, retries, step budgets and give-up rules are mandatory, so a tester stops where a person would.
- **Evidence first.** `verified_success` is set by the evidence analyst, never by the tester. `pxd.py verify-evidence` downgrades any finding whose files are missing. Measurement, observed behaviour, expert judgement and synthetic opinion are kept apart.
- **Honest scores.** The PXD score (Product 20, UX 25, CX 20, UI 20, Accessibility 10, Resilience 5) is labelled *partial* when areas were not evaluated. Native upstream scores (/100, 0-4) are never averaged in. The release gate blocks on FALSE_SUCCESS, TASK_FAILED, critical accessibility failures and similar findings whatever the score; unverified candidates only make it conditional.
- **Regression never assumes.** A finding missing after a change counts as *fixed* only if the re-test re-produced its evidence. Otherwise it is *not re-tested*.
- **Positive findings are preserved.** Things that work are recorded and protected during `improve`.
- **Safe improve.** It needs explicit approval and works on a branch. It never pushes, deploys, merges or touches production data.

## Command-line tools

`python scripts/pxd.py <command>`: `init-run`, `validate`, `flags`, `adapt-uicheck`, `adapt-android`, `merge`, `verify-evidence`, `score`, `backlog`, `regress`, `compare-versions`, `memory add|query`, `calibrate`, `report`. Runners: `runners/web/uicheck.py`, `runners/web/render.py`, `runners/android/android_audit.py`, `runners/android/adb_mcp.js`.

Analytics calibration (V3): export a funnel from GA4, PostHog or Clarity as `step,users` CSV/JSON (see `docs/analytics-calibration.md`). Then run `pxd.py calibrate --real funnel.csv --synthetic synthetic.json`.

## Development

```text
python -m unittest discover -s tests -v
npx @anthropic-ai/claude-code plugin validate .
```

See `docs/DOGFOOD.md` for an end-to-end run on the seeded-defect demo (`examples/seeded-demo`) and what it found, including PXD's own bugs. See `docs/FINAL_REPORT.md` for what is implemented and verified.

---

## 한국어

PXD는 웹 앱이나 안드로이드 앱을 대상으로 작은 AI 제품팀을 돌리는 Claude Code 플러그인입니다. 서비스 기획자(전략), UX 플래너, 페르소나 리서처, **코드를 못 보는 가상 사용자**, CX·그로스 분석가, 디자인 전략가, 프로덕트 디자이너, UI 품질 검수자, 증거·QA 분석가, 구현 에이전트가 함께 일합니다. 서비스를 검수하고, 실제로 렌더링되는 A/B/C 프로토타입을 만들고, 별도 브랜치에서 코드를 고친 뒤 다시 테스트합니다. 모든 문제는 디스크에 남은 증거(스크린샷, 측정값, 테스트 기록)와 연결되고, 확인하지 못한 것은 "미검증"으로 표시됩니다.

7개 오픈소스의 방법론을 합쳤습니다. MIT 6개는 `THIRD_PARTY_NOTICES.md`에 출처를 밝히고 `upstream-lock.json`에 커밋을 고정했습니다. 라이선스가 없는 1개(autonboard)는 아무것도 복사하지 않고 개념만 새로 구현했습니다.

### 설치

```text
/plugin marketplace add junefiv/product-experience-director
/plugin install pxd@product-experience-director
```

로컬 폴더에서 설치:

```text
/plugin marketplace add C:\product-experience-director
/plugin install pxd@product-experience-director
```

필요한 것:
- **Python 3.10 이상**. 핵심 도구는 표준 라이브러리만 씁니다.
- **Python Playwright + Chromium**. 웹 측정과 프로토타입 스크린샷에 필요합니다.
- **Node 18 이상**. 브라우저 MCP와 안드로이드 MCP 서버에 필요합니다.
- **안드로이드:** `adb`와 연결된 테스트 기기 1대.

### 사용

```text
/pxd audit http://localhost:3000 --depth quick
/pxd simulate android:com.altheniskip.app
/pxd improve --depth standard
```

다른 명령과 이름이 겹치면 `/pxd:pxd …`로 실행합니다. 결과는 프로젝트의 `.pxd/runs/<run_id>/`에 저장됩니다.

### 모드

| 모드 | 하는 일 | 코드 수정 |
|---|---|---|
| `discover` | 제품 가치, JTBD, 경쟁·대체 수단(출처 표기), 전환 비용, Kano, 가설 | 없음 |
| `persona` | 인내심·재시도·포기 조건이 있는 페르소나와 블라인드 시나리오 | 없음 |
| `simulate` | 매번 새로운 가상 사용자가 실제 목표를 시도하고, 결과를 TASK_FAILED·FALSE_SUCCESS·DISCOVERABILITY 같은 플래그로 분류 | 없음 |
| `benchmark` | 같은 페르소나·목표로 경쟁 서비스 비교 | 없음 |
| `ux` | 가상 사용자 테스트, 인지적 워크스루, 정보 구조 점검 | 없음 |
| `cx` | 9단계 고객 여정, HVA 가설과 실제 비교, 가치 도달 단계·시간, 가치 격차, 실제 분석 데이터 보정 | 없음 |
| `ui` | 렌더링 측정(웹 360/768/1280, 안드로이드 uiautomator), 16개 영역 점검, 0~4점 디자인 리뷰 | 없음 |
| `plan` | 기회-해결 트리, 현재/개선 흐름, 기능 결정, 유저 스토리, 화면 명세 | 없음 |
| `design` | 디자인 시스템과 렌더링되는 HTML 프로토타입(현재안, A 최소 수정, B UX 최적화, C 재설계), 가상 사용자 재검증 | 프로토타입만 |
| `compare` | 시안 2~3개나 버전 비교, 같은 테스트로 승자 1개 선정 | 없음 |
| `audit` | 제품·UX·UI 종합 검수(standard 이상이면 CX 포함), 점수와 출시 판정 | 없음 |
| `improve` | 검수 → 기획 → 디자인 → **사용자 승인** → `pxd/<run_id>` 브랜치에 구현 → 재검수 → 반복 | 승인 후 브랜치에서만 |
| `regression` | 기준 실행과 같은 테스트로 고쳐짐·남음·새 문제·회귀·미재검증 구분 | 없음 |
| `full` | 전체 흐름(구현은 승인 시에만) | 승인 후 |

깊이: `quick`(페르소나 3명, 1회씩), `standard`(4~5명, 핵심 과제 3회), `deep`(6명 이상, 모든 과제 3회).

### 믿을 수 있게 만든 장치

- **블라인드 격리:** 가상 사용자 에이전트에는 화면 조작 도구만 주어집니다. 소스 코드를 읽거나 셸을 실행하는 도구가 아예 없습니다.
- **실패할 수 있는 페르소나:** 사람이 포기할 지점에서 멈춥니다. AI처럼 끝까지 밀어붙여 억지로 성공하지 않습니다.
- **증거 우선:** 성공 여부는 테스터가 아니라 증거 분석가가 판정합니다. 파일이 없는 주장은 자동으로 "미검증"으로 내려갑니다.
- **정직한 점수:** 평가하지 않은 영역이 있으면 "부분 점수"로 표시합니다. 원본 점수(/100, 0~4)는 섞지 않습니다. FALSE_SUCCESS나 치명적인 접근성 문제가 있으면 점수와 관계없이 출시를 막습니다.
- **회귀를 추측하지 않음:** 재검수에서 증거를 다시 확인한 문제만 "고쳐짐"으로 셉니다.
- **잘된 점 보존:** 잘 작동하는 요소를 기록하고, 개선 과정에서 건드리지 않게 지킵니다.

### 실제 검증 기록

`docs/DOGFOOD.md`에는 결함을 심어 둔 데모 앱으로 돌린 quick audit 결과와, 그 과정에서 발견해 고친 PXD 자체 버그 10건이 있습니다. `docs/FINAL_REPORT.md`에는 구현·검증·미검증 범위가 정리되어 있습니다.
