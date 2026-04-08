"""
MAD Baseline Runner — CounterintuitiveQA (CIAR)
================================================
기존 MAD 코드를 최소 수정으로 실행하여 베이스라인 정답률을 측정합니다.

실행 방법:
    python run_baseline.py

결과:
    data/CounterintuitiveQA/baseline_results/YYYY-MM-DD_HH-MM-SS.json
"""

import os
import sys
import json
from datetime import datetime
from pathlib import Path

# .env 로드 (가장 먼저!)
from dotenv import load_dotenv
load_dotenv()

# 프로젝트 루트를 sys.path에 추가
sys.path.insert(0, str(Path(__file__).parent))

from code.utils.agent import Agent


# ─────────────────────────────────────────────
# .env에서 모델 이름 결정
# ─────────────────────────────────────────────
PROVIDER = os.getenv("LLM_PROVIDER", "openai").lower()
if PROVIDER == "gemini":
    MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")
elif PROVIDER == "colab":
    MODEL_NAME = os.getenv("COLAB_MODEL", "llama3")
else:
    MODEL_NAME = os.getenv("OPENAI_MODEL", "gpt-3.5-turbo")

TEMPERATURE = 0
SLEEP_TIME  = 0
MAX_ROUND   = 5

NAME_LIST = ["Affirmative side", "Negative side", "Moderator"]


# ─────────────────────────────────────────────
# DebatePlayer
# ─────────────────────────────────────────────
class DebatePlayer(Agent):
    def __init__(self, model_name, name, temperature, sleep_time):
        super().__init__(model_name, name, temperature, sleep_time)
        self.openai_api_key = None  # .env에서 자동 로드


# ─────────────────────────────────────────────
# Debate (interactive.py 기반, 결과 반환 추가)
# ─────────────────────────────────────────────
class Debate:
    def __init__(self, config: dict):
        self.config = config.copy()
        self.transcript = []
        self._init_prompt()
        self._create_agents()
        self._init_agents()

    def _init_prompt(self):
        for key in ["player_meta_prompt", "moderator_meta_prompt",
                    "affirmative_prompt", "judge_prompt_last2"]:
            self.config[key] = self.config[key].replace(
                "##debate_topic##", self.config["debate_topic"]
            )

    def _create_agents(self):
        self.players = [
            DebatePlayer(MODEL_NAME, name, TEMPERATURE, SLEEP_TIME)
            for name in NAME_LIST
        ]
        self.affirmative = self.players[0]
        self.negative    = self.players[1]
        self.moderator   = self.players[2]

    def _init_agents(self):
        self.affirmative.set_meta_prompt(self.config["player_meta_prompt"])
        self.negative.set_meta_prompt(self.config["player_meta_prompt"])
        self.moderator.set_meta_prompt(self.config["moderator_meta_prompt"])

        print(f"\n===== Debate Round-1 =====")
        self.affirmative.add_event(self.config["affirmative_prompt"])
        self.aff_ans = self.affirmative.ask()
        self.affirmative.add_memory(self.aff_ans)
        self.transcript.append({"round": 1, "role": "Affirmative", "content": self.aff_ans})
        self.config["base_answer"] = self.aff_ans

        self.negative.add_event(
            self.config["negative_prompt"].replace("##aff_ans##", self.aff_ans)
        )
        self.neg_ans = self.negative.ask()
        self.negative.add_memory(self.neg_ans)
        self.transcript.append({"round": 1, "role": "Negative", "content": self.neg_ans})

        self.moderator.add_event(
            self.config["moderator_prompt"]
            .replace("##aff_ans##", self.aff_ans)
            .replace("##neg_ans##", self.neg_ans)
            .replace("##round##", "first")
        )
        raw = self.moderator.ask()
        self.moderator.add_memory(raw)
        self.transcript.append({"round": 1, "role": "Moderator", "content": raw})
        self.mod_ans = self._safe_eval(raw)

    def _safe_eval(self, raw: str) -> dict:
        """JSON 파싱 (마크다운 백틱 제거 및 eval fallback)"""
        import re
        cleaned = raw.strip()
        
        # 1. 마크다운 백틱 제거
        if cleaned.startswith("```json"):
            cleaned = cleaned[7:]
        elif cleaned.startswith("```"):
            cleaned = cleaned[3:]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
        cleaned = cleaned.strip()

        # 2. 파싱 시도
        try:
            return json.loads(cleaned)
        except Exception:
            pass
            
        # 3. 텍스트 안에 섞인 JSON 블록 찾기
        try:
            match = re.search(r'\{.*?\}', cleaned, re.DOTALL)
            if match:
                return json.loads(match.group(0))
        except Exception:
            pass
            
        # 4. 최후의 수단 (eval)
        try:
            return eval(cleaned)
        except Exception:
            return {"debate_answer": "", "Reason": raw}

    def _round_name(self, n: int) -> str:
        names = {1:"first",2:"second",3:"third",4:"fourth",5:"fifth",
                 6:"sixth",7:"seventh",8:"eighth",9:"ninth",10:"tenth"}
        return names.get(n, str(n))

    def run(self) -> dict:
        for round_idx in range(MAX_ROUND - 1):
            if self.mod_ans.get("debate_answer", "") != "":
                break

            print(f"\n===== Debate Round-{round_idx + 2} =====")
            self.affirmative.add_event(
                self.config["debate_prompt"].replace("##oppo_ans##", self.neg_ans)
            )
            self.aff_ans = self.affirmative.ask()
            self.affirmative.add_memory(self.aff_ans)
            self.transcript.append({"round": round_idx + 2, "role": "Affirmative", "content": self.aff_ans})

            self.negative.add_event(
                self.config["debate_prompt"].replace("##oppo_ans##", self.aff_ans)
            )
            self.neg_ans = self.negative.ask()
            self.negative.add_memory(self.neg_ans)
            self.transcript.append({"round": round_idx + 2, "role": "Negative", "content": self.neg_ans})

            self.moderator.add_event(
                self.config["moderator_prompt"]
                .replace("##aff_ans##", self.aff_ans)
                .replace("##neg_ans##", self.neg_ans)
                .replace("##round##", self._round_name(round_idx + 2))
            )
            raw = self.moderator.ask()
            self.moderator.add_memory(raw)
            self.transcript.append({"round": round_idx + 2, "role": "Moderator", "content": raw})
            self.mod_ans = self._safe_eval(raw)

        # Judge fallback
        if self.mod_ans.get("debate_answer", "") != "":
            self.config.update(self.mod_ans)
            self.config["success"] = True
        else:
            judge = DebatePlayer(MODEL_NAME, "Judge", TEMPERATURE, SLEEP_TIME)
            aff = self.affirmative.memory_lst[2]["content"]
            neg = self.negative.memory_lst[2]["content"]
            judge.set_meta_prompt(self.config["moderator_meta_prompt"])

            judge.add_event(
                self.config["judge_prompt_last1"]
                .replace("##aff_ans##", aff)
                .replace("##neg_ans##", neg)
            )
            ans = judge.ask()
            judge.add_memory(ans)

            judge.add_event(self.config["judge_prompt_last2"])
            ans = judge.ask()
            judge.add_memory(ans)
            self.transcript.append({"round": "Judge Fallback", "role": "Judge", "content": ans})

            parsed = self._safe_eval(ans)
            self.config.update(parsed)
            if parsed.get("debate_answer", "") != "":
                self.config["success"] = True

        self.config["transcript"] = self.transcript
        return self.config


# ─────────────────────────────────────────────
# 정답 체크 함수
# ─────────────────────────────────────────────
def check_answer(debate_answer: str, ground_truth: list) -> bool:
    """debate_answer가 ground_truth 리스트의 어떤 항목이라도 포함하면 정답"""
    if not debate_answer:
        return False
    debate_lower = debate_answer.lower().strip()
    for gt in ground_truth:
        if str(gt).lower().strip() in debate_lower:
            return True
    return False


# ─────────────────────────────────────────────
# 메인 실행
# ─────────────────────────────────────────────
def main():
    print(f"=== MAD Baseline Runner ===")
    print(f"Provider : {PROVIDER.upper()}")
    print(f"Model    : {MODEL_NAME}")
    print(f"Max Round: {MAX_ROUND}\n")

    # 데이터 로드
    data_path = Path("data/CounterintuitiveQA/CIAR.json")
    with open(data_path, "r", encoding="utf-8") as f:
        dataset = json.load(f)
        
    # 빠른 테스트를 위해 처음 10문제만 실행
    dataset = dataset[:10]
    
    print(f"총 문제 수: {len(dataset)}\n")

    # 기본 config 로드
    config_path = Path("code/utils/config4all.json")
    with open(config_path, "r", encoding="utf-8") as f:
        base_config = json.load(f)

    # 결과 저장 디렉토리
    result_dir = Path("data/CounterintuitiveQA/baseline_results")
    result_dir.mkdir(parents=True, exist_ok=True)

    # 결과 누적
    results = []
    correct = 0
    total   = len(dataset)

    for idx, item in enumerate(dataset):
        question     = item["question"]
        ground_truth = item["answer"]

        print(f"\n{'='*60}")
        print(f"[{idx+1}/{total}] {question[:80]}...")
        print(f"정답: {ground_truth}")

        # config 초기화
        config = base_config.copy()
        config["debate_topic"]   = question
        config["debate_answer"]  = ""
        config["base_answer"]    = ""

        try:
            debate  = Debate(config)
            result  = debate.run()

            debate_answer = result.get("debate_answer", "")
            is_correct    = check_answer(debate_answer, ground_truth)

            if is_correct:
                correct += 1
                status = "✅ 정답"
            else:
                status = "❌ 오답"

            print(f"\n{status}")
            print(f"MAD 답변 : {debate_answer}")
            print(f"누적 정답률: {correct}/{idx+1} ({correct/(idx+1)*100:.1f}%)")

            # 기록
            records = {
                "id"            : idx,
                "question"      : question,
                "ground_truth"  : ground_truth,
                "debate_answer" : debate_answer,
                "is_correct"    : is_correct,
                "rounds_used"   : MAX_ROUND,
                "model"         : MODEL_NAME,
                "provider"      : PROVIDER,
                # 프롬프트 최적화 비교를 위한 스냅샷
                "prompt_version": "v1_manual_hardcoded",
                "system_prompts": {
                    "player_meta_prompt"   : base_config["player_meta_prompt"],
                    "moderator_meta_prompt": base_config["moderator_meta_prompt"],
                },
                "debate_log"    : result.get("transcript", [])
            }
            results.append(records)

        except Exception as e:
            print(f"⚠️  에러 발생: {e}")
            results.append({
                "id"           : idx,
                "question"     : question,
                "ground_truth" : ground_truth,
                "debate_answer": "",
                "is_correct"   : False,
                "error"        : str(e),
                "prompt_version": "v1_manual_hardcoded",
            })

    # 최종 결과 저장
    timestamp   = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    output_path = result_dir / f"{timestamp}.json"

    summary = {
        "run_time"    : timestamp,
        "model"       : MODEL_NAME,
        "provider"    : PROVIDER,
        "prompt_version": "v1_manual_hardcoded",
        "total"       : total,
        "correct"     : correct,
        "accuracy"    : round(correct / total * 100, 2),
        "results"     : results,
    }

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=2)

    print(f"\n{'='*60}")
    print(f"=== 최종 결과 ===")
    print(f"정답률  : {correct}/{total} ({correct/total*100:.1f}%)")
    print(f"저장 위치: {output_path}")


if __name__ == "__main__":
    main()
