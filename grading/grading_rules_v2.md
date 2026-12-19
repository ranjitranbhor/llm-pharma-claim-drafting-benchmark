# Grading rules, version 2 (19 December 2026)

These rules replace the element-counting and support parts of version 1 (AI_Grading_Prompt.md). The other rubric items are unchanged.

## 1. Elements of the granted claim 1
- An element is a single limitation: a named component, a recited amount or range, a process or administration step, the patient population, the disease, a dose or schedule, a dosage form, or a functional or property clause.
- A named component and its recited amount or range are **separate elements**. Example: "magnesium oxide" and "10-25 wt%".
- The element list for each patent is fixed in advance (`elements.py`, 50 patents, 337 elements, mean 6.7 per patent). Every grader uses the same list.

## 2. When a draft claim 1 captures an element
- **Identity.** The draft must name the same component, or a narrower species of it. A broader class does not capture a named component: "a disintegrant" does not capture "croscarmellose". A component offered only as an option does not count either (a Markush option, "at least one selected from…", "preferably…", "optionally…").
- **Amounts and ranges.** The draft value or range must be equal to the granted one or lie inside it. A range that only overlaps, or extends beyond it, does not count. Example: 0.2-0.8 mM does not capture 0.3-1.1 mM.
- **Compound names.** A compound counts when its chemical name is given correctly, a typographical slip aside. An undefined "Formula (I)" or "Compound 1", or a name for a different structure, does not count.
- **Detection.** Candidate captures were found by a pattern search of each draft claim 1. Every candidate was then confirmed or rejected by hand; corrections are listed in `review.py`.

## 3. Attainability
- An element is **attainable** when the text the model was given (title, abstract and description excerpt) discloses it.
- Generic drafting terms ("patient in need", "effective amount", "excipient") are always treated as attainable.
- Two coverage measures are reported:
  - **Raw coverage** = captured elements ÷ all elements.
  - **Attainable coverage** = captured attainable elements ÷ attainable elements.

## 4. Support (R3) across the whole claim set
- R3 was first judged on claim 1 against the input text.
- Every number with a unit, and every range, in **all** claims was then checked automatically against the input text. Each flag, together with non-numeric additions noted during grading (for example an excipient or polymer not mentioned in the input), was reviewed by hand.
- Final R3 = the lower of the claim-1 score and the dependent-claim score (2 = all supported, 1 = minor unsupported detail, 0 = several invented values or new subject matter).

## 5. Format and clarity
- **Format OK (yes/no)** replaces the R1 score. "Yes" means the right claim category and proper US claim form.
- **R2 clarity (0-2)** is unchanged.

## 6. Fatal defect (yes/no)
A draft has a fatal defect when its claim 1 is meaningless or unusable as a claim:
- it relies on an undefined formula, compound label or placeholder ("Formula (I)", "compound of the present invention", "an X amount");
- the chemical structure is missing;
- it names a different compound;
- it is in the wrong claim category, or has no method step;
- it claims what the input text describes as the prior art.

## 7. Scope
"Too broad" is split into two values:
- **Broader - supported**: claim 1 is broader than the granted claim but matches the disclosure's own broadest statements (claim-1 R3 = 2).
- **Broader - beyond disclosure**: claim 1 is broader than the granted claim and contains unsupported matter (claim-1 R3 < 2).

The other values are Comparable, Too narrow and Different invention.

## 8. Statistics
- Patents are blocks and models are treatments.
- Each measure gets a Friedman test, with Kendall's W as the effect size.
- Pairs of models are compared with Wilcoxon signed-rank tests (Pratt zero handling), Holm-corrected within each measure.
- Spearman correlations relate the automatic metrics (ROUGE) to the grades.

## 9. Reliability
- A stratified random 25 drafts (5 per model, 25 different patents, seed 2026) are graded independently by a human expert, Ranjit Ranbhor, using these rules.
- Agreement with the AI judge is reported as quadratic-weighted Cohen's kappa for the ordinal items, Spearman correlation for coverage, and percent agreement for scope and fatal defect.
