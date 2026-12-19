# Free open-weight LLMs as drafters of pharmaceutical patent claims

Data and code for the benchmark described in:

> R. Ranbhor, *Free open-weight language models as drafters of pharmaceutical patent claims: a benchmark against filed and granted claims of 50 US patents* (submitted to World Patent Information).

Five open-weight models (Llama 3.1 8B, Qwen 2.5 7B, Mistral 7B, Gemma 2 9B, Phi-3.5) drafted claim 1 and four dependent claims for 50 US pharmaceutical patents granted in 2019–2023, from the title, abstract and first 12,000 characters of each description. The 250 drafts were graded with a fixed rubric and scored automatically against the claim 1 as filed and as granted.

## Contents

| Path | What it holds |
|---|---|
| `data/patent_list_50.csv` | The 50 patents: number, company, claim 1 type, grant date |
| `data/filed_and_granted_claims_50.csv` | Pre-grant publication, filed claim 1 (first independent claim not cancelled), granted claim 1, description length, share of description given to the models, share of granted-claim elements already in the filed claim |
| `data/model_inputs_50.jsonl` | Exact text given to the models for each patent |
| `data/drafts_250.csv` | All 250 drafts (model, patent, claim 1 and full claim set) |
| `data/rubric_grades_250.csv` | Rubric grades for every draft, with element captures, scope, fatal-defect flag and a one-line reason |
| `data/auto_scores_filed_vs_granted.csv` | Automatic element coverage and ROUGE-L against the filed and granted claim 1 |
| `code/LLM_Claim_Drafting_Benchmark.ipynb` | Google Colab notebook: fetches the patents, builds the inputs and runs the five models with Ollama |
| `code/gp_parse.py` | Google Patents page parser used by the notebook |
| `code/fetch_claims.py` | Fetches a publication and returns its first independent claim not cancelled |
| `code/score_filed_vs_granted.py` | Element splitting, attainability, coverage and ROUGE-L scoring |
| `code/statistics.py` | Friedman, Wilcoxon (Holm) and Spearman analyses reported in the article |
| `grading/rubric_prompt.md` | Grading rubric given to the judge |
| `grading/grading_rules_v2.md` | Written rules for elements, attainability, support, fatal defects and scope |
| `grading/reference_elements.py` | Fixed element lists of each granted claim 1 |

## Reproducing

Drafting (GPU runtime in Google Colab): open `code/LLM_Claim_Drafting_Benchmark.ipynb` and run the cells in order. Settings: temperature 0, seed 42, context 8,192 tokens, at most 700 new tokens, default 4-bit Ollama builds.

Scoring and statistics (Python 3.9+, pandas, numpy, scipy):

```bash
pip install pandas numpy scipy requests beautifulsoup4
cd code
python score_filed_vs_granted.py   # rewrites data/auto_scores_filed_vs_granted.csv
python statistics.py               # prints the tests reported in the article
```

## Licence

Code: MIT licence (see `LICENSE`). Data derived from public US patent documents; draft claims and grades are released under CC BY 4.0.

## Citation

Please cite the article above. Contact: Ranjit Ranbhor.
