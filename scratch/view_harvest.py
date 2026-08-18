with open(r'c:\Users\alihe\OneDrive\Masaüstü\kaggriculture-farm-agent\.venv\Lib\site-packages\kaggle_environments\envs\kaggriculture\kaggriculture.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()
for i, line in enumerate(lines):
    if 'elif op == "HARVEST":' in line:
        print(''.join(lines[i-1:i+30]))
