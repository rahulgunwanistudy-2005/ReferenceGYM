"""Authored review comments used to train and test the local matcher.

These are synthetic: written by hand for this project, not collected from students. Each operator
has caught and partial phrasings. `{slots}` come from the flaw itself. The split is by phrasing, so
no test phrasing is ever seen in training.
"""

from engine.builder import Flaw

CAUGHT: dict[str, list[str]] = {
    "STAT_P_MISMATCH": [
        "The p-value for {test} looks wrong. Recomputing it gives p = {recomputed}, so this is not significant.",
        "{test} does not give {printed}. I get about {recomputed}.",
        "I recalculated this result and the reported p does not match the test statistic and degrees of freedom.",
        "The statistic and the p-value are inconsistent here: with this many degrees of freedom the p should be {recomputed}.",
        "This test statistic is too small for {printed}. It should not be reported as significant.",
        "Reported significance is an error. A value of {statistic} cannot produce {printed}.",
        "Please check this: {test} corresponds to a non-significant p of {recomputed}.",
        "The p value printed here is incorrect given the t or F value.",
        "statcheck would flag this one, the p does not follow from {test}",
        "How can {statistic} be significant with those degrees of freedom? The p-value should be larger than .05.",
    ],
    "GRIM_IMPOSSIBLE_MEAN": [
        "A mean of {mean} is impossible with n = {n} whole numbers.",
        "{mean} times {n} is {product}, which is not an integer, so this mean cannot be right.",
        "This mean fails the GRIM test for a sample of {n}.",
        "With {n} people giving integer answers you cannot get an average of {mean}.",
        "The reported average is not possible for this sample size; multiply it by n and you do not land on a whole number.",
        "Mean {mean} is inconsistent with n={n}. The closest possible values are {low} and {high}.",
        "I do not think {mean} can be a mean of {n} counts.",
        "The mean and the sample size contradict each other, since the data are whole numbers.",
    ],
    "N_MISMATCH": [
        "The abstract says {after_n} but the methods say {before_n}. Which is the real sample size?",
        "Sample size is inconsistent: {after_n} in the abstract, {before_n} elsewhere.",
        "The number of participants in the abstract does not match the number in the main text.",
        "N differs between abstract and results ({after_n} vs {before_n}).",
        "Where did the missing people go? The abstract reports {after_n} and the body reports {before_n}.",
        "The sample size given here contradicts the one reported later in the paper.",
        "Abstract n = {after_n}, body n = {before_n}. Please correct.",
        "How many people were in the study? The abstract and the Results disagree.",
        "Should this not be {before_n}? That is the number of participants in Methods.",
    ],
    "PERCENT_COUNT_MISMATCH": [
        "{count} out of {total} is {actual}%, not {printed}%.",
        "The percentage does not match the count here.",
        "{printed}% is wrong: {count}/{total} = {actual}%.",
        "The arithmetic is off, {count} of {total} people is not {printed} percent.",
        "This proportion cannot be right given the number reported next to it.",
        "Check the percentages. {count} divided by the sample does not give {printed}%.",
        "Count and percent are inconsistent in this sentence.",
        "{printed}% of the sample would be a different number than {count}.",
    ],
    "OMIT_RANDOMIZATION": [
        "The paper says it is randomised but never explains how participants were allocated.",
        "There is no description of the randomization procedure, allocation concealment or blinding.",
        "How was the random sequence generated? Methods does not say.",
        "The authors do not report who was blinded or how assignment was concealed.",
        "It is called an RCT yet the methods give no information about random assignment.",
        "Missing: method of randomization. Without it I cannot judge selection bias.",
        "Randomisation is never described. Was allocation concealed?",
        "No mention of how people were assigned to the groups, even though the title says randomized.",
    ],
    "OMIT_SAMPLE_SIZE": [
        "There is no sample size calculation or power analysis.",
        "The authors never justify the sample size.",
        "Why this many participants? No power analysis is reported.",
        "Methods does not say how the sample size was determined.",
        "Was the study powered to detect this effect? A sample size justification is missing.",
        "No a priori power calculation is given, so null results are hard to read.",
        "The rationale for the number of participants is absent.",
        "I could not find any justification of how many people were recruited, or of statistical power.",
    ],
    "OMIT_CAUSAL_CAVEAT": [
        "The limitations do not mention that a cross-sectional design cannot show causation.",
        "The authors fail to acknowledge that causality cannot be inferred from this design.",
        "Missing limitation: the data are cross-sectional so the direction of the effect is unknown.",
        "Nowhere does the discussion admit that this design does not allow causal conclusions.",
        "The limitations section omits the biggest problem, that everything was measured at one time.",
        "The paper should acknowledge that temporal order cannot be established with a cross-sectional survey.",
        "No caveat about cause and effect is given in the limitations.",
    ],
    "SELECTIVE_OUTCOME": [
        "Methods lists {outcome} as an outcome but the results never report it.",
        "What happened to {outcome}? It was measured but is missing from Results.",
        "{outcome} is promised in the methods and never reported, which looks like selective reporting.",
        "Results for {outcome} are absent.",
        "One of the pre-specified outcomes ({outcome}) is not reported anywhere in the results.",
        "The authors do not report {outcome}. Please add this outcome.",
        "Selective outcome reporting: no result is given for {outcome}.",
    ],
    "CAUSAL_OVERCLAIM": [
        "This is a causal claim but the study is cross-sectional, so it cannot be supported.",
        "The authors say “{phrase}” but the data are only correlational.",
        "Overclaim: an association is described as a causal effect.",
        "You cannot conclude causation from an observational design like this one.",
        "The word choice implies cause and effect. The design only supports an association.",
        "Causal language is not justified here because nothing was manipulated.",
        "“{phrase}” overstates the finding, since correlation is not causation.",
        "This conclusion is too strong, a cross-sectional survey does not show that one causes the other.",
    ],
    "ABSTRACT_RESULTS_CONTRADICTION": [
        "The abstract says {after_word} but the results show the opposite direction.",
        "The direction of this effect contradicts the Results, where it is {before_word}.",
        "The abstract reverses the finding reported in the body.",
        "Abstract and results disagree: {after_word} here, {before_word} there.",
        "Should this be {before_word}? The results section reports the opposite.",
        "The claim in the abstract is inconsistent with the results, the direction is flipped.",
        "This sentence contradicts the discussion, which says {before_word}.",
    ],
}  # fmt: skip

PARTIAL: dict[str, list[str]] = {
    "STAT_P_MISMATCH": [
        "I am not sure about this p-value.", "Can the authors double-check the statistics in this sentence?",
        "Something looks off with {test}.", "Is this result really significant?",
        "The statistical reporting here needs another look.",
    ],
    "GRIM_IMPOSSIBLE_MEAN": [
        "This mean looks strange.", "Please double-check the mean reported here.",
        "Is {mean} correct?", "The average seems odd to me.",
    ],
    "N_MISMATCH": [
        "Is {after_n} the right sample size?", "The number of participants is confusing.",
        "I am not sure how many participants there were.", "Please clarify the sample size.",
    ],
    "PERCENT_COUNT_MISMATCH": [
        "Please check the numbers here.", "Is {printed}% correct?",
        "The figures in this sentence look odd.", "I am not sure about this percentage.",
    ],
    "OMIT_RANDOMIZATION": [
        "More detail on the groups would help.", "How were the groups formed?",
        "I wonder about bias in the way the groups were set up.", "The trial methods are thin.",
    ],
    "OMIT_SAMPLE_SIZE": [
        "The sample seems small.", "Is this sample large enough?",
        "I wonder whether the sample size is adequate.",
    ],
    "OMIT_CAUSAL_CAVEAT": [
        "The limitations section is thin.", "More limitations should be discussed.",
        "The authors could say more about the design's limitations.",
    ],
    "SELECTIVE_OUTCOME": [
        "Are all the outcomes reported?", "The results section seems incomplete.",
        "Some of the measures from Methods seem to get little attention in the results.",
    ],
    "CAUSAL_OVERCLAIM": [
        "The wording here is a bit strong.", "This conclusion seems strong.",
        "I would tone this sentence down.",
    ],
    "ABSTRACT_RESULTS_CONTRADICTION": [
        "Is this what the results show?", "I am not sure this sentence of the abstract is right.",
        "Please check the abstract against the paper.",
    ],
}  # fmt: skip

UNRELATED = [
    "The writing is clear and the paper is well organised.",
    "There is a typo in this paragraph.",
    "Please define this abbreviation the first time it is used.",
    "The introduction should cite more recent work.",
    "A figure would help readers here.",
    "I enjoyed reading this paper and find the topic important.",
    "The discussion could be shorter.",
    "It is not clear why this scale was chosen over others.",
    "The sample comes from one site, so it may not generalise.",
    "Self-report measures can be biased by social desirability.",
    "The reference list is not formatted consistently.",
    "Good description of the ethics approval.",
    "The authors should share their data and code.",
    "The recruitment period is not stated.",
    "I would like to know the response rate.",
    "This paragraph repeats what was said above.",
    "The theoretical framework is not well developed.",
    "Non-response bias is not discussed.",
    "Multiple comparisons were made without correction.",
    "The scale's reliability is not reported for this sample.",
    "Confounders such as income were not adjusted for.",
    "The statistical methods are appropriate and well described.",
    "The sample size is impressive.",
    "The randomisation was clearly described and is a strength.",
]


class _Slots(dict[str, object]):
    def __missing__(self, key: str) -> str:
        return key


def fill(template: str, flaw: Flaw) -> str:
    return template.format_map(_Slots(flaw.slots))
