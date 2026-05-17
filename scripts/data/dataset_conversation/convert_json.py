import os
import re
import json

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
DATA_DIR = REPO_ROOT / "data" / "dataset_conversation"

data_dir = r"f:\\Multi-Agents-Debate\\data\\dataset_conversation"
files = ["CREATION", "DEBUGGING", "REFINEMENT", "EXPLORATION", "FOLLOW_UP", "SETTING"]

for file_name in files:
    filepath = os.path.join(data_dir, file_name)
    if not os.path.exists(filepath): continue
    
    with open(filepath, 'r', encoding='utf-8') as f:
        content = f.read().strip()
        
    if not content:
        print(f"Skipping empty file: {file_name}")
        continue
    
    items = []
    current_item = None
    
    lines = content.split('\n')
    for line in lines:
        line_s = line.strip()
        if not line_s:
            # We don't want to add multiple newlines to the text unnecessarily, 
            # but we preserve para breaks if within an item.
            if current_item and not current_item["text"].endswith("\n"):
                # current_item["text"] += "\n"
                pass
            continue
            
        if line_s.startswith('##') or line_s.startswith('기준:') or line_s.startswith('->기준:'): 
            continue
            
        # Ignore some common text criteria notes
        ignore_lines = [
            '살짝 요청처럼 보이지만 실제 요청 없음', 
            '“다음 행동” 언급은 있지만 AI에게 요구 없음',
            '지시처럼 보이지만 새로운 작업 정의 없음',
            '기존 AI 제안의 “승인 + 실행 요청”'
        ]
        if line_s in ignore_lines or line_s.startswith('기준'):
            continue
            
        # check if it's a new item number
        match = re.match(r'^(\d+)\.(.*)', line_s)
        if match:
            if current_item:
                current_item["text"] = current_item["text"].strip()
                items.append(current_item)
            text_part = match.group(2).strip()
            # Default fallback reason/confusion
            default_reason = f"{file_name} 의도에 부합하는 명령어"
            default_confusion = "컨텍스트에 따라 다른 의도로 보일 수 있음"
            
            if file_name == "EXPLORATION":
                default_reason = "코드 기능이나 원리에 대한 설명 요청"
                default_confusion = "해결책을 묻는 점에서 DEBUGGING이나 REFINEMENT처럼 보일 수 있음"
            elif file_name == "FOLLOW_UP":
                default_reason = "제안된 방식에 대한 동의 및 계속 진행 지시"
                default_confusion = "직접적인 요구처럼 보여 CREATION이나 REFINEMENT로 오인될 수 있음"
            elif file_name == "SETTING":
                default_reason = "이후의 대화 전반에 적용할 규칙 설정"
                default_confusion = "코드 수정을 요구하는 것 같아 REFINEMENT로 오인될 수 있음"
            elif file_name == "CREATION":
                default_reason = "새로운 코드 또는 기능 구현 요청"
                default_confusion = "코드 일부 수정(REFINEMENT)처럼 보일 수 있음"
            elif file_name == "DEBUGGING":
                default_reason = "버그/결함의 원인 분석 및 해결 요청"
                default_confusion = "설명 요청(EXPLORATION)처럼 보일 수 있음"
            elif file_name == "REFINEMENT":
                default_reason = "기존 코드에 대한 개선/리팩토링 요청"
                default_confusion = "디버깅(DEBUGGING)이나 새 기능 구현(CREATION)처럼 보일 수 있음"
                
            current_item = {
                "text": text_part,
                "intent": file_name,
                "reason": default_reason,
                "confusion": default_confusion
            }
        elif line_s.startswith('->(') or line_s.startswith('-> ('):
            # This is the explanation line ->(reason -> confusion -> intent)
            exp_text = line_s.lstrip('->( \t').rstrip(') \t')
            parts = [p.strip() for p in exp_text.split('→')]
            if len(parts) >= 2:
                current_item["reason"] = parts[0]
                current_item["confusion"] = parts[1]
                if len(parts) >= 3:
                     current_item["intent"] = parts[-1]
            else:
                current_item["reason"] = exp_text
        else:
            # continuation of text
            if current_item:
                current_item["text"] += "\n" + line_s
                
    if current_item:
        current_item["text"] = current_item["text"].strip()
        items.append(current_item)
        
    out_file = os.path.join(data_dir, f"{file_name}.json")
    with open(out_file, 'w', encoding='utf-8') as f:
        json.dump(items, f, ensure_ascii=False, indent=2)
    print(f"Created {out_file} with {len(items)} items.")
