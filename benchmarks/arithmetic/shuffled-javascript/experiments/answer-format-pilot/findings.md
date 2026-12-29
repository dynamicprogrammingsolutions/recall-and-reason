# Answer-format pilot findings

The pilot collected 96 API responses: eight fixed puzzles per model, three instruction wordings and two fresh attempts per puzzle/wording, at medium effort. Every API request succeeded. Three responses failed the exact answer grammar and are unscored. No numeric answer was extracted from those replies.

| Model | Wording | Correct / valid | Valid / requested | Invalid format |
| --- | --- | ---: | ---: | ---: |
| GPT-6 Luna | Original request | 6/16 | 16/16 | 0 |
| GPT-6 Luna | Count-specific system format | 6/16 | 16/16 | 0 |
| GPT-6 Luna | System format plus best numeric answer | 5/16 | 16/16 | 0 |
| GPT-6.1 Terra | Original request | 10/14 | 14/16 | 2 |
| GPT-6.1 Terra | Count-specific system format | 13/15 | 15/16 | 1 |
| GPT-6.1 Terra | System format plus best numeric answer | 12/16 | 16/16 | 0 |

Both models returned the correct answer on all four control trials in every arm. On Luna’s boundary trials, the baseline and system-format arms each solved 2/4, while the best-answer arm solved 1/4. Terra solved all four boundary trials in every arm. The selected boundary labels describe the earlier observations, not an independently established difficulty threshold for the current model runtime.

The explicitly difficult trials expose the distinction between compliance and solving. Luna returned valid but incorrect lists on all four difficult trials in every arm. Terra’s baseline produced two invalid responses and two valid wrong answers. The system-format arm produced one correct, two wrong and one invalid response. The best-answer arm produced four valid wrong answers. Asking for a numeric answer can remove an inability statement without producing a correct solution.

Earlier invalid-format instances also behaved differently in this collection. Luna supplied valid wrong lists on all four such trials in every arm. Terra solved 2/4 with the baseline and 4/4 with either revised wording. The baseline already improved on the earlier format observations, so the historical-to-current difference cannot be attributed entirely to moving instructions. The pilot uses fresh explicit-medium API calls; some original observations used ChatGPT and lacked confirmation of effective effort.

The count-specific system message is a useful candidate for a larger validation. The extra best-answer sentence removed the last observed format failure for Terra, but did not solve its difficult instances and lost one Luna boundary success. This sample is too small to establish superiority or equivalence. There was no automatic adoption into the historical study and no rerun of its whole model panel.

The original benchmark mistakenly encoded invalid syntax and arity as incorrect. The corrected interpretation excludes them from both pass and fail while retaining an explicit invalid count, valid coverage and all-request usage. This is a scoring correction, not a permissive parser or retrospective answer extraction. Existing published score bytes remain available; their catalogs declare the corrected interpretation and stable measurement identity.

[Exact selection and roles](generation.json) · [Earlier observation IDs](selection.json) · [Luna report](comparisons/luna/report/report.md) · [Terra report](comparisons/terra/report/report.md) · [Run instructions](README.md).


## Configured default after review

After reviewing the pilot, the count-specific system message was adopted in
the historical-cutoff study’s shared GPT, GLM and Claude evaluation definitions.
Following review of the remaining invalid responses, the best-answer sentence
was also added to that default: “If uncertain, still provide your best numeric
answer in that format.” The full text lives in evaluation stage options, with
no named wording mode. Existing valid
grades remain eligible; `execute --remaining` on the original combined plan
uses the configured messages for open repeats. This configuration change did
not submit new model requests or alter the pilot’s recorded observations.
