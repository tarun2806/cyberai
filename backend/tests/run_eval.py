import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_model_evaluation

def run():
    print("Testing Phishing")
    test_model_evaluation.test_phishing_url_evaluation()
    print("Testing Malware")
    test_model_evaluation.test_malware_evaluation()

if __name__ == "__main__":
    run()
