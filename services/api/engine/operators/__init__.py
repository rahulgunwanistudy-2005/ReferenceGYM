"""The operator registry."""

from engine.operators.base import Edit, Mutation, Operator, OracleResult, Site, apply
from engine.operators.design import (
    CausalOverclaim,
    OmitCausalCaveat,
    OmitRandomization,
    OmitSampleSize,
)
from engine.operators.reporting import (
    AbstractResultsContradiction,
    NMismatch,
    PercentCountMismatch,
    SelectiveOutcome,
)
from engine.operators.statistics import GrimImpossibleMean, StatPMismatch

OPERATORS: dict[str, Operator] = {
    op.id: op
    for op in (
        StatPMismatch(),
        GrimImpossibleMean(),
        NMismatch(),
        PercentCountMismatch(),
        OmitRandomization(),
        OmitSampleSize(),
        OmitCausalCaveat(),
        SelectiveOutcome(),
        CausalOverclaim(),
        AbstractResultsContradiction(),
    )
}

__all__ = ["OPERATORS", "Edit", "Mutation", "Operator", "OracleResult", "Site", "apply"]
