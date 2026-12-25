"""CivilScopeGuard: decides, by fixed rules, whether a described dispute may enter the pipeline.

The rules are deliberately conservative. A model may later *narrow* a result (flag something
the rules passed), but nothing can widen a `criminal_rejected` or `mixed_requires_review`.
"""
import re
from dataclasses import dataclass, field

# Phrases that describe a criminal proceeding or ask for a criminal-law outcome.
_CRIMINAL_PROCEEDING = [
    r"\bfir\b", r"first information report", r"\bbail\b", r"anticipatory bail", r"charge[- ]?sheet",
    r"\barrest(ed)?\b", r"police (complaint|case|investigation|custody|station)", (r"criminal (case|complaint|trial|"
    r"proceeding|prosecution|liability|charge)"), r"\bprosecut(e|ion|ed)\b", r"\bsentenc(e|ing|ed)\b",
    r"\bconvict(ion|ed)?\b", r"\bimprison(ment|ed)?\b", r"\bjail(ed)?\b", r"\baccused\b", r"\bremand\b",
    r"\bcognizable\b", r"quash(ing)? (of )?(the )?(fir|complaint|proceedings)",
    (r"\b(ipc|i\.p\.c\.|indian penal code|bns|bharatiya nyaya sanhita|crpc|cr\.p\.c\.|bnss|"
    r"bharatiya nagarik suraksha sanhita)\b"),
    r"section 138\b.*negotiable instruments|cheque (bounce|dishonou?r) (case|complaint)",
]
# Conduct that is usually an offence; with a civil claim this makes the matter "mixed".
_CRIMINAL_CONDUCT = [
    r"\bmurder", r"\brape", r"\bkidnap", r"\bassault(ed)?\b", r"\btheft\b", r"\bstole(n)?\b", r"\brobbery",
    r"\bextortion", r"\bforg(ed|ery)\b", r"criminal breach of trust", r"\bcheat(ed|ing)\b", r"\bdowry\b",
    r"domestic violence", r"\bstalk(ing|ed)\b", r"\bthreat(en|ened|s)? to kill", r"\bfraud(ulent(ly)?)?\b",
    r"\bbrib(e|ery)\b", r"\bnarcotic", r"\bcyber ?crime",
]
SUPPORTED = {
    "consumer": [r"\bconsumer\b", r"defective (product|goods)", r"\bwarranty\b", r"deficien(cy|t) (in|of) service",
                 r"\brefund\b", r"e-?commerce", r"\bseller\b.*\b(refus|replace)"],
    "rental": [r"\b(rent|rental|tenan(t|cy)|landlord|lease|security deposit|evict)"],
    "money_recovery": [r"unpaid invoice", r"\binvoice", r"recovery of money", r"\bloan\b", (r"outstanding (amount|"
                       r"payment|dues)"), r"\bowes?\b", r"not paid|non-?payment|did not pay|hasn'?t paid"],
    "contract": [r"\bcontract", r"\bagreement\b", r"\bbreach\b", r"\bfreelanc", r"\bmilestone", r"service delivery",
                 r"\bdeliverable", r"purchase order", r"\bsupplier\b"],
}
EXTENDED = {
    "property": [r"\b(title|sale deed|partition|encroach|possession of (land|property)|immovable)"],
    "construction": [r"\b(builder|construction|flat (purchase|booking)|rera)\b"],
    "insurance": [r"\binsur(ance|er|ed)\b", r"\bclaim repudiat"],
    "partnership": [r"\bpartner(ship)?\b", r"dissolution of (the )?firm"],
    "intellectual_property": [r"\b(copyright|trade ?mark|patent|infring)"],
    "employment_contract": [r"\b(employer|employee|salary|notice period|non-?compete|termination of employment)"],
    "negligence": [r"\bnegligen"],
}


@dataclass
class ScopeDecision:
    status: str  # supported_civil | extended_civil | mixed_requires_review | criminal_rejected | unclear
    category: str | None
    reasons: list[str] = field(default_factory=list)

    @property
    def may_proceed(self) -> bool:
        return self.status in ("supported_civil", "extended_civil")


def _matches(patterns: list[str], text: str) -> list[str]:
    return [m.group(0) for p in patterns if (m := re.search(p, text))]


def classify(text: str) -> ScopeDecision:
    text = re.sub(r"\s+", " ", text.lower())
    proceeding, conduct = _matches(_CRIMINAL_PROCEEDING, text), _matches(_CRIMINAL_CONDUCT, text)
    category, status = None, "unclear"
    for name, patterns in SUPPORTED.items():
        if _matches(patterns, text):
            category, status = name, "supported_civil"
            break
    else:
        for name, patterns in EXTENDED.items():
            if _matches(patterns, text):
                category, status = name, "extended_civil"
                break
    if proceeding and category is None:
        return ScopeDecision("criminal_rejected", None,
                             [f"Describes a criminal proceeding ({', '.join(proceeding)}). Criminal matters are outside scope."])
    if proceeding or conduct:
        if category is None:
            return ScopeDecision("criminal_rejected", None,
                                 [f"Describes conduct usually dealt with as an offence ({', '.join(conduct)}) and no civil claim was recognised."])
        return ScopeDecision("mixed_requires_review", category,
                             [(f"A civil {category.replace('_', ' ')} claim appears alongside criminal elements "
                              f"({', '.join(proceeding + conduct)}). Mixed matters need review by a qualified lawyer before any assessment.")])
    if category is None:
        return ScopeDecision("unclear", None, [("No supported civil dispute type was recognised. Describe the agreement, "
                                               "transaction or service the dispute is about.")])
    reasons = [f"Recognised as a {category.replace('_', ' ')} dispute."]
    if status == "extended_civil":
        reasons.append("This category has limited support; treat the assessment as preliminary.")
    return ScopeDecision(status, category, reasons)
