# SETTING ↔ CREATION 오분류 사례 정리 및 프롬프트 수정 (2026-04-13)

## 배경

비결정성 논의는 보류하고, **골드 SETTING**인데 모델이 **CREATION**으로 분류하는 패턴만 집중해 `turn_eval_joint_intent_prompt.txt`를 보강했다. `code/utils/sync_turn_eval_to_config.py`로 `config4all.json`에 반영함.

## 어떤 턴에서 틀렸는지 (감사 보고서 기준)

출처: `.maestro/reports/2026-04-12/turn_eval_low_mid_high_tier_audit.md` 의 **의도 불일치** 표·표 중 **SETTING 행에 대해 predicted가 CREATION**인 케이스.

| 벤치 | id / 위치 | gold | predicted |
|------|-----------|------|-----------|
| Low | `smoke-001#t1` ~ `smoke-005#t1` 중 다수 (표상 t1) | SETTING | CREATION |
| Low | (일부) | SETTING | EXPLORATION |
| Mid | `smoke-002#t1` … `smoke-005#t1` 등 | SETTING | CREATION |
| Mid | `smoke-004#t3` | REFINEMENT | CREATION (별도 유형) |
| High strict_rules | `S001#r0011...#t1`, `S002#r0007...#t1`, `S005#r0015...#t1` | SETTING | CREATION |
| High strict_rules | `S005#r0015...#t3` | REFINEMENT | CREATION (별도 유형) |

**SETTING→CREATION**이 반복된 위치는 거의 **대화 첫 사용자 턴(t1)** 이다.

## 발화 패턴 (JSONL에서 확인한 첫 턴 SETTING 본문 요지)

공통적으로 **「앞으로 / ~할 건데 / ~짤 건데」**로 **이후에 할 주제**를 밝힌 뒤, **답변 방식·규칙**만 정한다.

- Low 예: `타입스크립트 제네릭으로 API 응답 래퍼 만들 건데, 그냥 일반적으로 해줘.`  
- Mid 예: `앞으로 React useEffect 클린업 함수에 대해 이야기할 때는 항상 성능 최적화 관점에서 설명해 줬으면 해.`  
- High 예: `앞으로 … 관련 코드를 짤 건데, 무조건 주석을 상세히 달아줘.` / `… 무조건 타입 안전성을 최우선으로 고려해 줘.`

모델은 **「코드」「짤 건데」「만들 건데」**에 끌려 **즉시 구현 요청(CREATION)** 으로 오인하기 쉽다. 골드는 **이번 턴 = 규칙 선언(SETTING)** 이다.

## 프롬프트에 추가한 내용 (요약)

파일: `code/utils/turn_eval_joint_intent_prompt.txt`

1. **SETTING vs CREATION** 전용 소절: (A) 이번 턴 즉시 산출 vs (B) 앞으로 지킬 규칙 — (B)면 SETTING.  
2. **「짤 건데/만들 건데」**만으로 CREATION 금지 휴리스틱.  
3. **Few-shot 예시 D**: high 벤치와 유사한 문장 → `predicted_intent`: **SETTING**.

## 다음에 할 일 (선택)

- 동일 시드로 Turn_eval만 재실행해 **t1 SETTING 정확도**가 오르는지 확인.  
- `REFINEMENT`↔`CREATION` 혼선(`smoke-004#t3`, `S005#t3`)은 이번 수정 범위 밖이면 별도 절 검토.

## 관련 산출물

- 반복 실험(안정성): `.maestro/reports/2026-04-13/turn_eval_high_strict_rules_repeat3_consistency.md`  
- 티어별 감사 표: `.maestro/reports/2026-04-12/turn_eval_low_mid_high_tier_audit.md`
