'''
import uproot
import glob
import awkward as ak
import numpy as np
import torch
import pickle
import os


# Directories
pt_dir = "./processed_files_rechits_MC/"
pickle_dir = os.path.join(pt_dir, "targets")

# Get sorted list of files by creation/order (like `ls -ltrh`)
pt_files = sorted(glob.glob(os.path.join(pt_dir, "*.pt")), key=os.path.getmtime)
pickle_files = sorted(glob.glob(os.path.join(pickle_dir, "*.pickle")), key=os.path.getmtime)

# Sanity check: same number of files
assert len(pt_files) == len(pickle_files), "Mismatch in number of .pt and .pickle files"

# Containers for merged data
all_hits = []
all_trueE = []

# Loop over files in order
for pt_file, pickle_file in zip(pt_files, pickle_files):
    # Load hits tensor
    per_event_hits = torch.load(pt_file)
    all_hits.extend(per_event_hits)  # append all events

    # Load pickle (beam energies)
    with open(pickle_file, "rb") as f:
        trueE_list = pickle.load(f)
    all_trueE.extend(trueE_list)  # append all events

# Optional: convert to tensor
# If you want a single tensor of shape [total_events, n_hits, 4], 
# you may need padding because n_hits can vary
# all_hits_tensor = torch.nn.utils.rnn.pad_sequence(all_hits, batch_first=True)

# Save merged files
torch.save(all_hits, os.path.join(pt_dir, "cartfeat_MC.pt"))
with open(os.path.join(pt_dir, "trueE_target_MC.pickle"), "wb") as f:
    pickle.dump(all_trueE, f)

print(f"Merged {len(pt_files)} files into all_hits.pt and all_trueE.pickle")
'''
import os
import glob
import torch
import pickle
from tqdm import tqdm   # add tqdm

# Directories
pt_dir = "./Matteo_files_to_torch_after_CEH_subtraction_MC/"
pickle_dir = os.path.join(pt_dir, "targets")

# Get sorted list of files by creation/order (like `ls -ltrh`)
pt_files = sorted(glob.glob(os.path.join(pt_dir, "*.pt")), key=os.path.getmtime)
pickle_files = sorted(glob.glob(os.path.join(pickle_dir, "*.pickle")), key=os.path.getmtime)


print("pt_files:", pt_files)
print("pickle_files:", pickle_files)

# Sanity check: same number of files
assert len(pt_files) == len(pickle_files), "Mismatch in number of .pt and .pickle files"

# Containers for merged data
all_hits = []
all_trueE = []

# Loop with tqdm progress bar
for pt_file, pickle_file in tqdm(zip(pt_files, pickle_files), total=len(pt_files), desc="Merging"):
    # Load hits tensor
    per_event_hits = torch.load(pt_file)
    all_hits.extend(per_event_hits)  # append all events

    # Load pickle (beam energies)
    with open(pickle_file, "rb") as f:
        trueE_list = pickle.load(f)
    all_trueE.extend(trueE_list)  # append all events

# Save merged files
torch.save(all_hits, os.path.join(pt_dir, "cartfeat_MC_from_matteo_files_without_presel.pt"))
with open(os.path.join(pt_dir, "trueE_target_MC_from_matteo_files_without_presel.pickle"), "wb") as f:
    pickle.dump(all_trueE, f)

print(f"Merged {len(pt_files)} files into cartfeat_MC_from_matteo_files_without_presel.pt and trueE_target_MC_from_matteo_files_without_presel.pickle") 