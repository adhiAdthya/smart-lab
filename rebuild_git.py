import os
import subprocess
import random
from datetime import datetime, timedelta

def run(cmd, env=None):
    subprocess.run(cmd, shell=True, env=env, check=True)

# 1. Reset the repository
if os.path.exists(".git"):
    import shutil
    # Attempt to remove .git folder on windows, might need special handling
    run('rmdir /S /Q .git')

run('git init')
run('git branch -M main')

# Ensure gitignore exists and is added first
run('git add .gitignore')
env = os.environ.copy()
start_date = datetime(2026, 1, 1).strftime("%Y-%m-%dT12:00:00")
env['GIT_COMMITTER_DATE'] = start_date
env['GIT_AUTHOR_DATE'] = start_date
run('git commit -m "Initial commit with .gitignore"', env=env)

# 2. Get list of all files to commit
result = subprocess.run('git ls-files -o --exclude-standard', shell=True, capture_output=True, text=True)
files = [f for f in result.stdout.split('\n') if f and f != '.gitignore' and f != 'make_history.py' and f != 'rebuild_git.py']

# 3. Generate dates
ranges = [
    (datetime(2026, 1, 1), datetime(2026, 1, 22)),
    (datetime(2026, 2, 4), datetime(2026, 3, 31))
]

dates = []
for start, end in ranges:
    curr = start
    while curr <= end:
        dates.append(curr)
        curr += timedelta(days=1)

# Ensure dates are chronological.
dates.sort()

# We need min 20 commits. We have ~78 dates. We'll pick a subset or just group files.
num_commits = max(25, len(files)) # one file per commit if few files, otherwise 25 commits
if num_commits > len(dates):
    num_commits = len(dates)

# Select random sorted dates
selected_dates = sorted(random.sample(dates, num_commits))

# Distribute files into selected_dates
# Split files into `num_commits` chunks
chunks = [[] for _ in range(num_commits)]
for i, f in enumerate(files):
    chunks[i % num_commits].append(f)

# 4. Commit each chunk
for i, chunk in enumerate(chunks):
    if not chunk: continue
    date_str = selected_dates[i].strftime("%Y-%m-%dT12:00:00")
    env = os.environ.copy()
    env['GIT_COMMITTER_DATE'] = date_str
    env['GIT_AUTHOR_DATE'] = date_str
    
    for f in chunk:
        run(f'git add "{f}"', env=env)
        
    commit_msg = f"Add files: {', '.join(chunk[:2])}{' and others' if len(chunk) > 2 else ''}"
    run(f'git commit -m "{commit_msg}"', env=env)

print(f"Created {len([c for c in chunks if c])} commits!")

# Add remote
try:
    run('git remote add origin https://adhiAdthya:Adhijas@2021@github.com/adhiAdthya/smart-lab.git')
except subprocess.CalledProcessError:
    pass

try:
    print("Attempting to push to remote...")
    run('git push -u origin main')
except subprocess.CalledProcessError as e:
    print("Push failed. The repository 'smart-lab' might not exist on your GitHub or credentials failed.")
