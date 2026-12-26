import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from signaldesk.ml import train_and_save
if __name__ == "__main__":
    print(json.dumps(train_and_save(), indent=2))
