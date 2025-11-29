import os
import uproot
import awkward as ak
import numpy as np
import torch
import pickle

# Directory and tree
rechits_dir = '/eos/user/b/bbapi/HGCAL_test_beam_data_analysis/filtered_rechits_MC'

# Initialize min/max
min_vals = {"rechit_x": np.inf, "rechit_y": np.inf, "rechit_z": np.inf, "rechit_energy": np.inf}
max_vals = {"rechit_x": -np.inf, "rechit_y": -np.inf, "rechit_z": -np.inf, "rechit_energy": -np.inf}

# Loop over all files
for f in os.listdir(rechits_dir):
    filepath = os.path.join(rechits_dir, f)
    
    # Load the dict directly (no ROOT needed)
    data = np.load(filepath, allow_pickle=True).item()
    
    # Flatten jagged arrays
    x = ak.flatten(data['rechit_x'])
    y = ak.flatten(data['rechit_y'])
    z = ak.flatten(data['rechit_z'])
    e = ak.flatten(data['rechit_energy'])
    
    # Update min/max
    min_vals["rechit_x"] = min(min_vals["rechit_x"], float(ak.min(x)))
    max_vals["rechit_x"] = max(max_vals["rechit_x"], float(ak.max(x)))
    
    min_vals["rechit_y"] = min(min_vals["rechit_y"], float(ak.min(y)))
    max_vals["rechit_y"] = max(max_vals["rechit_y"], float(ak.max(y)))
    
    min_vals["rechit_z"] = min(min_vals["rechit_z"], float(ak.min(z)))
    max_vals["rechit_z"] = max(max_vals["rechit_z"], float(ak.max(z)))
    
    min_vals["rechit_energy"] = min(min_vals["rechit_energy"], float(ak.min(e)))
    max_vals["rechit_energy"] = max(max_vals["rechit_energy"], float(ak.max(e)))

# Print global min/max
print("Global minimum values:", min_vals)
print("Global maximum values:", max_vals)


output_dir = "./processed_files_rechits_MC/"
target_dir = os.path.join(output_dir, "targets")
os.makedirs(output_dir, exist_ok=True)
os.makedirs(target_dir, exist_ok=True)

rechits_dir = '/eos/user/b/bbapi/HGCAL_test_beam_data_analysis/filtered_rechits_MC/'

# Global min/max from your previous computation
# global_min = {'rechit_x': -17.0, 'rechit_y': -18.0, 'rechit_z': 13.0, 'rechit_energy': 0.0}
# global_max = {'rechit_x': 18.0, 'rechit_y': 19.0, 'rechit_z': 153.0, 'rechit_energy': 3125.0}
global_min = min_vals
global_max = max_vals

for f in os.listdir(rechits_dir):
    filepath = os.path.join(rechits_dir, f)
    
    # Load the dict directly (no ROOT needed)
    data = np.load(filepath, allow_pickle=True).item()

    base_name = os.path.basename(filepath).replace(".npy", "")
    print("Processing:", base_name)

    rechit_x = data["rechit_x"]
    rechit_y = data["rechit_y"]
    rechit_z = data["rechit_z"]
    rechit_energy = data["rechit_energy"]
    beam_energy = data["beamEnergy"]

    per_event_data = []

    for i in range(len(rechit_x)):
        hits = np.stack([
            ak.to_numpy(rechit_x[i]),
            ak.to_numpy(rechit_y[i]),
            ak.to_numpy(rechit_z[i]),
            ak.to_numpy(rechit_energy[i])
        ], axis=1).astype(np.float32)
    
        # Rescale using integer min/max
        hits[:, 0] = (hits[:, 0] - global_min['rechit_x']) / (global_max['rechit_x'] - global_min['rechit_x'])
        hits[:, 1] = (hits[:, 1] - global_min['rechit_y']) / (global_max['rechit_y'] - global_min['rechit_y'])
        hits[:, 2] = (hits[:, 2] - global_min['rechit_z']) / (global_max['rechit_z'] - global_min['rechit_z'])
        hits[:, 3] = (hits[:, 3] - global_min['rechit_energy']) / (global_max['rechit_energy'] - global_min['rechit_energy'])
    
        hits_tensor = torch.tensor(hits, dtype=torch.float32)
        per_event_data.append(hits_tensor)

    # save per-event hit info as .pt
    torch.save(per_event_data, os.path.join(output_dir, f"{base_name}.pt"))

    # save beam energies as pickle in subfolder
    beamE_list = beam_energy.to_list()
    with open(os.path.join(target_dir, f"{base_name}_trueE_target.pickle"), "wb") as pkl_file:
        pickle.dump(beamE_list, pkl_file)

    print(f"Saved {base_name}.pt and {base_name}_trueE_target.pickle in targets/")
