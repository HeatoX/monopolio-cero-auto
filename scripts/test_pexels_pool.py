import os
import time
from dotenv import load_dotenv
from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
load_dotenv(ROOT / 'config/.env')
from modules.stock_footage import search_pexels_video

test_queries = [
    'soda bottling factory',
    'water pump extraction',
    'conveyor belt bottles',
    'drinking soda can ice',
    'corporate meeting executives',
    'money counting cash',
    'courtroom judge gavel',
    'environmental protest pollution'
]

for q in test_queries:
    t0 = time.time()
    v = search_pexels_video(q, min_duration=5, max_duration=40)
    if v:
        print(f"✅ Found video for '{q}': id={v.get('id')}, dur={v.get('duration')}s ({time.time()-t0:.2f}s)")
    else:
        print(f"❌ No video for '{q}'")
