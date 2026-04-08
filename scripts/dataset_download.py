from datasets import load_dataset
import pandas as pd

def create_labeling_dataset_ko():
    # 1. 한국어 번역 코딩 데이터셋 지정
    dataset_name = "NomaDamas/Ko-CodeAlpaca"
    
    print(f"[{dataset_name}] 데이터셋을 다운로드하는 중입니다...")
    
    # 2. 데이터셋 로드
    dataset = load_dataset(dataset_name, split="train")
    
    # 3. 섞지 않고 앞에서부터 순서대로 50개 추출
    print("가장 앞에 있는 50개의 샘플을 추출합니다...")
    sampled_dataset = dataset.select(range(50))
    
    # 4. Pandas 데이터프레임으로 변환
    df = sampled_dataset.to_pandas()
    
    # 5. 라벨링을 위한 빈 컬럼 추가
    df['intent_types'] = "" 
    df['confidence'] = ""
    df['reasoning'] = ""
    
    # Ko-CodeAlpaca의 주요 컬럼: instruction, input, output
    # 보기 편하도록 컬럼 순서 재배치
    existing_cols = df.columns.tolist()
    new_col_order = existing_cols + ['intent_types', 'confidence', 'reasoning']
    df = df[new_col_order]
    
    # 6. CSV 파일로 저장 (한글 깨짐 방지 utf-8-sig)
    output_filename = "ko_codealpaca_sample_first_50.csv"
    df.to_csv(output_filename, index=False, encoding='utf-8-sig')
    
    print(f"✅ 라벨링용 파일이 완성되었습니다: {output_filename}")

if __name__ == "__main__":
    create_labeling_dataset_ko()