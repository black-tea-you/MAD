import os
import json
import datetime
from dotenv import load_dotenv
from code.utils.batch_optimizer import BatchPromptOptimizerAgent

load_dotenv()

def main():
    # === 설정 ===
    TARGET_FOLDER = "Optimized/N4_intent_classifier_20260409_234740"
    NODE_NAME = "N4_intent_classifier"
    MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
    
    # === 파일 로드 ===
    failures_path = os.path.join(TARGET_FOLDER, "failures.json")
    results_path = os.path.join(TARGET_FOLDER, "eval_results.json")
    
    if not os.path.exists(failures_path):
        print(f"Error: {failures_path} not found.")
        return

    with open(failures_path, "r", encoding="utf-8") as f:
        failure_data = json.load(f)
        failures = failure_data.get("failures", [])
    
    with open(results_path, "r", encoding="utf-8") as f:
        eval_data = json.load(f)
        accuracy = eval_data.get("accuracy")
        success = eval_data.get("success")
        total = eval_data.get("total")
        
    with open("code/utils/config4all.json", "r", encoding="utf-8") as f:
        config = json.load(f)
        current_prompt = config.get("intent_classifier_prompt", "")

    print(f"=== Re-optimization Start ===")
    print(f"Target Failures: {len(failures)} cases")
    print(f"Original Acc  : {accuracy}\n")

    # === CAMEL 최적화 실행 ===
    print("Running CAMEL Optimizer (Robust Mode)...")
    optimizer = BatchPromptOptimizerAgent(MODEL_NAME, "Meta-Optimizer", temperature=0.7)
    
    # BatchPromptOptimizerAgent.optimize_batch_prompt(current_prompt, success, total, failures)
    opt_result = optimizer.optimize_batch_prompt(current_prompt, success, total, failures)
    
    optimized_prompt = opt_result.get("optimized_prompt", current_prompt)
    analysis = opt_result.get("analysis", "No analysis provided.")
    
    print("\n--- Optimization Analysis ---")
    print(analysis)
    
    # === 결과 저장 (새로운 타임스탬프로 저장) ===
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    output_dir = os.path.join("Optimized", f"{NODE_NAME}_Reoptimized_{timestamp}")
    os.makedirs(output_dir, exist_ok=True)
    
    with open(os.path.join(output_dir, "optimized_prompt.json"), "w", encoding="utf-8") as f:
        json.dump({
            "node": NODE_NAME,
            "baseline_accuracy": accuracy,
            "failure_count": len(failures),
            "analysis": analysis,
            "original_prompt": current_prompt,
            "optimized_prompt": optimized_prompt
        }, f, ensure_ascii=False, indent=2)

    print(f"\n✅ Re-optimization complete.")
    print(f"  - 🔧 New optimized prompt → {output_dir}/optimized_prompt.json")

if __name__ == "__main__":
    main()
