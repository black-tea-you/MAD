import os
import json
import glob
import datetime
from dotenv import load_dotenv
from code.utils.agent import Agent
from code.utils.batch_optimizer import BatchPromptOptimizerAgent

# .env 로드
load_dotenv()

VALID_INTENTS = {"CREATION", "DEBUGGING", "REFINEMENT", "EXPLORATION", "FOLLOW_UP", "SETTING"}

class IntentClassifierNode(Agent):
    def __init__(self, model_name, name, temperature=0):
        super().__init__(model_name, name, temperature)
        
    def classify(self, text, classifier_prompt):
        full_prompt = classifier_prompt.replace("##text##", text)
        self.memory_lst = [{"role": "user", "content": full_prompt}]
        response = self.ask()
        
        try:
            json_str = response.strip()
            if "```json" in json_str:
                json_str = json_str.split("```json")[1].split("```")[0].strip()
            elif "```" in json_str:
                json_str = json_str.split("```")[1].split("```")[0].strip()
            return json.loads(json_str)
        except Exception:
            return {"intent": "UNKNOWN"}


def run_evaluation(model_name, dataset_path, classifier_prompt):
    classifier = IntentClassifierNode(model_name, "Classifier")
    
    files = glob.glob(os.path.join(dataset_path, "*.json"))
    files = [f for f in files if any(
        cat in os.path.basename(f) for cat in
        ["CREATION", "DEBUGGING", "REFINEMENT", "EXPLORATION", "FOLLOW_UP", "SETTING", "HARD_SET"]
    )]
    
    all_items = []
    for file in sorted(files):
        with open(file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        for item in data:
            if 'intent' in item and 'text' in item:
                all_items.append({**item, "_source": os.path.basename(file)})

    print(f"Loaded {len(all_items)} items for evaluation.\n")
    
    results = []
    success_count = 0
    failures = []
    
    for i, item in enumerate(all_items):
        short_text = item['text'][:40].replace('\n', ' ')
        print(f"[{i+1:3}/{len(all_items)}] {item['intent']:<12} | {short_text}...")
        prediction = classifier.classify(item['text'], classifier_prompt)
        
        predicted = (prediction.get('intent') or "UNKNOWN").upper()
        expected = item['intent'].upper()
        is_correct = predicted == expected
        
        if is_correct:
            success_count += 1
        else:
            print(f"          ❌ Predicted: {predicted} (expected: {expected})")
            failures.append({
                "source": item["_source"],
                "text": item['text'],
                "expected": expected,
                "predicted": predicted
            })
            
        results.append({
            "source": item["_source"],
            "text": item['text'],
            "expected": expected,
            "predicted": predicted,
            "correct": is_correct
        })
        
    accuracy = success_count / len(all_items) if all_items else 0
    return accuracy, success_count, len(all_items), failures, results


def save_results(node_name, accuracy, success, total, failures, all_results, original_prompt, optimized_prompt, analysis):
    """결과를 Optimized/<node>_<timestamp>/ 폴더에 저장합니다."""
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    folder_name = f"{node_name}_{timestamp}"
    output_dir = os.path.join("Optimized", folder_name)
    os.makedirs(output_dir, exist_ok=True)
    
    # 1. 전체 평가 결과 (per-sample)
    with open(os.path.join(output_dir, "eval_results.json"), "w", encoding="utf-8") as f:
        json.dump({
            "node": node_name,
            "timestamp": timestamp,
            "accuracy": f"{accuracy*100:.2f}%",
            "success": success,
            "total": total,
            "results": all_results
        }, f, ensure_ascii=False, indent=2)
    
    # 2. 틀린 케이스만 따로
    with open(os.path.join(output_dir, "failures.json"), "w", encoding="utf-8") as f:
        json.dump({
            "failure_count": len(failures),
            "failures": failures
        }, f, ensure_ascii=False, indent=2)
    
    # 3. 옵티마이저 결과 (원본 + 수정 프롬프트)
    with open(os.path.join(output_dir, "optimized_prompt.json"), "w", encoding="utf-8") as f:
        json.dump({
            "node": node_name,
            "baseline_accuracy": f"{accuracy*100:.2f}%",
            "failure_count": len(failures),
            "analysis": analysis,
            "original_prompt": original_prompt,
            "optimized_prompt": optimized_prompt
        }, f, ensure_ascii=False, indent=2)
    
    return output_dir


def main():
    # === 설정 ===
    NODE_NAME = "N4_intent_classifier"  # 대상 노드 이름 (폴더명에 사용됨)

    with open("code/utils/config4all.json", "r", encoding="utf-8") as f:
        config = json.load(f)
        
    current_prompt = config.get("intent_classifier_prompt", "")
    model_name = os.getenv("GEMINI_MODEL", "gemini-1.5-flash")
    dataset_path = "data/dataset_conversation"
    
    print(f"=== Batch Evaluation Start ===")
    print(f"Node   : {NODE_NAME}")
    print(f"Model  : {model_name}")
    print(f"Dataset: {dataset_path}\n")
    print("-" * 60)
    
    # === 평가 ===
    accuracy, success, total, failures, all_results = run_evaluation(
        model_name, dataset_path, current_prompt
    )
    
    print("\n" + "=" * 60)
    print(f"✅ Accuracy : {accuracy*100:.2f}% ({success}/{total})")
    print(f"❌ Failures : {len(failures)}")
    
    if failures:
        print("\n--- Failed Cases ---")
        for i, f in enumerate(failures):
            print(f"  [{i+1}] [{f['source']}] expected={f['expected']}, predicted={f['predicted']}")
            print(f"       text: {f['text'][:60].replace(chr(10), ' ')}...")
    
    # === CAMEL 최적화 ===
    analysis = "No failures — optimization skipped."
    optimized_prompt = current_prompt
    
    if failures:
        print("\n" + "=" * 60)
        print("=== Running CAMEL Optimization ===\n")
        optimizer = BatchPromptOptimizerAgent(model_name, "Meta-Optimizer", temperature=0.7)
        opt_result = optimizer.optimize_batch_prompt(current_prompt, success, total, failures)
        optimized_prompt = opt_result.get("optimized_prompt", current_prompt)
        analysis = opt_result.get("analysis", "No analysis provided.")
        print(f"\nAnalysis: {analysis}")
    
    # === 저장 ===
    output_dir = save_results(
        NODE_NAME, accuracy, success, total,
        failures, all_results, current_prompt, optimized_prompt, analysis
    )
    
    print(f"\n✅ All results saved to: {output_dir}/")
    print(f"  📄 eval_results.json     — per-sample 전체 결과")
    print(f"  ❌ failures.json         — 틀린 케이스만")
    print(f"  🔧 optimized_prompt.json — 원본 + 개선 프롬프트")

if __name__ == "__main__":
    main()
