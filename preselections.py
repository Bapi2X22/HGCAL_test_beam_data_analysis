import uproot
import awkward as ak
import numpy as np
import os
import json

track_window = {
    20:  [-2.8,  1.65, -1.20,  3.20],
    30:  [-2.8,  1.65, -1.20,  3.20],  # same as 20 (if desired)
    50:  [-2.8,  1.65, -1.25,  3.20],
    80:  [-2.8,  1.60, -1.15,  3.20],
    100: [-2.8,  1.50, -1.15,  3.20],
    120: [-2.8,  1.50, -1.15,  3.20],
    150: [-2.8,  1.50, -1.15,  3.20],  # duplicate of 120 (if desired)
    200: [-3.0, -1.00,  0.20,  2.20],
    250: [-2.8, -0.80, -0.20,  2.00],
    300: [-3.0, -1.00, -0.30,  1.80],
}


# ======================================================================
#  GOOD EVENT LIST LOADER
# ======================================================================
# def load_good_events_map(filepath):
#     """
#     Loads text/json event list files of the form:
#     /path/file1.root: [1,3,8,10,...]
#     returns dict: filename → list of good events (1-based)
#     """
#     with open(filepath) as f:
#         data = json.load(f)
#     return data


# ======================================================================
#  PROCESSING FUNCTION
# ======================================================================
def process_file_with_good_events(filename, good_events, track_window=None):
    """
    filename     : ROOT file
    good_events  : list of 0-based event indices to keep
    track_window : optional dict with beam energy → [xmin,xmax,ymin,ymax]
    """

    # ------------------------------------------------------------
    # 1) Load good events only (event-level slicing)
    # ------------------------------------------------------------
    tree_path_hits = "rechitntupler/hits"

    with uproot.open(filename)[tree_path_hits] as tree:
        full = tree.arrays(
            ["rechit_x", "rechit_y", "rechit_z",
             "rechit_energy", "rechit_layer", "beamEnergy"],
            library="ak",
        )

    full = full[good_events]

    # jagged hit arrays
    jagged = full[["rechit_x", "rechit_y", "rechit_z",
                   "rechit_energy", "rechit_layer"]]

    # 1D field
    beamEnergy = full["beamEnergy"]

    # ------------------------------------------------------------
    # 2) Hit-level masking
    # ------------------------------------------------------------
    hit_mask = jagged.rechit_energy >= 0.5
    jagged = jagged[hit_mask]  # SAFE because jagged only

    # ------------------------------------------------------------
    # 3) Add beamEnergy (1D)
    # ------------------------------------------------------------
    jagged = ak.with_field(jagged, beamEnergy, "beamEnergy")

    # ------------------------------------------------------------
    # 4) Add hits_beyond_28 (1D)
    # ------------------------------------------------------------
    hits_beyond_28 = ak.sum(jagged.rechit_layer > 28, axis=1)
    jagged = ak.with_field(jagged, hits_beyond_28, "hits_beyond_28")


    evt_mask_h28 = jagged.hits_beyond_28 <= 50
    jagged = jagged[evt_mask_h28]
    # ------------------------------------------------------------
    # 5) Add impact fields (1D)
    # ------------------------------------------------------------
    tree_path_impact = "trackimpactntupler/impactPoints"

    with uproot.open(filename)[tree_path_impact] as tree2:
        impact = tree2.arrays(
            ["impactX_HGCal_layer_3", "impactY_HGCal_layer_3"],
            library="ak",
        )

    impact = impact[good_events]

    impact = impact[evt_mask_h28]

    jagged = ak.with_field(jagged, impact["impactX_HGCal_layer_3"],
                           "impactX_HGCal_layer_3")
    jagged = ak.with_field(jagged, impact["impactY_HGCal_layer_3"],
                           "impactY_HGCal_layer_3")

    # ------------------------------------------------------------
    # 6) Optional track-window cut (event-level)
    # ------------------------------------------------------------
    if track_window is not None:

        track_x = jagged.impactX_HGCal_layer_3
        track_y = jagged.impactY_HGCal_layer_3

        beamE_int = ak.to_numpy(jagged.beamEnergy).astype(int)

        xmin = ak.Array([track_window[E][0] for E in beamE_int])
        xmax = ak.Array([track_window[E][1] for E in beamE_int])
        ymin = ak.Array([track_window[E][2] for E in beamE_int])
        ymax = ak.Array([track_window[E][3] for E in beamE_int])

        evt_mask = (
            (track_x >= xmin) &
            (track_x <= xmax) &
            (track_y >= ymin) &
            (track_y <= ymax)
        )

        jagged = jagged[evt_mask]  # event slicing

    return jagged


# ======================================================================
#  MAIN PROCESSING LOOP
# ======================================================================

evtlist_dir = "/eos/user/b/bbapi/HGCAL_test_beam_data_analysis/good_files"

evtlist_files = [
    "DATA_EvtList_20GeV.txt",
    "DATA_EvtList_30GeV.txt",
    "DATA_EvtList_50GeV.txt",
    "DATA_EvtList_80GeV.txt",
    "DATA_EvtList_100GeV.txt",
    "DATA_EvtList_120GeV.txt",
    "DATA_EvtList_150GeV.txt",
    "DATA_EvtList_200GeV.txt",
    "DATA_EvtList_250GeV.txt",
    "DATA_EvtList_300GeV.txt",
]

outdir = "./processed_files_good_rechits_DATA"
outdir_npy = "./processed_npy_good_rechits_DATA_npy"
os.makedirs(outdir, exist_ok=True)

def load_good_events_map(txtfile):
    mapping = {}
    current_file = None
    in_event_section = False

    with open(txtfile) as f:
        for line in f:
            line = line.strip()
            if not line:
                continue

            # ROOT filename
            if line.endswith(".root"):
                current_file = line
                mapping[current_file] = []
                in_event_section = False
                continue

            # Header line
            if line.startswith("Events"):
                in_event_section = True
                continue

            # Event lines
            if in_event_section:
                parts = line.split()
                if parts and parts[0].isdigit():
                    mapping[current_file].append(int(parts[0]))

    return mapping


for evtlist in evtlist_files:

    full_evtlist_path = os.path.join(evtlist_dir, evtlist)
    print(f"\n==========================")
    print(f"Processing Event List: {evtlist}")
    print("==========================")

    # Load mapping: filename → [good events]
    good_events_map = load_good_events_map(full_evtlist_path)

    for file_to_read, good_events in good_events_map.items():

        if not good_events:
            print(f"No good events for {file_to_read}, skipping.")
            continue

        # convert 1-based → 0-based indexing
        good_events = [e - 1 for e in good_events]

        print(f"\n→ Processing file: {file_to_read}")
        print(f"  keeping {len(good_events)} good events")

        arrays_out = process_file_with_good_events(
            filename=file_to_read,
            good_events=good_events,
            track_window=track_window  # or None
        )


        # ==================================================
        # 1) Save full arrays to ROOT
        # ==================================================
        outfile_root = os.path.join(
            outdir,
            os.path.basename(file_to_read).replace(".root", "_processed.root")
        )

        # list all fields
        jagged_fields = ["rechit_x", "rechit_y", "rechit_z",
                        "rechit_energy", "rechit_layer"]
        oneD_fields = ["beamEnergy", "hits_beyond_28",
                    "impactX_HGCal_layer_3", "impactY_HGCal_layer_3"]

        to_write = {}

        # convert jagged arrays
        for k in jagged_fields:
            to_write[k] = ak.to_list(arrays_out[k])

        # convert 1D arrays
        for k in oneD_fields:
            if k in arrays_out.fields:
                to_write[k] = ak.to_numpy(arrays_out[k])

        with uproot.recreate(outfile_root) as fout:
            fout["rechitntupler/hits"] = to_write

        print(f"  ROOT saved → {outfile_root}")


        # ==================================================
        # 2) Combined hit-level mask (energy + layer)
        # ==================================================
        mask = (
            (arrays_out.rechit_energy >= 0.5) &
            (arrays_out.rechit_layer <= 28)
        )

        # ==================================================
        # 3) Save rechits + beamEnergy to NPY
        # ==================================================
        filtered_rechits = {
            "rechit_x": arrays_out.rechit_x[mask],
            "rechit_y": arrays_out.rechit_y[mask],
            "rechit_z": arrays_out.rechit_z[mask],
            "rechit_energy": arrays_out.rechit_energy[mask],
            "beamEnergy": ak.to_numpy(arrays_out.beamEnergy),
        }

        outfile_npy = os.path.join(
            outdir,
            os.path.basename(file_to_read).replace(".root", "_rechits.npy")
        )

        np.save(outfile_npy, filtered_rechits, allow_pickle=True)
        print(f"  NPY saved → {outfile_npy}")



