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
