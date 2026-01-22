# import awkward as ak
# import uproot
# import numpy as np
# import ROOT
# import pickle
# import os

# ROOT.gROOT.SetBatch(True)
# ROOT.gStyle.SetOptStat(0)

# # ==================================================
# # Cruijff function
# # ==================================================
# # def Cruijff(x, par):
# #     mean, sigmaL, sigmaR, alphaL, alphaR, norm = par
# #     dx = x[0] - mean

# #     if dx < 0:
# #         sigma2 = 2.0 * sigmaL**2 + alphaL * dx**2
# #     else:
# #         sigma2 = 2.0 * sigmaR**2 + alphaR * dx**2

# #     if sigma2 <= 0 or not np.isfinite(sigma2):
# #         return 0.0

# #     return norm * np.exp(-dx * dx / sigma2)

# def Cruijff(x, par):
#     mean   = par[0]
#     sigmaL = par[1]
#     sigmaR = par[2]
#     alphaL = par[3]
#     alphaR = par[4]
#     norm   = par[5]

#     dx = x[0] - mean

#     if dx < 0:
#         sigma2 = 2.0 * sigmaL * sigmaL + alphaL * dx * dx
#     else:
#         sigma2 = 2.0 * sigmaR * sigmaR + alphaR * dx * dx

#     if sigma2 <= 0 or not np.isfinite(sigma2):
#         return 0.0

#     exponent = -dx * dx / sigma2
#     if not np.isfinite(exponent):
#         return 0.0

#     return norm * np.exp(exponent)



# # ==================================================
# # Dynamic fit range around peak
# # ==================================================
# def get_dynamic_fit_range(hist, coverage=0.95):
#     peak = hist.GetMaximumBin()
#     total = hist.Integral()
#     integ = hist.GetBinContent(peak)

#     lo = hi = peak
#     while integ / total < coverage:
#         if lo > 1:
#             lo -= 1
#             integ += hist.GetBinContent(lo)
#         if hi < hist.GetNbinsX():
#             hi += 1
#             integ += hist.GetBinContent(hi)
#         if lo == 1 and hi == hist.GetNbinsX():
#             break

#     return hist.GetBinLowEdge(lo), hist.GetBinLowEdge(hi + 1)


# # ==================================================
# # PGun → event-level energy sum
# # data[E][layer][event][rechit]
# # ==================================================
# def event_energy_from_PGun_energy(energy_dict):
#     layers = list(energy_dict.keys())
#     n_events = len(energy_dict[layers[0]])

#     evt_sum = np.zeros(n_events)
#     for layer in layers:
#         for i_evt, rechits in enumerate(energy_dict[layer]):
#             # calibration applied PER rechit
#             evt_sum[i_evt] += sum(2180.5 * e + 0.5 for e in rechits)

#     return evt_sum


# # ==================================================
# # Inputs
# # ==================================================
# energies = [20, 30, 50, 80, 100, 120, 150, 200, 250, 300]

# MC_base  = "./processed_files_good_rechits_MC/merged/E_"
# PGun_FILE = "layer_energy_jagged.PGun"

# outdir = "/eos/user/b/bbapi/www/HGCAL_Data_Analysis/Overlay_Cruijff_MC_vs_PGun"
# os.makedirs(outdir, exist_ok=True)

# # ==================================================
# # Load PGun once
# # ==================================================
# with open(PGun_FILE, "rb") as f:
#     PGun_data = pickle.load(f)

# # ==================================================
# # Loop over energies
# # ==================================================
# for E in energies:
#     print(f"\n=== {E} GeV ===")

#     # ------------------------------
#     # MC
#     # ------------------------------
#     mc_file = f"{MC_base}{E}GeV_merged.root"
#     mc_tree = uproot.open(mc_file)["rechitntupler/hits"]

#     mc_arr = mc_tree.arrays(
#         ["rechit_energy", "rechit_layer"],
#         library="ak"
#     )
#     mc_arr = mc_arr[mc_arr.rechit_layer <= 28]

#     mc_sum = ak.sum(mc_arr.rechit_energy, axis=1).to_numpy()
#       # SAME calibration as PGun

#     # ------------------------------
#     # PGun
#     # ------------------------------
#     PGun_sum = event_energy_from_PGun_energy(PGun_data[E])

#     # ------------------------------
#     # Common range
#     # ------------------------------
#     raw = np.concatenate([mc_sum, PGun_sum])
#     xmin, xmax = np.percentile(raw, [0.5, 99.5])
#     dx = xmax - xmin
#     xmin -= 0.05 * dx
#     xmax += 0.05 * dx

#     # ------------------------------
#     # Histograms
#     # ------------------------------
#     hMC = ROOT.TH1F(f"hMC_{E}", "", 200, xmin, xmax)
#     hPGun = ROOT.TH1F(f"hPGun_{E}", "", 200, xmin, xmax)

#     for x in mc_sum:
#         hMC.Fill(x)
#     for x in PGun_sum:
#         hPGun.Fill(x)

#     hMC.Scale(1.0 / hMC.Integral())
#     hPGun.Scale(1.0 / hPGun.Integral())

#     hMC.SetLineColor(ROOT.kRed)
#     hMC.SetLineWidth(2)
#     hPGun.SetLineColor(ROOT.kBlue)
#     hPGun.SetLineWidth(2)

#     # ------------------------------
#     # Fit ranges
#     # ------------------------------
#     loMC, hiMC   = get_dynamic_fit_range(hMC)
#     loPGun, hiPGun = get_dynamic_fit_range(hPGun)

#     # ------------------------------
#     # Cruijff fits
#     # ------------------------------
#     fMC = ROOT.TF1(f"fMC_{E}", Cruijff, loMC, hiMC, 6)
#     fPGun = ROOT.TF1(f"fPGun_{E}", Cruijff, loPGun, hiPGun, 6)

#     for f, h in [(fMC, hMC), (fPGun, hPGun)]:
#         mean = h.GetMean()
#         rms  = h.GetRMS()
#         norm = h.GetMaximum()
#         f.SetParameters(mean, rms, rms, 0.1, 0.1, norm)
#         f.SetParLimits(0, mean - 2*rms, mean + 2*rms)
#         f.SetParLimits(1, 0.001, 1.0)
#         f.SetParLimits(2, 0.001, 1.0)
#         f.SetParLimits(3, 0.0, 0.5)
#         f.SetParLimits(4, 0.0, 0.5)
#         f.SetParLimits(5, 1, 1e7)

#     hMC.Fit(fMC, "RQ")
#     hPGun.Fit(fPGun, "RQ")

#     mu_MC  = fMC.GetParameter(0)
#     mu_PGun = fPGun.GetParameter(0)

#     fMC.SetLineColor(ROOT.kRed)
#     fPGun.SetLineColor(ROOT.kBlue)
#     fPGun.SetLineStyle(2)

#     # ------------------------------
#     # Plot
#     # ------------------------------
#     c = ROOT.TCanvas(f"c_{E}", "", 800, 600)
#     c.SetLeftMargin(0.12)

#     hMC.GetXaxis().SetTitle("Summed rechit energy / calibration")
#     hMC.GetYaxis().SetTitle("Normalized entries")

#     hMC.Draw("HIST")
#     hPGun.Draw("HIST SAME")
#     fMC.Draw("SAME")
#     fPGun.Draw("SAME")

#     leg = ROOT.TLegend(0.55, 0.60, 0.88, 0.88)
#     leg.SetBorderSize(0)
#     leg.SetFillStyle(0)
#     leg.AddEntry(hMC,  f"MC {E} GeV", "l")
#     leg.AddEntry(0,    f"#mu_{{MC}} = {mu_MC:.4f}", "")
#     leg.AddEntry(hPGun, "PGun", "l")
#     leg.AddEntry(0,    f"#mu_{{PGun}} = {mu_PGun:.4f}", "")
#     leg.Draw()

#     c.SaveAs(f"{outdir}/Overlay_Cruijff_{E}GeV.png")
#     c.SaveAs(f"{outdir}/Overlay_Cruijff_{E}GeV.pdf")
#     c.Close()

# print("\nAll overlay Cruijff fits done.")


import awkward as ak
import uproot
import numpy as np
import ROOT
import pickle
import os

ROOT.gROOT.SetBatch(True)
ROOT.gStyle.SetOptStat(0)

# ==================================================
# Cruijff function (PyROOT-safe)
# ==================================================
def Cruijff(x, par):
    mean   = par[0]
    sigmaL = par[1]
    sigmaR = par[2]
    alphaL = par[3]
    alphaR = par[4]
    norm   = par[5]

    dx = x[0] - mean

    if dx < 0:
        sigma2 = 2.0 * sigmaL * sigmaL + alphaL * dx * dx
    else:
        sigma2 = 2.0 * sigmaR * sigmaR + alphaR * dx * dx

    if sigma2 <= 0 or not np.isfinite(sigma2):
        return 0.0

    exponent = -dx * dx / sigma2
    if not np.isfinite(exponent):
        return 0.0

    return norm * np.exp(exponent)

def Gaussian(x, par):
    norm  = par[0]
    mean  = par[1]
    sigma = par[2]

    if sigma <= 0:
        return 0.0

    dx = x[0] - mean
    return norm * np.exp(-0.5 * dx*dx / (sigma*sigma))



# ==================================================
# Dynamic fit range around peak
# ==================================================
def get_dynamic_fit_range(hist, coverage=0.95):
    peak = hist.GetMaximumBin()
    total = hist.Integral()
    integ = hist.GetBinContent(peak)

    lo = hi = peak
    while integ / total < coverage:
        if lo > 1:
            lo -= 1
            integ += hist.GetBinContent(lo)
        if hi < hist.GetNbinsX():
            hi += 1
            integ += hist.GetBinContent(hi)
        if lo == 1 and hi == hist.GetNbinsX():
            break

    return hist.GetBinLowEdge(lo), hist.GetBinLowEdge(hi + 1)


# ==================================================
# PGun → event-level energy sum
# data[E][layer][event][rechit]
# ==================================================
def event_energy_from_PGun_energy(energy_dict):
    layers = list(energy_dict.keys())
    n_events = len(energy_dict[layers[0]])

    evt_sum = np.zeros(n_events)
    for layer in layers:
        for i_evt, rechits in enumerate(energy_dict[layer]):
            # Apply PGun-only transformation (BY DESIGN)
            evt_sum[i_evt] += sum(2880.5 * e + 0.5 for e in rechits)

    return evt_sum


# ==================================================
# Inputs
# ==================================================
energies = [20, 30, 50, 80, 100, 120, 150, 200, 250, 300]

MC_base  = "./processed_files_good_rechits_MC/merged/E_"
DATA_base = "./processed_files_good_rechits_DATA/merged/E_"
PGun_FILE = "layer_energy_jagged_1GeV.pkl"

outdir = "/eos/user/b/bbapi/www/HGCAL_Data_Analysis/Overlay_Cruijff_MC_vs_PKL_vs_DATA_1GeV"
os.makedirs(outdir, exist_ok=True)

# ==================================================
# Load PGun once
# ==================================================
with open(PGun_FILE, "rb") as f:
    PGun_data = pickle.load(f)

energies_list = []

sigma_MC_list = []
sigma_DATA_list = []
sigma_PGun_list = []

mu_MC_list = []
mu_DATA_list = []
mu_PGun_list = []

sigma_over_mu_MC_list = []
sigma_over_mu_DATA_list = []
sigma_over_mu_PGun_list = []


# ==================================================
# Loop over energies
# ==================================================
for E in energies:

    # ------------------------------
    # MC (RAW, no transformation)
    # ------------------------------
    mc_file = f"{MC_base}{E}GeV_merged.root"
    mc_tree = uproot.open(mc_file)["rechitntupler/hits"]

    mc_arr = mc_tree.arrays(
        ["rechit_energy", "rechit_layer"],
        library="ak"
    )
    mc_arr = mc_arr[mc_arr.rechit_layer <= 28]

    mc_sum = ak.sum(mc_arr.rechit_energy, axis=1).to_numpy()

    DATA_file = f"{DATA_base}{E}GeV_merged.root"
    data_tree = uproot.open(DATA_file)["rechitntupler/hits"]

    data_arr = data_tree.arrays(
        ["rechit_energy", "rechit_layer"],
        library="ak"
    )
    data_arr = data_arr[data_arr.rechit_layer <= 28]
    data_sum = ak.sum(data_arr.rechit_energy, axis=1).to_numpy()

    # ------------------------------
    # PGun (TRANSFORMED)
    # ------------------------------
    PGun_sum = event_energy_from_PGun_energy(PGun_data[E])

    # ------------------------------
    # Histogram ranges (SEPARATE)
    # ------------------------------
    xmin_MC, xmax_MC   = np.percentile(mc_sum,  [0.5, 99.5])
    xmin_DATA, xmax_DATA   = np.percentile(data_sum,  [0.5, 99.5])
    xmin_PGun, xmax_PGun = np.percentile(PGun_sum, [0.5, 99.5])

    xmin = min(xmin_MC, xmin_DATA, xmin_PGun)
    xmax = max(xmax_MC, xmax_DATA, xmax_PGun)

    dx = xmax - xmin
    xmin -= 0.05 * dx
    xmax += 0.05 * dx

    # ------------------------------
    # Histograms
    # ------------------------------
    hMC  = ROOT.TH1F(f"hMC_{E}",  f"Summed rechit energy distribution ({E} GeV)", 100, xmin, xmax)
    hDATA = ROOT.TH1F(f"hDATA_{E}", f"Summed rechit energy distribution ({E} GeV)", 100, xmin, xmax)
    hPGun = ROOT.TH1F(f"hPGun_{E}", f"Summed rechit energy distribution ({E} GeV)", 100, xmin, xmax)


    for x in mc_sum:
        hMC.Fill(x)
    for x in data_sum:
        hDATA.Fill(x)
    for x in PGun_sum:
        hPGun.Fill(x)

    hMC.Scale(1.0 / hMC.Integral())
    hDATA.Scale(1.0 / hDATA.Integral())
    hPGun.Scale(1.0 / hPGun.Integral())

    hMC.SetLineColor(ROOT.kRed)
    hMC.SetLineWidth(2)
    hDATA.SetLineColor(ROOT.kGreen)
    hDATA.SetLineWidth(2)
    hPGun.SetLineColor(ROOT.kBlue)
    hPGun.SetLineWidth(2)

    # ------------------------------
    # Fit ranges (independent)
    # ------------------------------
    loMC, hiMC   = get_dynamic_fit_range(hMC)
    loDATA, hiDATA = get_dynamic_fit_range(hDATA)
    loPGun, hiPGun = get_dynamic_fit_range(hPGun)

    print(" fit range MC  : ", loMC, hiMC)
    print(" fit range DATA : ", loDATA, hiDATA)
    print(" fit range PGun : ", loPGun, hiPGun)

    # ------------------------------
    # Cruijff fits
    # ------------------------------
    # fMC  = ROOT.TF1(f"fMC_{E}",  Cruijff, loMC,  hiMC,  6)
    # fPGun = ROOT.TF1(f"fPGun_{E}", Cruijff, loPGun, hiPGun, 6)

    # for f, h in [(fMC, hMC), (fPGun, hPGun)]:
    #     mean = h.GetMean()
    #     rms  = h.GetRMS()
    #     norm = h.GetMaximum()

    #     print(" mean =", mean, " rms =", rms, " norm =", norm)

    #     f.SetParameters(mean, rms, rms, 0.05, 0.05, norm)

    #     f.SetParLimits(0, mean - 2*rms, mean + 2*rms)
    #     f.SetParLimits(1, 0.05 * rms, 2.0 * rms)
    #     f.SetParLimits(2, 0.05 * rms, 2.0 * rms)
    #     # f.SetParLimits(3, 0.0, 0.5)
    #     # f.SetParLimits(4, 0.0, 0.5)
    #     f.SetParLimits(5, 0.0, 2*norm)

    # ------------------------------
    # Gaussian fits
    # ------------------------------
    fMC  = ROOT.TF1(f"fMC_{E}",  Gaussian, loMC,  hiMC, 3)
    fDATA = ROOT.TF1(f"fDATA_{E}", Gaussian, loDATA, hiDATA, 3)
    fPGun = ROOT.TF1(f"fPGun_{E}", Gaussian, loPGun, hiPGun, 3)


    ymax = max(
        hMC.GetMaximum(),
        hPGun.GetMaximum(),
        fMC.GetMaximum(),
        fPGun.GetMaximum(),
        fDATA.GetMaximum()
    )

    hMC.SetMaximum(1.25 * ymax)


    for f, h in [(fMC, hMC), (fPGun, hPGun), (fDATA, hDATA)]:
        mean = h.GetMean()
        rms  = h.GetRMS()
        norm = h.GetMaximum()

        # ROOT gaus parameters: [0]=norm, [1]=mean, [2]=sigma
        f.SetParameters(norm, mean, rms)

        f.SetParLimits(1, mean - 2*rms, mean + 2*rms)
        f.SetParLimits(2, 0.1*rms, 2.0*rms)


    hMC.Fit(fMC,  "RE", "", loMC, hiMC)
    hDATA.Fit(fDATA, "RE", "", loDATA, hiDATA)
    hPGun.Fit(fPGun, "RE", "", loPGun, hiPGun)

    mu_MC  = fMC.GetParameter(1)
    mu_PGun = fPGun.GetParameter(1)
    mu_DATA = fDATA.GetParameter(1)
    sigma_MC  = fMC.GetParameter(2)
    sigma_PGun = fPGun.GetParameter(2)
    sigma_DATA = fDATA.GetParameter(2)

    ratio = mu_PGun / mu_MC
    ratio_DATA = mu_DATA / mu_MC

    sigma_over_mu_MC  = sigma_MC  / mu_MC
    sigma_over_mu_PGun = sigma_PGun / mu_PGun
    sigma_over_mu_DATA = sigma_DATA / mu_DATA

    energies_list.append(E)

    sigma_MC_list.append(sigma_MC)
    sigma_DATA_list.append(sigma_DATA)
    sigma_PGun_list.append(sigma_PGun)

    mu_MC_list.append(mu_MC)
    mu_DATA_list.append(mu_DATA)
    mu_PGun_list.append(mu_PGun)

    sigma_over_mu_MC_list.append(sigma_over_mu_MC)
    sigma_over_mu_DATA_list.append(sigma_over_mu_DATA)
    sigma_over_mu_PGun_list.append(sigma_over_mu_PGun)

    print(f"{E} GeV :  MC #sigma/#mu = {sigma_over_mu_MC:.4f}   PGun #sigma/#mu = {sigma_over_mu_PGun:.4f}   DATA #sigma/#mu = {sigma_over_mu_DATA:.4f}")



    c = ROOT.TCanvas(f"c_{E}", "", 900, 600)

    c.SetLeftMargin(0.12)
    c.SetRightMargin(0.30)

    hMC.GetXaxis().SetTitle("Summed rechit energy")
    hMC.GetYaxis().SetTitle("Normalized entries")

    # hMC.SetMarkerStyle(20)
    # hMC.SetMarkerSize(0.8)
    # hMC.SetLineWidth(0)

    # hPGun.SetMarkerStyle(21)
    # hPGun.SetMarkerSize(0.8)
    # hPGun.SetLineWidth(0)

    # hMC.Draw("P")
    # hPGun.Draw("P SAME")

    # fMC.Draw("SAME")
    # fPGun.Draw("SAME")

    # MC style (blue)
    hMC.SetMarkerStyle(20)
    hMC.SetMarkerSize(0.8)
    hMC.SetMarkerColor(ROOT.kBlue+1)
    hMC.SetLineColor(ROOT.kBlue+1)
    hMC.SetLineWidth(2)

    # PGun style (red)
    hPGun.SetMarkerStyle(21)
    hPGun.SetMarkerSize(0.8)
    hPGun.SetMarkerColor(ROOT.kRed+1)
    hPGun.SetLineColor(ROOT.kRed+1)
    hPGun.SetLineWidth(2)

    hDATA.SetMarkerStyle(22)
    hDATA.SetMarkerSize(0.8)
    hDATA.SetMarkerColor(ROOT.kGreen+1)
    hDATA.SetLineColor(ROOT.kGreen+1)
    hDATA.SetLineWidth(2)

    n_MC   = int(hMC.GetEntries())
    n_DATA = int(hDATA.GetEntries())
    n_PGun = int(hPGun.GetEntries())


    hMC.Draw("P")
    hDATA.Draw("P SAME")
    hPGun.Draw("P SAME")

    fMC.SetLineColor(ROOT.kBlue+1)
    fDATA.SetLineColor(ROOT.kGreen+1)
    fPGun.SetLineColor(ROOT.kRed+1)

    fMC.Draw("SAME")
    fDATA.Draw("SAME")
    fPGun.Draw("SAME")

    latex = ROOT.TLatex()
    latex.SetNDC(True)
    latex.SetTextFont(42)
    latex.SetTextSize(0.035)

    latex.DrawLatex(0.15, 0.86, "Bin width = 1 GeV")


    leg = ROOT.TLegend(0.72, 0.45, 0.98, 0.88)
    leg.SetBorderSize(0)
    leg.SetFillStyle(0)
    leg.SetTextSize(0.035)


    # leg.AddEntry(hMC,  f"MC {E} GeV", "p")
    # leg.AddEntry(0,    f"#mu_{{MC}} = {mu_MC:.1f}", "")
    # leg.AddEntry(0,    f"#sigma_{{MC}} = {sigma_MC:.1f}", "")
    # leg.AddEntry(hPGun, f"PGun {E} GeV", "p")
    # leg.AddEntry(0,    f"#mu_{{PGun}} = {mu_PGun:.1f}", "")
    # leg.AddEntry(0,    f"#sigma_{{PGun}} = {sigma_PGun:.1f}", "")

    leg.AddEntry(hMC, f"MC (N={n_MC})", "p")
    leg.AddEntry(0,   f"#mu_{{MC}} = {mu_MC:.1f}", "")
    leg.AddEntry(0,   f"#sigma_{{MC}} = {sigma_MC:.1f}", "")

    leg.AddEntry(hDATA, f"DATA (N={n_DATA})", "p")
    leg.AddEntry(0,     f"#mu_{{DATA}} = {mu_DATA:.1f}", "")
    leg.AddEntry(0,     f"#sigma_{{DATA}} = {sigma_DATA:.1f}", "")

    leg.AddEntry(hPGun, f"PGun (N={n_PGun})", "p")
    leg.AddEntry(0,     f"#mu_{{PGun}} = {mu_PGun:.1f}", "")
    leg.AddEntry(0,     f"#sigma_{{PGun}} = {sigma_PGun:.1f}", "")

    leg.Draw()

    leg2 = ROOT.TLegend(0.72, 0.10, 0.98, 0.42)
    leg2.SetBorderSize(0)
    leg2.SetFillStyle(0)
    leg2.AddEntry(0, "#bf{Ratios}", "")
    leg2.AddEntry(0, f"#mu_{{PGun}} / #mu_{{MC}} = {ratio:.3f}", "")
    leg2.AddEntry(0, f"#mu_{{DATA}} / #mu_{{MC}} = {ratio_DATA:.3f}", "")
    leg2.AddEntry(0, f"#sigma / #mu MC  = {sigma_over_mu_MC:.3f}", "")
    leg2.AddEntry(0, f"#sigma / #mu PGun = {sigma_over_mu_PGun:.3f}", "")
    leg2.AddEntry(0, f"#sigma / #mu DATA = {sigma_over_mu_DATA:.3f}", "")
    leg2.Draw()

    c.SaveAs(f"{outdir}/Overlay_Cruijff_{E}GeV.png")
    c.SaveAs(f"{outdir}/Overlay_Cruijff_{E}GeV.pdf")
    c.Close()

c1 = ROOT.TCanvas("c_sigma", "Resolution at each beam energy", 900, 600)

g_sigma_MC = ROOT.TGraph(len(energies_list),
                         np.array(energies_list, dtype=float),
                         np.array(sigma_MC_list, dtype=float))

g_sigma_DATA = ROOT.TGraph(len(energies_list),
                         np.array(energies_list, dtype=float),
                         np.array(sigma_DATA_list, dtype=float))


g_sigma_PGun = ROOT.TGraph(len(energies_list),
                           np.array(energies_list, dtype=float),
                           np.array(sigma_PGun_list, dtype=float))

g_sigma_MC.SetLineColor(ROOT.kRed)
g_sigma_MC.SetMarkerColor(ROOT.kRed)
g_sigma_MC.SetMarkerStyle(20)

g_sigma_DATA.SetLineColor(ROOT.kGreen)
g_sigma_DATA.SetMarkerColor(ROOT.kGreen)
g_sigma_DATA.SetMarkerStyle(22)

g_sigma_PGun.SetLineColor(ROOT.kBlue)
g_sigma_PGun.SetMarkerColor(ROOT.kBlue)
g_sigma_PGun.SetMarkerStyle(21)

# g_sigma_MC.SetTitle(";Energy [GeV];#sigma")

g_sigma_PGun.SetTitle("Resolution at each beam energy;Beam energy E [GeV];#sigma");

g_sigma_PGun.GetXaxis().SetTitleSize(0.05);
g_sigma_PGun.GetYaxis().SetTitleSize(0.05);

g_sigma_PGun.Draw("AP")
g_sigma_MC.Draw("P SAME")
g_sigma_DATA.Draw("P SAME")

g_sigma_PGun.GetYaxis().SetRangeUser(50.0, 500.0)

lat1 = ROOT.TLatex()
lat1.SetNDC(True)
lat1.SetTextFont(42)
lat1.SetTextSize(0.035)

lat1.DrawLatex(0.72, 0.18, "Bin width = 1 GeV")


legS = ROOT.TLegend(0.15, 0.70, 0.40, 0.88)
legS.SetBorderSize(0)
legS.SetFillStyle(0)
legS.AddEntry(g_sigma_MC,  "#sigma  MC",  "lp")
legS.AddEntry(g_sigma_PGun,"#sigma  PGun","lp")
legS.AddEntry(g_sigma_DATA,"#sigma  DATA","lp")
legS.Draw()

c1.SaveAs(f"{outdir}/sigma_vs_energy.png")
c1.SaveAs(f"{outdir}/sigma_vs_energy.pdf")
c1.Close()


c2 = ROOT.TCanvas("c_sigma_over_mu", "Relative resolution at each beam energy", 900, 600)
c2.SetLeftMargin(0.14)

g_somu_MC = ROOT.TGraph(len(energies_list),
                        np.array(energies_list, dtype=float),
                        np.array(sigma_over_mu_MC_list, dtype=float))

g_somu_DATA = ROOT.TGraph(len(energies_list),
                        np.array(energies_list, dtype=float),
                        np.array(sigma_over_mu_DATA_list, dtype=float))

g_somu_PGun = ROOT.TGraph(len(energies_list),
                          np.array(energies_list, dtype=float),
                          np.array(sigma_over_mu_PGun_list, dtype=float))

g_somu_MC.SetLineColor(ROOT.kBlue)
g_somu_MC.SetMarkerColor(ROOT.kBlue)
g_somu_MC.SetMarkerStyle(20)

g_somu_DATA.SetLineColor(ROOT.kGreen)
g_somu_DATA.SetMarkerColor(ROOT.kGreen)
g_somu_DATA.SetMarkerStyle(22)

g_somu_PGun.SetLineColor(ROOT.kRed)
g_somu_PGun.SetMarkerColor(ROOT.kRed)
g_somu_PGun.SetMarkerStyle(21)

# g_somu_MC.SetLineStyle(0)
# g_somu_MC.SetMarkerStyle(20)
# g_somu_MC.SetMarkerSize(1.4)

# g_somu_PGun.SetLineStyle(0)
# g_somu_PGun.SetMarkerStyle(21)
# g_somu_PGun.SetMarkerSize(1.4)


# g_somu_MC.SetTitle(";Energy [GeV];#sigma / #mu")

g_somu_PGun.SetTitle("Relative resolution at each beam energy;Beam energy E [GeV];#sigma/#mu");

g_somu_PGun.GetXaxis().SetTitleSize(0.05);
g_somu_PGun.GetYaxis().SetTitleSize(0.05);
g_somu_PGun.GetYaxis().SetTitleOffset(1.4)


g_somu_PGun.SetMinimum(0.0)
g_somu_PGun.SetMaximum(0.10)

# g_somu_MC.Draw("APL")
# g_somu_PGun.Draw("APL SAME")

g_somu_PGun.Draw("AP")
g_somu_MC.Draw("P SAME")
g_somu_DATA.Draw("P SAME")

lat2 = ROOT.TLatex()
lat2.SetNDC(True)
lat2.SetTextFont(42)
lat2.SetTextSize(0.035)

lat2.DrawLatex(0.15, 0.86, "Bin width = 1 GeV")

# g_somu_PGun.GetYaxis().SetRangeUser(0.0, 0.14)

legR = ROOT.TLegend(0.65, 0.70, 0.90, 0.88)
legR.SetBorderSize(0)
legR.SetFillStyle(0)
legR.AddEntry(g_somu_MC,  "#sigma/#mu  MC",  "lp")
legR.AddEntry(g_somu_PGun,"#sigma/#mu  PGun","lp")
legR.AddEntry(g_somu_DATA,"#sigma/#mu  DATA","lp")
legR.Draw()

c2.SaveAs(f"{outdir}/sigmaOverMu_vs_energy.png")
c2.SaveAs(f"{outdir}/sigmaOverMu_vs_energy.pdf")
c2.Close()

c3 = ROOT.TCanvas("c_mu", "Mean at each beam energy", 900, 600)
c3.SetLeftMargin(0.14)


g_mu_MC = ROOT.TGraph(len(energies_list),
                      np.array(energies_list, dtype=float),
                      np.array(mu_MC_list, dtype=float))

g_mu_DATA = ROOT.TGraph(len(energies_list),
                        np.array(energies_list, dtype=float),
                        np.array(mu_DATA_list, dtype=float))

g_mu_PGun = ROOT.TGraph(len(energies_list),
                        np.array(energies_list, dtype=float),
                        np.array(mu_PGun_list, dtype=float))

# MC style (blue)
g_mu_MC.SetLineColor(ROOT.kBlue)
g_mu_MC.SetMarkerColor(ROOT.kBlue)
g_mu_MC.SetMarkerStyle(20)

# DATA style (green)
g_mu_DATA.SetLineColor(ROOT.kGreen)
g_mu_DATA.SetMarkerColor(ROOT.kGreen)
g_mu_DATA.SetMarkerStyle(22)

# PGun style (red)
g_mu_PGun.SetLineColor(ROOT.kRed)
g_mu_PGun.SetMarkerColor(ROOT.kRed)
g_mu_PGun.SetMarkerStyle(21)

g_mu_PGun.SetTitle("Mean reconstructed energy at each beam energy;Beam energy E [GeV];#mu [GeV]")
g_mu_PGun.GetXaxis().SetTitleSize(0.05)
g_mu_PGun.GetYaxis().SetTitleSize(0.05)
g_mu_PGun.GetYaxis().SetTitleOffset(1.4)


g_mu_PGun.Draw("AP")
g_mu_MC.Draw("P SAME")
g_mu_DATA.Draw("P SAME")

# Bin width label (bottom right or top-left — choose one)
lat3 = ROOT.TLatex()
lat3.SetNDC(True)
lat3.SetTextFont(42)
lat3.SetTextSize(0.035)
lat3.DrawLatex(0.15, 0.86, "Bin width = 1 GeV")

legM = ROOT.TLegend(0.65, 0.18, 0.90, 0.35)
legM.SetBorderSize(0)
legM.SetFillStyle(0)
legM.AddEntry(g_mu_MC,   "#mu  MC",   "lp")
legM.AddEntry(g_mu_PGun, "#mu  PGun", "lp")
legM.AddEntry(g_mu_DATA, "#mu  DATA", "lp")
legM.Draw()

c3.SaveAs(f"{outdir}/mu_vs_energy.png")
c3.SaveAs(f"{outdir}/mu_vs_energy.pdf")
c3.Close()



print("\nAll overlay Cruijff fits completed successfully.")

