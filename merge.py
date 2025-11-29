import json
import os
import subprocess

json_file = "/eos/user/b/bbapi/HGCAL_test_beam_data_analysis/energy_to_files_MC.json"
input_dir = "/eos/user/b/bbapi/HGCAL_test_beam_data_analysis/processed_files_good_rechits_MC"   # directory containing ntuple_xxx_processed.root
output_dir = "/eos/user/b/bbapi/HGCAL_test_beam_data_analysis/processed_files_good_rechits_MC/merged"

os.makedirs(output_dir, exist_ok=True)

# Load dictionary
with open(json_file) as f:
    energy_dict = json.load(f)

for energy, filelist in energy_dict.items():
    if not filelist:
        print(f"[INFO] Skipping {energy} GeV — no files.")
        continue

    # Build full paths
    full_paths = [os.path.join(input_dir, f) for f in filelist]

    # Output merged file name
    outname = os.path.join(output_dir, f"E_{energy}GeV_merged.root")

    print(f"\n=== Merging {energy} GeV ===")
    print("Output:", outname)

    # hadd command
    cmd = ["hadd", "-f", outname] + full_paths
    print("Running:", " ".join(cmd))

    # Execute hadd
    subprocess.run(cmd, check=True)

print("\nAll merging done.")
