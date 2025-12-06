import os
import pandas as pd

ATT = "Attendance"

for file in os.listdir(ATT):
    if file.endswith(".csv"):
        path = os.path.join(ATT, file)
        print("Fixing:", path)

        with open(path, "r") as f:
            lines = [l.strip() for l in f.readlines() if l.strip()]

        fixed_lines = []
        for line in lines:
            parts = line.split(",")

            if len(parts) == 2:
                # Convert old format: Name,Time
                name, time = parts
                fixed_lines.append(f"{name},Unknown,{time}")
            elif len(parts) == 3:
                fixed_lines.append(line)
            else:
                print("Skipped corrupted:", line)

        # Rewrite corrected file
        with open(path, "w") as f:
            f.write("Name,Username,Time\n")
            for l in fixed_lines[1:]:  # skip old header
                f.write(l + "\n")

print("Done fixing all CSV files.")
