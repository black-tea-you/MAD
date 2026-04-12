import os
import json
from .agent import Agent

class PromptOptimizerAgent(Agent):
    def __init__(self, model_name, name, temperature, sleep_time=0):
        super().__init__(model_name, name, temperature, sleep_time)
        
    def optimize_prompt(self, target_node: str, initial_prompt: str, debate_transcript: list, evaluation_result: dict) -> str:
        """
        MAD 토론 결과(Transcript)를 분석하여 노드의 초기 시스템 프롬프트를 배포/최적화합니다.
        """
        
        system_instruction = (
            "You are a 'Meta-Prompt Optimizer' (CAMEL based). Your objective is to improve System Prompts "
            "for AI evaluation nodes based on stress-test debate logs.\n"
            "You will be given:\n"
            "1. The original System Prompt of the node.\n"
            "2. A debate transcript where agents attacked and defended an evaluation made using this prompt.\n"
            "3. The final conclusion of the debate.\n\n"
            "Analyze where the original System Prompt was ambiguous, weak, or allowed flawed evaluations to pass. "
            "Rewrite the System Prompt to be extremely robust, clear, and comprehensive to prevent these issues in the future.\n"
            "OUTPUT FORMAT: Return strictly a JSON object with 'reasoning' (your analysis) and 'optimized_system_prompt' (the new prompt)."
        )
        
        self.set_meta_prompt(system_instruction)
        
        formatted_transcript = ""
        for log in debate_transcript:
            formatted_transcript += f"[{log.get('role', 'Unknown')}]: {log.get('content', '')}\n\n"
            
        user_event = (
            f"--- Target Node ---\n{target_node}\n\n"
            f"--- Original System Prompt ---\n{initial_prompt}\n\n"
            f"--- Debate Transcript ---\n{formatted_transcript}\n\n"
            f"--- Debate Conclusion ---\n{json.dumps(evaluation_result, ensure_ascii=False)}\n\n"
            f"Please provide the optimized System Prompt."
        )
        
        self.add_event(user_event)
        
        raw_response = self.ask(temperature=0.7) # 최적화에는 약간의 창의성(0.7) 부여
        self.add_memory(raw_response)
        
        # Return raw response (we will parse it in the runner)
        return raw_response


class TurnEvalPromptOptimizerAgent(Agent):
    """CAMEL meta-optimizer for N4 Turn_eval (rubric-based prompt evaluator)."""

    def optimize_turn_eval_prompt(
        self,
        initial_prompt: str,
        debate_transcript: list,
        debate_conclusion: dict,
        structural_summary: str,
    ) -> str:
        system_instruction = (
            "You are a 'Meta-Prompt Optimizer' (CAMEL based). Your objective is to improve the System Prompt "
            "for a strict prompt evaluator that scores user prompts using rubrics R1–R4, with applicability "
            "depending on intent (CREATION, DEBUGGING, etc.).\n"
            "You will be given:\n"
            "1. The original Turn_eval System Prompt.\n"
            "2. A debate transcript where agents argued whether rubric scores were consistent and defensible.\n"
            "3. The debate moderator/judge conclusion JSON.\n"
            "4. A structural validation summary (JSON). It always includes schema-level fields; it may also include "
            "a string field `llm_digest` with a Korean, bullet-style recap of per-turn rubric_breakdown scores and "
            "intent gold vs predicted mismatches—use it together with the compact cards in the debate. "
            "When the dataset supplied per-turn reference rubric scores, the JSON may include `rubric_gold_vs_model` "
            "(target vs actual per R1–R4) and the digest spells out target vs model for each rubric key. "
            "When `tier_score_alignment` is present, the run included dataset tiers (high/mid/low) per turn: use "
            "`score_histogram_by_tier`, misalignments vs allowed tier bands (see digest / docs/TURN_EVAL_SCORE_TIER_BANDS.md), "
            "and the debate’s tier-calibration arguments when tightening rubric anchors or score guidance.\n\n"
            "Improve clarity of rubric definitions, intent→rubric mapping, JSON output constraints, and edge cases "
            "(e.g. FOLLOW_UP and R4 context) so outputs are more reliable and reviewable.\n"
            "OUTPUT FORMAT: Return strictly a JSON object with 'reasoning' (your analysis) and "
            "'optimized_system_prompt' (the full new system prompt text, including placeholders ##intent## and ##text##)."
        )

        self.set_meta_prompt(system_instruction)

        formatted_transcript = ""
        for log in debate_transcript:
            formatted_transcript += f"[{log.get('role', 'Unknown')}]: {log.get('content', '')}\n\n"

        user_event = (
            f"--- Target Node ---\nN4_turn_eval\n\n"
            f"--- Original Turn_eval System Prompt ---\n{initial_prompt}\n\n"
            f"--- Debate Transcript ---\n{formatted_transcript}\n\n"
            f"--- Debate Conclusion ---\n{json.dumps(debate_conclusion, ensure_ascii=False)}\n\n"
            f"--- Structural validation summary ---\n{structural_summary}\n\n"
            f"Please provide the optimized System Prompt as JSON."
        )

        self.add_event(user_event)
        raw_response = self.ask(temperature=0.7)
        self.add_memory(raw_response)
        return raw_response
