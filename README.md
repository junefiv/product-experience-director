# PXD — Product Experience Director

**English** · [한국어](#한국어)

**PXD tests your app with AI users, shows what gets in their way, fixes it with your approval, and tests it again.** A free plugin for Claude Code, for web and Android apps.

![Before and after: a habit app's landing page, sign-up and habit list change to clearer versions, then three new AI testers each add a habit. Before: 0 of 3. After: 3 of 3, after two rounds of fixes](docs/assets/hero.gif)

*A demo app with planted defects. The testers are AI personas, not real people. How this was done, every tester log and the limits: [v4-improve](examples/dogfood-run/v4-improve/README.md).*

## How it works

![Look, test, find, fix, test again. If a problem remains, go round again](docs/assets/how-it-works.svg)

**1. AI testers explore the app.** Each one has a persona, a goal and limited patience. This is a replay of five recorded sessions on the original demo app.

![Five phones side by side: AI personas tap through the app and say what confuses them. Three stop, two finish after a search](docs/assets/testers.gif)

**2. PXD turns what happened into findings.** Each finding points to a screenshot, a measurement or a tester log.

![Four findings: the page never says it is a habit app; it asks for phone and birthday before you can try it; the only way to add a habit is tiny dots; it says Saved when nothing was saved](docs/assets/findings.png)

**3. The fixes are made on a separate branch, after you approve. Then new testers try again.** On the demo, the first round of fixes got 1 of 3 testers through and showed a new problem with the time field. The second round got all 3 through.

## What is inside

PXD is a Claude Code plugin that runs a small AI product team over your web or Android app. A product strategist, a UX planner, a persona researcher, **blind synthetic users**, a CX/growth analyst, a design strategist, a product designer, a UI quality auditor, an evidence/QA analyst and an implementation agent audit the product. They design rendered A/B/C prototypes, change the code on an isolated branch, and re-test it. Every finding is tied to evidence on disk: screenshots, measurements, tester logs. Anything not checked is reported as not verified.

The skill, agents and workflow were written for this project, together with Claude. The design data, design search and web page measurement come from open source, and the testing methods build on earlier projects. See [What is original and what is not](#what-is-original-and-what-is-not).

## Just have the link?

Paste this into Claude Code, with your own app's address:

```text
Use https://github.com/junefiv/product-experience-director to check my app: http://localhost:3000
```

**PXD always starts with a question: which modes should it run?** Picking several is fine, and the user decides, not the assistant. A request like "check my app" does not name a mode yet. The choices:

- **Check the app:** `audit` all-round check with a score (best first run), `ui` looks and measurements, `ux` ease of use, `cx` the customer journey
- **Users and market:** `simulate` AI testers only, `persona` test users only, `benchmark` against competitors, `discover` customer needs
- **Improve:** `plan` a prioritised plan, `design` clickable prototypes, `compare` designs or versions, `improve` fixes in code after approval
- **Everything, or again:** `full` all steps, `regression` repeat an earlier run

An assistant that starts from this link:
1. asks the user to pick one or more modes from this list, explained in their language, before checking or installing anything. The full wording is in `skills/pxd/templates/mode-picker.md`;
2. asks before installing the plugin, then runs `/pxd <picked modes> <app address>`;
3. without the plugin, follows "Working from a link or a clone" in `skills/pxd/SKILL.md`.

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
/pxd http://localhost:3000
```

Without a mode name, PXD first explains the modes and lets you pick **one or several**, then asks how thorough to be. Nothing runs until you have chosen. To skip the questions, type the modes yourself:

```text
/pxd audit http://localhost:3000 --depth quick
/pxd ui cx http://localhost:3000 --depth quick
/pxd simulate android:com.example.app
/pxd improve --depth standard
```

If plain `/pxd` clashes with another command, use `/pxd:pxd …`. Output goes to `.pxd/runs/<run_id>/` in your project. Add `.pxd/` to `.gitignore` unless you want to keep runs.

### Modes

![The 14 modes in four groups: check the app, users and market, improve, everything or again](docs/assets/modes.svg)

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

![A tester gets the screen, a persona, a goal and basic gestures. It never gets source code, earlier results, the button's location or the expected answer](docs/assets/blind-testers.svg)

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

## What is original and what is not

Lines in this repository, without docs and examples:

| Part | Written here | Vendored, unmodified | Written here |
|---|---:|---:|---:|
| Skill, workflows and agent prompts | 926 | 0 | 100% |
| Code, including tests | 2,303 | 4,389 | 34% |
| JSON schemas | 223 | 0 | 100% |
| **Total** | **3,452** | **4,389** | **44%** |

`vendor/` also holds about 58,900 lines of design data (CSV and JSON) from ui-ux-pro-max-skill. "Written here" means new text and code, written together with Claude. It does not mean every idea is new.

**Added by PXD:** the Android audit runner and MCP server, the evidence check that downgrades findings without files, merging findings across agents, the score and release gate, regression that separates *fixed* from *not re-tested*, and the 14 modes that connect them.

**Taken from other projects:**

| Project | What PXD uses |
|---|---|
| [ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | Design data and search code, vendored |
| [ui-ux-audit-skill](https://github.com/EnchStyle/ui-ux-audit-skill) | Web measurement script, vendored; the 16-category sweep |
| [ux-stranger](https://github.com/BigDaveP/ux-stranger) | The blind tester with screen-only tools; flag rules and thresholds in `scripts/pxdlib/flags.py` |
| [user-simulation](https://github.com/PabloManzoni/user-simulation) | Per-screen persona reactions and heuristics |
| [tardigrade](https://github.com/noemit/tardigrade) | Evidence-backed finding cards |
| [design-review](https://github.com/humbleteam/design-review) | 0-4 score bands and Before / After / Why |
| [autonboard](https://github.com/productlayers/autonboard) | General ideas only. It has no license, so nothing was copied |

The first six are MIT. Details are in `THIRD_PARTY_NOTICES.md`, and exact commits are in `upstream-lock.json`.

## Development

```text
python -m unittest discover -s tests -v
npx @anthropic-ai/claude-code plugin validate .
```

See `docs/DOGFOOD.md` for an end-to-end run on the seeded-defect demo (`examples/seeded-demo`) and what it found, including PXD's own bugs. See `docs/FINAL_REPORT.md` for what is implemented and verified.

---

## 한국어

**PXD는 AI 사용자에게 앱을 써 보게 하고, 어디서 막히는지 찾아 승인을 받은 뒤 고치고, 다시 검사합니다.** 웹과 안드로이드 앱에 쓸 수 있는 무료 Claude Code 플러그인입니다.

*맨 위 그림은 결함을 일부러 심은 데모 앱을 실제로 고친 전후입니다. 처음 써 보는 AI 테스터 3명 중 0명이 성공하던 앱이, 두 번 고친 뒤 3명 모두 성공했습니다. 테스터는 실제 사람이 아닌 AI 페르소나입니다. 진행 방식, 전체 기록, 한계는 [v4-improve](examples/dogfood-run/v4-improve/README.md)에 있습니다.*

### 어떻게 개선하나요?

![살펴보기, 써 보기, 문제 찾기, 고치기, 다시 검사. 문제가 남으면 한 번 더 돕니다](docs/assets/how-it-works.ko.svg)

**1. AI 테스터들이 앱을 써 봅니다.** 저마다 성격, 목표, 인내심이 다릅니다. 아래는 원래 데모 앱에서 기록한 테스트 5건을 재현한 것입니다.

![휴대폰 다섯 대에서 AI 페르소나들이 동시에 앱을 써 보며 헷갈리는 점을 말합니다. 세 명은 멈추고 두 건은 헤맨 끝에 마칩니다](docs/assets/testers.gif)

**2. 막힌 지점을 증거와 함께 정리합니다.** 문제마다 화면, 측정값, 테스트 기록 중 하나가 연결됩니다.

![찾은 문제 네 가지: 습관 앱이라는 설명이 없음, 써 보기도 전에 전화번호와 생일을 요구함, 습관 추가 버튼이 작은 점 세 개뿐임, 저장하지 않고 저장됐다고 함](docs/assets/findings.png)

**3. 승인을 받아 별도 브랜치에서 고치고, 새 테스터가 다시 써 봅니다.** 데모에서는 첫 수정 뒤 3명 중 1명만 성공했고 시간 입력칸의 새 문제가 드러났습니다. 한 번 더 고친 뒤 3명 모두 성공했습니다.

### 구성

PXD는 웹 앱이나 안드로이드 앱을 대상으로 작은 AI 제품팀을 돌리는 Claude Code 플러그인입니다. 서비스 기획자(전략), UX 플래너, 페르소나 리서처, **코드를 못 보는 가상 사용자**, CX·그로스 분석가, 디자인 전략가, 프로덕트 디자이너, UI 품질 검수자, 증거·QA 분석가, 구현 에이전트가 함께 일합니다. 서비스를 검수하고, 실제로 렌더링되는 A/B/C 프로토타입을 만들고, 별도 브랜치에서 코드를 고친 뒤 다시 테스트합니다. 모든 문제는 디스크에 남은 증거(스크린샷, 측정값, 테스트 기록)와 연결되고, 확인하지 못한 것은 "미검증"으로 표시됩니다.

스킬, 에이전트, 전체 작업 흐름은 이 프로젝트에서 Claude와 함께 새로 썼습니다. 디자인 데이터와 검색, 웹 화면 측정은 오픈소스를 가져다 썼고, 테스트 방법은 앞선 프로젝트들을 바탕으로 했습니다. 자세한 내용은 [직접 만든 것과 가져온 것](#직접-만든-것과-가져온-것)에 있습니다.

### 링크만 받으셨나요?

Claude Code에 아래처럼 붙여넣고, 주소만 본인 앱으로 바꾸세요.

```text
https://github.com/junefiv/product-experience-director 이 스킬로 내 앱 검수해줘: http://localhost:3000
```

바로 실행하지 않고, 어떤 모드가 있는지 설명한 뒤 무엇을 할지 먼저 물어봅니다.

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
/pxd http://localhost:3000
```

모드를 적지 않으면 모드별 설명을 보여주고 **여러 개를 고를 수 있게** 물어본 뒤, 얼마나 꼼꼼히 볼지 확인합니다. 고르기 전에는 아무것도 실행하지 않습니다. 질문 없이 시작하려면 모드를 직접 적으세요.

```text
/pxd audit http://localhost:3000 --depth quick
/pxd ui cx http://localhost:3000 --depth quick
/pxd simulate android:com.example.app
/pxd improve --depth standard
```

다른 명령과 이름이 겹치면 `/pxd:pxd …`로 실행합니다. 결과는 프로젝트의 `.pxd/runs/<run_id>/`에 저장됩니다.

### 모드

![14가지 모드를 앱 검수, 사용자·시장, 개선, 전체·재검수로 묶은 그림](docs/assets/modes.ko.svg)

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

![테스터는 앱 화면, 페르소나, 목표, 기본 조작만 받습니다. 소스 코드, 이전 결과, 버튼 위치, 정답은 받지 않습니다](docs/assets/blind-testers.ko.svg)

- **블라인드 격리:** 가상 사용자 에이전트에는 화면 조작 도구만 주어집니다. 소스 코드를 읽거나 셸을 실행하는 도구가 아예 없습니다.
- **실패할 수 있는 페르소나:** 사람이 포기할 지점에서 멈춥니다. AI처럼 끝까지 밀어붙여 억지로 성공하지 않습니다.
- **증거 우선:** 성공 여부는 테스터가 아니라 증거 분석가가 판정합니다. 파일이 없는 주장은 자동으로 "미검증"으로 내려갑니다.
- **정직한 점수:** 평가하지 않은 영역이 있으면 "부분 점수"로 표시합니다. 원본 점수(/100, 0~4)는 섞지 않습니다. FALSE_SUCCESS나 치명적인 접근성 문제가 있으면 점수와 관계없이 출시를 막습니다.
- **회귀를 추측하지 않음:** 재검수에서 증거를 다시 확인한 문제만 "고쳐짐"으로 셉니다.
- **잘된 점 보존:** 잘 작동하는 요소를 기록하고, 개선 과정에서 건드리지 않게 지킵니다.

### 직접 만든 것과 가져온 것

문서와 예제를 뺀 줄 수입니다.

| 구분 | 직접 만든 것 | 그대로 가져온 것 | 직접 만든 비율 |
|---|---:|---:|---:|
| 스킬·워크플로·에이전트 프롬프트 | 926 | 0 | 100% |
| 코드(테스트 포함) | 2,303 | 4,389 | 34% |
| JSON 스키마 | 223 | 0 | 100% |
| **합계** | **3,452** | **4,389** | **44%** |

이와 별도로 `vendor/`에는 ui-ux-pro-max-skill의 디자인 데이터(CSV·JSON)가 약 58,900줄 있습니다. "직접 만든 것"은 Claude와 함께 새로 쓴 글과 코드를 뜻하며, 모든 아이디어가 독창적이라는 뜻은 아닙니다.

- **PXD가 더한 것:** 안드로이드 점검 도구와 MCP 서버, 증거 파일이 없는 문제를 낮추는 검사, 여러 에이전트의 결과 병합, 점수와 출시 판정, "고쳐짐"과 "미재검증"을 구분하는 재검사, 이를 잇는 14개 모드
- **그대로 가져온 것:** `ui-ux-pro-max-skill`의 디자인 데이터·검색 코드, `ui-ux-audit-skill`의 웹 화면 측정 스크립트
- **방법을 따온 것:** `ux-stranger`(화면만 보는 테스터, `flags.py`의 판정 규칙과 기준값), `user-simulation`(화면별 페르소나 반응), `tardigrade`(증거가 붙은 문제 카드), `design-review`(0~4점 평가), `ui-ux-audit-skill`(16개 영역 점검)
- **개념만 참고한 것:** `autonboard`. 라이선스가 없어 아무것도 복사하지 않았습니다.

나머지 6개는 MIT 라이선스입니다. 링크와 세부 출처는 `THIRD_PARTY_NOTICES.md`에, 정확한 커밋은 `upstream-lock.json`에 있습니다.

### 실제 검증 기록

`docs/DOGFOOD.md`에는 결함을 심어 둔 데모 앱으로 돌린 quick audit 결과와, 그 과정에서 발견해 고친 PXD 자체 버그 10건이 있습니다. `docs/FINAL_REPORT.md`에는 구현·검증·미검증 범위가 정리되어 있습니다.
