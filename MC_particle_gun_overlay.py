#!/usr/bin/env python3
import os
import pickle
import numpy as np
import awkward as ak
import uproot
import ROOT

ROOT.gROOT.SetBatch(True)
ROOT.gStyle.SetOptStat(0)

# ---------- user config ----------
energies = [20, 30, 50, 80, 100, 120, 150, 200, 250, 300]
MC_base   = "./processed_files_good_rechits_MC/merged/E_"
DATA_base = "./processed_files_good_rechits_DATA/merged/E_"
pkl_file  = "layer_energy_jagged.pkl"   # previous one
scale_prev = 2880.5   # if you used (sum * 2180.5) + 0.5 earlier, set scale_prev = 2180.5 and offset_prev = 0.5
offset_prev = 0.5
# If you want to apply that scaling to the pickle sums, uncomment and set:
# scale_prev = 2180.5
# offset_prev = 0.5
# -----------------------------------

out_root_name = "Energy_sums_all_sources.root"
plot_base_dir = "/eos/user/b/bbapi/www/HGCAL_Data_Analysis/Energy_sum_plots_all_sources"
os.makedirs(plot_base_dir, exist_ok=True)

# Load pickle (optional)
all_results = None
if os.path.exists(pkl_file):
    with open(pkl_file, "rb") as f:
        all_results = pickle.load(f)
    print(f"Loaded pickle: {pkl_file}")
else:
    print(f"Pickle file '{pkl_file}' not found -> skipping PREV source")

# If pickle exists, try to extract layer keys (assume same layers for all energies in pickle)
pickle_layers = None
if all_results is not None:
    # choose an energy key that exists in the pickle
    # keys might be ints or strings; normalize
    available_energies = list(all_results.keys())
    if len(available_energies) == 0:
        print("Pickle present but empty.")
        all_results = None
    else:
        # pick first energy present in pickled dict
        firstE = available_energies[0]
        try:
            pickle_layers = list(all_results[firstE].keys())
            # attempt to coerce to 1..28 ordering if keys like 'layer_1' or integers 1..28
            # we'll keep the existing order and map to layer indices 1..28 when iterating below
            print(f"Found {len(pickle_layers)} layers in pickle (example energy key: {firstE})")
        except Exception as e:
            print("Could not read layers from pickle:", e)
            all_results = None
            pickle_layers = None

# Prepare output ROOT file
outroot = ROOT.TFile(out_root_name, "RECREATE")

# Main loop
for E in energies:
    print(f"\n=== ENERGY {E} GeV ===")

    # Prepare plot dir per energy
    energy_dir = os.path.join(plot_base_dir, f"E_{E}")
    os.makedirs(energy_dir, exist_ok=True)

    # mkdir in ROOT file
    outroot.mkdir(f"E_{E}")
    outroot.cd(f"E_{E}")

    # prepare uproot files
    mc_file = f"{MC_base}{E}GeV_merged.root"
    data_file = f"{DATA_base}{E}GeV_merged.root"

    mc_arr = None
    data_arr = None

    # open MC
    if os.path.exists(mc_file):
        try:
            mc_tree = uproot.open(mc_file)["rechitntupler/hits"]
            mc_arr = mc_tree.arrays(["rechit_energy", "rechit_layer"], library="ak")
            print("  MC file loaded")
        except Exception as e:
            print("  Failed to open MC file:", mc_file, e)
            mc_arr = None
    else:
        print(f"  MC file not found: {mc_file}")

    # open DATA
    if os.path.exists(data_file):
        try:
            data_tree = uproot.open(data_file)["rechitntupler/hits"]
            data_arr = data_tree.arrays(["rechit_energy", "rechit_layer"], library="ak")
            print("  DATA file loaded")
        except Exception as e:
            print("  Failed to open DATA file:", data_file, e)
            data_arr = None
    else:
        print(f"  DATA file not found: {data_file}")

    # loop layers 1..28
    for layer in range(1, 29):
        # gather arrays (per-event sums) for each source
        arrays = {}  # name -> numpy array

        # PICKLE / PREV source
        if all_results is not None:
            # try to find layer key in pickle for this energy
            # keys in pickle might be layer names, so search for any key that contains the layer index,
            # otherwise assume order matches 1..28
            prev_vals = None
            try:
                # try direct access with numeric key for energy
                # note: keys in all_results may be int or string; try both
                keyE = E if E in all_results else str(E) if str(E) in all_results else None
                if keyE is not None:
                    layer_keys = list(all_results[keyE].keys())
                    # attempt to locate a key for this layer index:
                    # - if keys are numeric (1..28) or strings '1','2' etc
                    candidate = None
                    for k in layer_keys:
                        try:
                            if int(k) == layer:
                                candidate = k
                                break
                        except Exception:
                            pass
                        # also allow 'layer_5' style
                        if isinstance(k, str) and k.lower().endswith(str(layer)):
                            candidate = k
                            break
                    if candidate is None:
                        # fallback: use the layer index position if len == 28
                        if len(layer_keys) >= 28:
                            candidate = layer_keys[layer-1]
                    if candidate is not None:
                        jagged = all_results[keyE][candidate]
                        prev_vals = ak.sum(jagged, axis=1)
                        # apply optional scale/offset if user used earlier transformation
                        if scale_prev is not None:
                            prev_vals = (prev_vals * scale_prev) + (offset_prev if offset_prev is not None else 0.0)
                        prev_vals = ak.to_numpy(prev_vals)
                        arrays["Particle_Gun"] = prev_vals
                    else:
                        # no candidate found
                        pass
                else:
                    # energy key not present in pickle
                    pass
            except Exception as e:
                print(f"    [PREV] error for E{E} layer{layer}:", e)

        # MC source per-layer
        if mc_arr is not None:
            try:
                mc_layer = mc_arr[mc_arr.rechit_layer == layer]
                mc_sum = ak.sum(mc_layer.rechit_energy, axis=1)
                mc_sum = ak.to_numpy(mc_sum)
                arrays["MC"] = mc_sum
            except Exception as e:
                print("    [MC] error:", e)

        # DATA source per-layer
        if data_arr is not None:
            try:
                data_layer = data_arr[data_arr.rechit_layer == layer]
                data_sum = ak.sum(data_layer.rechit_energy, axis=1)
                data_sum = ak.to_numpy(data_sum)
                arrays["DATA"] = data_sum
            except Exception as e:
                print("    [DATA] error:", e)

        # If nothing present, skip
        if len(arrays) == 0:
            print(f"  Layer {layer}: no data from any source -> skipping")
            continue

        # Remove empty arrays
        for k in list(arrays.keys()):
            if arrays[k].size == 0:
                arrays.pop(k)

        if len(arrays) == 0:
            print(f"  Layer {layer}: all sources empty -> skipping")
            continue

        # determine histogram range from combined data, with small margins
        combined = np.concatenate([v for v in arrays.values()])
        # if combined contains nan/inf, filter
        combined = combined[np.isfinite(combined)]
        if combined.size == 0:
            print(f"  Layer {layer}: combined finite array empty -> skipping")
            continue

        # xmin = float(np.min(combined))
        # xmax = float(np.max(combined))
        # if xmin == xmax:
        #     # create a small window
        #     xmin -= 0.5
        #     xmax += 0.5

        # remove non-finite
        finite = combined[np.isfinite(combined)]
        if finite.size == 0:
            print(f"Layer {layer}: no finite values -> skipping")
            continue

        # --- percentile-based axis to avoid outliers ---
        xlow  = np.percentile(finite, 0.1)   # lower 0.1%
        xhigh = np.percentile(finite, 99.9)  # upper 99.9%

        # If too narrow, widen a bit
        if xhigh - xlow < 1e-6:
            xlow -= 0.5
            xhigh += 0.5

        # Add margin
        xmin = float(xlow)  - 0.05 * abs(xlow)
        xmax = float(xhigh) + 0.10 * abs(xhigh)


        # create histograms for each source
        histos = {}
        nbins = 200
        for src, vals in arrays.items():
            hname = f"h_{src}_E{E}_L{layer}"
            hist = ROOT.TH1F(hname, f"{src} E{E} L{layer}", nbins, xmin, xmax)
            for v in vals:
                if np.isfinite(v):
                    hist.Fill(float(v))
            # normalize to area=1 for shape comparison if integral>0
            integ = hist.Integral()
            if integ > 0:
                hist.Scale(1.0 / integ)
            histos[src] = hist
            # write histogram to ROOT file
            hist.Write()

        # Drawing: ensure consistent order and styles
        c = ROOT.TCanvas("c", "", 900, 700)
        first = True
        legend = ROOT.TLegend(0.62, 0.66, 0.88, 0.88)
        style_map = {"Particle_Gun": (ROOT.kGreen+2, 2), "MC": (ROOT.kRed, 2), "DATA": (ROOT.kBlue, 2)}
        # draw a nice frame first (use combined min/max)
        frame = ROOT.TH1F(f"frame_E{E}_L{layer}", f"Beam Energy: {E} GeV - Layer: {layer}", nbins, xmin, xmax)
        frame.SetDirectory(0)
        frame.GetYaxis().SetTitle("Normalized entries")
        frame.GetXaxis().SetTitle("Energy [MIPS]")
        frame.SetMinimum(0.0)
        frame.SetMaximum(max(h.GetMaximum() for h in histos.values()) * 1.4)
        frame.Draw()

        for src in ["Particle_Gun", "MC", "DATA"]:
            if src not in histos:
                continue
            h = histos[src]
            color, width = style_map.get(src, (ROOT.kBlack, 2))
            h.SetLineColor(color)
            h.SetLineWidth(width)
            h.Draw("HIST SAME")
            legend.AddEntry(h, src, "l")

        legend.SetBorderSize(0)
        legend.Draw()

        # Save canvas
        pngname = os.path.join(energy_dir, f"layer_{layer}.png")
        pdfname = os.path.join(energy_dir, f"layer_{layer}.pdf")
        c.SaveAs(pngname)
        c.SaveAs(pdfname)
        c.Close()

        print(f"  Layer {layer}: plotted [{', '.join(histos.keys())}] -> {pngname}")


# finalize
outroot.Close()
print("\nAll done. ROOT file:", out_root_name)
print("Plots saved under:", plot_base_dir)
