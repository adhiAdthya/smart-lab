import os
import subprocess
from datetime import datetime, timedelta

def run(cmd, env=None):
    subprocess.run(cmd, shell=True, env=env, check=True)

# Ranges: Jan 1 to Jan 22, Feb 4 to Mar 31
# Year: 2026

ranges = [
    (datetime(2026, 1, 1), datetime(2026, 1, 22)),
    (datetime(2026, 2, 4), datetime(2026, 3, 31))
]

base_env = os.environ.copy()

count = 1
for start_date, end_date in ranges:
    current_date = start_date
    while current_date <= end_date:
        date_str = current_date.strftime("%Y-%m-%dT12:00:00")
        env = base_env.copy()
        env['GIT_COMMITTER_DATE'] = date_str
        env['GIT_AUTHOR_DATE'] = date_str
        
        # write something to a file to commit
        with open("activity.txt", "a") as f:
            f.write(f"Commit on {date_str}\n")
            
        run("git add activity.txt", env=env)
        run(f'git commit -m "Activity for {current_date.strftime(\'%Y-%m-%d\')}"', env=env)
        
        current_date += timedelta(days=1)
        count += 1

print(f"Created {count-1} commits.")
