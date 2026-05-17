import os
import json

data_dir = r"f:\\Multi-Agents-Debate\\data\\dataset_conversation"
files = [
    "CREATION.json", "DEBUGGING.json", "REFINEMENT.json", 
    "EXPLORATION.json", "FOLLOW_UP.json", "SETTING.json", 
    "HARD_SET.json"
]

for file_name in files:
    filepath = os.path.join(data_dir, file_name)
    if not os.path.exists(filepath):
        print(f"File not found: {file_name}")
        continue
    
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)
        
    for item in data:
        item.pop("reason", None)
        item.pop("confusion", None)
        
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        
    print(f"Processed {file_name}")
