import pandas as pd

def check_csv_size():
    data_path = "/Users/pc/Documents/My Projects/CyberAi/data/malware/ember_baseline_small.csv"
    try:
        df = pd.read_csv(data_path)
        print("Total rows:", len(df))
        print("Label counts:", df['label'].value_counts())
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    check_csv_size()
