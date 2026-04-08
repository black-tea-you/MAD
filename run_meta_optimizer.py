"""
N4, N7 등 개별 노드의 시스템 프롬프트를 최적화(배치 단위)하기 위한 시뮬레이션 스크립트.
MAD 프레임워크를 '평가자'가 아닌 '프롬프트 취약점 공격(Stress Test)용'으로 사용합니다.
"""

import os
import sys
import json
from datetime import datetime
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()
sys.path.insert(0, str(Path(__file__).parent))

from run_baseline import Debate, PROVIDER, MODEL_NAME, TEMPERATURE, SLEEP_TIME, MAX_ROUND
from code.utils.prompt_optimizer import PromptOptimizerAgent
import re

# =====================================================================
# 1. 시뮬레이션용 Mock 데이터 (배치 튜닝 타겟: N4 노드)
# =====================================================================
TARGET_NODE = "N4_Code_Reviewer"

N4_INITIAL_PROMPT = """
당신은 엄격한 코드 리뷰어입니다. 
사용자의 코드를 보고 감점(-100 ~ 0)을 하세요.
이중 루프(nested loop)가 있다면 성능이 나쁘므로 무조건 50점을 감점하세요.
"""

MOCK_USER_CODE = """
def get_all_combinations(items):
    # 아이템들의 모든 2개 조합을 반환합니다.
    result = []
    for i in range(len(items)):
        for j in range(i+1, len(items)):
            result.append((items[i], items[j]))
    return result
"""

MOCK_N4_EVALUATION = """
코드 내에 for문이 2번 중첩된 이중 루프가 존재합니다.
따라서 성능이 C등급이므로 규칙에 의해 50점 감점합니다.
"""


# =====================================================================
# 2. 파이프라인 실행 로직
# =====================================================================
def parse_markdown_json(text: str) -> dict:
    cleaned = text.strip()
    if cleaned.startswith("```json"): cleaned = cleaned[7:]
    elif cleaned.startswith("```"): cleaned = cleaned[3:]
    if cleaned.endswith("```"): cleaned = cleaned[:-3]
    try:
        return json.loads(cleaned.strip())
    except Exception:
        match = re.search(r'\{[^{}]*\}', cleaned, re.DOTALL)
        if match:
            try: return json.loads(match.group(0))
            except: pass
    return {"reasoning": "parsing failed", "optimized_system_prompt": text}

def main():
    print("🚀 [Meta-Optimizer Pipeline 시작]")
    print(f"Target Node : {TARGET_NODE}")
    print(f"Model       : {MODEL_NAME} ({PROVIDER.upper()})")
    
    # -------------------------------------------------------------
    # Step A: 구성된 데이터를 MAD 토론 주제(Topic)로 변환 (Task Specifier 역할)
    # -------------------------------------------------------------
    debate_topic = (
        f"[Target Node: N4 Code Reviewer]\n"
        f"- N4의 평가 규칙(System Prompt): {N4_INITIAL_PROMPT.strip()}\n"
        f"- 유저 제출 코드:\n{MOCK_USER_CODE.strip()}\n"
        f"- N4가 실제로 내린 평가: {MOCK_N4_EVALUATION.strip()}\n\n"
        f"논제: N4의 평가는 타당한가? 요구사항(조합 구하기)에 비추어 볼 때 "
        f"이중 루프 사용이 감점 대상인지 엄밀히 논쟁하라."
    )
    
    # 기존 config4all.json 로드
    config_path = Path("code/utils/config4all.json")
    with open(config_path, "r", encoding="utf-8") as f:
        config = json.load(f)
        
    config["debate_topic"] = debate_topic
    config["debate_answer"] = ""
    config["base_answer"] = ""
    
    # -------------------------------------------------------------
    # Step B: MAD 스트레스 테스트 (Debate) 실행
    # -------------------------------------------------------------
    print("\n⚔️ [Step 1: MAD 스트레스 테스트 진행 중... (N4 노드 평가 방어 vs 공격)]")
    debate = Debate(config)
    result = debate.run()
    
    transcript = result.get("transcript", [])
    print(f"✅ 토론 종료 ({len(transcript)} 턴 기록 완료)")
    print(f"판사(Moderator) 최종 결론: {result.get('debate_answer', '도출 실패')}")
    
    # -------------------------------------------------------------
    # Step C: CAMEL Prompt Optimizer 개입
    # -------------------------------------------------------------
    print("\n💡 [Step 2: CAMEL Optimizer 가 새로운 System Prompt를 작성 중입니다...]")
    optimizer = PromptOptimizerAgent(MODEL_NAME, "PromptOptimizer", TEMPERATURE, SLEEP_TIME)
    
    eval_summary = {
        "moderator_preference": result.get("Whether there is a preference", "No"),
        "final_debate_answer": result.get("debate_answer", ""),
        "judge_reason": result.get("Reason", "")
    }
    
    raw_opt_response = optimizer.optimize_prompt(
        TARGET_NODE, 
        N4_INITIAL_PROMPT, 
        transcript, 
        eval_summary
    )
    
    parsed_response = parse_markdown_json(raw_opt_response)
    
    # -------------------------------------------------------------
    # Step D: 최적화 결과 출력 및 저장
    # -------------------------------------------------------------
    print("\n========================================================")
    print("🔥 [최적화 완료!]")
    print(f"⚙️ Optimizer의 분석 제안:\n{parsed_response.get('reasoning', 'No reasoning provided')}\n")
    print(f"✨ [v2] 진화된 N4 시스템 프롬프트:\n{parsed_response.get('optimized_system_prompt', raw_opt_response)}")
    print("========================================================")

if __name__ == "__main__":
    main()
