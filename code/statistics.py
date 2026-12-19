"""Statistical tests reported in the article (printed to the console).

Usage:  python statistics.py  (run from the repository's code/ folder)
Friedman tests with patents as blocks (Kendall's W), Wilcoxon signed-rank tests with Holm correction,
filed-versus-granted comparison and Spearman correlations.
"""
import itertools
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

DATA = Path(__file__).resolve().parent.parent / "data"
MODELS = ["qwen2.5:7b", "gemma2:9b", "mistral:7b", "llama3.1:8b", "phi3.5"]


def ci95(x):
    x = x.dropna()
    h = stats.t.ppf(0.975, len(x) - 1) * x.std(ddof=1) / np.sqrt(len(x))
    return round(x.mean(), 2), round(x.mean() - h, 2), round(x.mean() + h, 2)


def friedman(df, col):
    w = df.pivot_table(index="patent", columns="model", values=col).dropna()
    r = stats.friedmanchisquare(*[w[c] for c in w.columns])
    return len(w), r.statistic, r.pvalue, r.statistic / (len(w) * (w.shape[1] - 1))


def holm(p):
    p = np.asarray(p, float)
    o = np.argsort(p)
    adj = np.minimum(1, np.maximum.accumulate(p[o] * (len(p) - np.arange(len(p)))))
    out = np.empty_like(adj)
    out[o] = adj
    return out


def main():
    D = pd.read_csv(DATA / "rubric_grades_250.csv", dtype={"patent": str})
    S = pd.read_csv(DATA / "auto_scores_filed_vs_granted.csv", dtype={"patent": str})

    print("Per-model mean (95% CI)")
    for m in MODELS:
        d, s = D[D.model == m], S[S.model == m]
        print(m, "usability", ci95(d.R5_usability), "usable>=4 %.0f%%" % ((d.R5_usability >= 4).mean() * 100),
              "cov_att", ci95(d.coverage_attainable), "filed", ci95(s.filed_cov_att), "granted", ci95(s.granted_cov_att))

    print("\nFriedman tests (n, chi2, p, W)")
    for name, df, col in [("usability", D, "R5_usability"), ("coverage", D, "coverage_attainable"), ("clarity", D, "R2_clarity"),
                          ("support", D, "R3_all"), ("dependents", D, "R4_dependents"), ("fatal", D, "fatal"),
                          ("format", D, "format_ok"), ("filed_cov", S, "filed_cov_att"), ("granted_cov", S, "granted_cov_att"),
                          ("filed_rougeL", S, "filed_rougeL"), ("granted_rougeL", S, "granted_rougeL")]:
        n, chi2, p, W = friedman(df, col)
        print(f"{name:15s} n={n} chi2={chi2:.2f} p={p:.2g} W={W:.3f}")

    print("\nPairwise usability (Wilcoxon, Holm)")
    w = D.pivot_table(index="patent", columns="model", values="R5_usability")
    pairs = list(itertools.combinations(MODELS, 2))
    ps = [stats.wilcoxon(w[a], w[b], zero_method="pratt").pvalue for a, b in pairs]
    for (a, b), p, ph in zip(pairs, ps, holm(ps)):
        print(f"{a} vs {b}: diff={(w[a] - w[b]).mean():+.2f} p_holm={ph:.2g}")

    Sf = S.dropna(subset=["filed_cov_att", "granted_cov_att"])
    d = Sf.filed_cov_att - Sf.granted_cov_att
    d2 = (S.filed_rougeL - S.granted_rougeL).dropna()
    print("\nFiled vs granted: n=%d coverage %.2f vs %.2f p=%.2g; ROUGE-L %.2f vs %.2f p=%.2g" % (
        len(Sf), Sf.filed_cov_att.mean(), Sf.granted_cov_att.mean(), stats.wilcoxon(d).pvalue,
        S.filed_rougeL.mean(), S.granted_rougeL.mean(), stats.wilcoxon(d2).pvalue))

    M = D.merge(S[["Item", "granted_rougeL"]], on="Item")
    print("Spearman ROUGE-L(granted) vs usability: %.2f; vs attainable coverage: %.2f" % (
        stats.spearmanr(M.granted_rougeL, M.R5_usability).statistic,
        stats.spearmanr(M.granted_rougeL, M.coverage_attainable, nan_policy="omit").statistic))
    g = [x.R5_usability for _, x in D.groupby("claim1_type")]
    print("Usability by claim type, Mann-Whitney p=%.2g" % stats.mannwhitneyu(*g).pvalue)


if __name__ == "__main__":
    main()
