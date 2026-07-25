import subprocess

subprocess.run(["python", "generate_patterns.py"], check=True)
subprocess.run(["python", "downloader.py"], check=True)
subprocess.run(["python", "main.py"], check=True)
subprocess.run(["python", "counter.py"], check=True)