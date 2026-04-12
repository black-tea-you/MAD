import os
import json
from .agent import Agent

class BatchPromptOptimizerAgent(Agent):
    def __init__(self, model_name, name, temperature, sleep_time=0):
        super().__init__(model_name, name, temperature, sleep_time)
        
    def optimize_batch_prompt(self, current_prompt: str, success_count: int, total_count: int, failures: list) -> dict:
        """
        배치 실행 중 발생한 오류 사례들을 분석하여 시스템 프롬프트를 개선합니다.
        
        Args:
            current_prompt (str): 현재 사용 중인 시스템 프롬프트
            success_count (int): 성공 횟수
            total_count (int): 전체 횟수
            failures (list): [{'text': '...', 'expected': '...', 'predicted': '...', 'reasoning': '...'}] 형태의 오류 목록
            
        Returns:
            dict: {'reasoning': '...', 'optimized_prompt': '...'}
        """
        
        system_instruction = (
            "You are a 'Meta-Prompt Engineer'. Your goal is to optimize a System Prompt for an Intent Classifier.\n"
            "You will analyze why the current prompt failed on certain examples and propose a more robust version.\n\n"
            "GUIDELINES:\n"
            "1. Identify common failure patterns (e.g., confusing REFINEMENT with DEBUGGING).\n"
            "2. Add specific instructions or clarifying examples to the prompt to address these patterns.\n"
            "3. Ensure the prompt remains concise but covers the edge cases identified.\n"
            "4. The output must be valid JSON."
        )
        
        self.set_meta_prompt(system_instruction)
        
        failure_report = ""
        # API 비용 및 컨텍스트 제한을 위해 최대 15개의 하드 샘플만 분석에 사용
        sample_failures = failures[:15]
        for i, f in enumerate(sample_failures):
            failure_report += (
                f"Failure {i+1}:\n"
                f"- Input: {f['text']}\n"
                f"- Expected: {f['expected']}\n"
                f"- Predicted: {f['predicted']}\n"
                f"- AI Reasoning for prediction: {f.get('reasoning', 'N/A')}\n\n"
            )
            
        user_event = (
            f"--- Current Performance ---\n"
            f"Accuracy: {success_count}/{total_count} ({success_count/total_count*100:.2f}%)\n\n"
            f"--- Current System Prompt ---\n{current_prompt}\n\n"
            f"--- Analyzed Failure Samples ---\n{failure_report}\n"
            f"Please analyze these failures and provide an optimized 'intent_classifier_prompt'.\n"
            f"OUTPUT FORMAT:\n"
            f"### ANALYSIS\n(Your reasoning here)\n\n"
            f"### OPTIMIZED_PROMPT\n(The full optimized system prompt here)"
        )
        
        self.add_event(user_event)
        
        raw_response = self.ask(temperature=0.7)
        self.add_memory(raw_response)
        
        try:
            analysis = ""
            optimized_prompt = current_prompt
            
            if "### ANALYSIS" in raw_response:
                analysis = raw_response.split("### ANALYSIS")[1].split("### OPTIMIZED_PROMPT")[0].strip()
            
            if "### OPTIMIZED_PROMPT" in raw_response:
                optimized_prompt = raw_response.split("### OPTIMIZED_PROMPT")[1].strip()
                # Remove possible markdown code blocks around the prompt
                if "```" in optimized_prompt:
                    optimized_prompt = optimized_prompt.split("```")[1]
                    if optimized_prompt.startswith("json"): optimized_prompt = optimized_prompt[4:]
                    elif optimized_prompt.startswith("markdown"): optimized_prompt = optimized_prompt[8:]
                    optimized_prompt = optimized_prompt.split("```")[0].strip()
            
            if not analysis and not optimized_prompt:
                raise ValueError("Could not find tags in response")

            return {
                "analysis": analysis,
                "optimized_prompt": optimized_prompt
            }
        except Exception as e:
            return {
                "analysis": f"Tag Parsing Error: {str(e)}\nRaw Response Snippet: {raw_response[:500]}...",
                "optimized_prompt": current_prompt
            }
