"""Constitutional applicability, by fixed rules.

The question answered is narrow: for a described dispute, is a given Article *relevant*,
*indirectly relevant*, or *not applicable*, and why. The rules encode structure every Indian
lawyer starts from, each tied to the text of an Article in the corpus:

- Fundamental rights in Part III bind "the State" (Articles 13 and 14 speak of the State and of
  laws). A dispute between private persons about a contract, a tenancy or a sale is decided by
  the contract and the statutes, not by Articles 14, 19 or 21.
- Articles 32 and 226 give remedies in the constitutional courts; Articles 136, 137 and 142 are
  powers of the Supreme Court; Article 227 is the High Court's superintendence. None of them is
  a power this system has, and none is a ground of claim between private parties.
- Article 141 is different in kind: it is why Supreme Court decisions bind, so it is relevant to
  every dispute as the rule of precedent.
- Article 39A is a Directive Principle (equal justice, free legal aid): not enforceable as a
  claim, relevant as a pointer to legal aid.
- Article 300A protects property against deprivation without authority of law: relevant where a
  public authority has taken or withheld property.

This is triage, not constitutional adjudication. Whether a body is "the State", and horizontal
application of rights, are contested questions: where the description suggests them, the result
is `indirectly_relevant` with `requires_review`.
"""
import re
from dataclasses import asdict, dataclass

STATE_ACTOR = re.compile(
    r"\b(government|govt\.?|state of [A-Z]\w+|union of india|municipal(ity| corporation)?|panchayat|collector|tahsildar|"
    r"development authority|housing board|electricity board|public sector|psu|statutory (body|authority|corporation)|"
    r"department of|ministry|railway|police|registrar|corporation of (chennai|madras)|tneb|tangedco|nationalised bank|"
    r"university|public authority|licensing authority|commissioner)\b", re.IGNORECASE)
PUBLIC_LAW_REMEDY = re.compile(r"\b(writ|mandamus|certiorari|quash\w*|ultra vires|unconstitutional|arbitrary state action|"
                               r"violation of (article|fundamental right)|public interest)\b", re.IGNORECASE)
PROPERTY_TAKING = re.compile(r"\b(acquisition|acquired|requisition|demolish|demolition|seal(ed|ing)|confiscat|evicted by the (corporation|"
                             r"authority|government)|without (notice|compensation)|resumption of land)\b", re.IGNORECASE)
SPEECH_TRADE = re.compile(r"\b(licen[cs]e (cancel|refus|revok)|ban(ned)? on|prohibit(ed|ion) (from|on) (trade|business|publication)|"
                          r"closure order|blacklist(ed|ing)?)\b", re.IGNORECASE)
LIFE_LIBERTY = re.compile(r"\b(custod|detain|detention|medical negligence in a government hospital|livelihood|shelter|"
                          r"right to life|personal liberty)\b", re.IGNORECASE)
LEGAL_AID = re.compile(r"\b(cannot afford|can't afford|no money for a lawyer|legal aid|poor|below poverty)\b", re.IGNORECASE)


@dataclass
class ArticleView:
    article: str
    relevance: str            # relevant | indirectly_relevant | not_applicable
    why: str
    requires_review: bool = False

    def dict(self) -> dict:
        return asdict(self)


def assess(description: str, category: str | None = None) -> dict:
    text = re.sub(r"\s+", " ", description)
    state = bool(STATE_ACTOR.search(text))
    public = bool(PUBLIC_LAW_REMEDY.search(text))
    nature = ("public_law" if state and public else "state_as_contracting_party" if state else "private_civil")
    private_reason = ("Both sides are private persons. Part III of the Constitution restrains the State and its laws; this "
                      "dispute is decided by the contract and the statutes that govern it.")
    views = []

    def add(article, relevance, why, review=False):
        views.append(ArticleView(article, relevance, why, review))

    if state:
        add("14", "relevant" if public else "indirectly_relevant",
            "A State body is involved. State action must not be arbitrary or discriminatory; that can be raised in a writ court. "
            + ("" if public else "In a contractual claim against a State body the contract and statutes still decide the dispute; "
               "Article 14 bears only on how the body exercised a public power."), True)
        add("13", "indirectly_relevant" if public else "not_applicable",
            "Article 13 makes laws inconsistent with fundamental rights void; it matters only if a law or statutory rule is itself challenged.", public)
        add("19", "indirectly_relevant" if SPEECH_TRADE.search(text) else "not_applicable",
            "Relevant only where State action restricts a freedom in Article 19(1), such as carrying on a trade or business."
            if SPEECH_TRADE.search(text) else "Nothing described restricts an Article 19(1) freedom by State action.", bool(SPEECH_TRADE.search(text)))
        add("21", "indirectly_relevant" if LIFE_LIBERTY.search(text) else "not_applicable",
            "State action touching life, liberty or livelihood is described." if LIFE_LIBERTY.search(text)
            else "Nothing described is a deprivation of life or personal liberty by the State.", bool(LIFE_LIBERTY.search(text)))
        add("300A", "relevant" if PROPERTY_TAKING.search(text) else "not_applicable",
            "A public authority is said to have taken or withheld property; that needs the authority of law."
            if PROPERTY_TAKING.search(text) else "No deprivation of property by a public authority is described.", bool(PROPERTY_TAKING.search(text)))
        add("226", "relevant" if public else "indirectly_relevant",
            "A High Court may issue writs against a State body. It is a remedy in that court, discretionary, and usually refused "
            "where an ordinary civil or statutory remedy is adequate; this system cannot grant it.", True)
        add("32", "indirectly_relevant" if public else "not_applicable",
            "A remedy in the Supreme Court for enforcement of fundamental rights only; not a route for contractual claims.", public)
    else:
        for art in ("14", "19", "21"):
            add(art, "not_applicable", private_reason)
        add("13", "not_applicable", "No law is being challenged as inconsistent with fundamental rights.")
        add("300A", "not_applicable", "Article 300A protects against deprivation of property without authority of law by the State; "
                                      "a private party withholding money or property is a civil wrong, not a constitutional one.")
        add("226", "not_applicable", "Writ jurisdiction is not ordinarily available against a private person in a private dispute.")
        add("32", "not_applicable", "Article 32 enforces fundamental rights against the State.")
    add("227", "indirectly_relevant" if state or category in ("rental", "consumer") else "not_applicable",
        "The High Court's superintendence over courts and tribunals can matter after a tribunal or subordinate court has decided; "
        "it is not a first remedy and not a ground of claim.")
    add("136", "not_applicable", "A discretionary power of the Supreme Court to grant special leave to appeal; relevant only after other courts have decided.")
    add("137", "not_applicable", "The Supreme Court's power to review its own judgments.")
    add("142", "not_applicable", "A power of the Supreme Court alone to do complete justice in a matter before it. No other body, and not this system, has it.")
    add("141", "relevant", "The law declared by the Supreme Court binds all courts. This is why Supreme Court decisions in the corpus are "
                           "treated as binding, and only their ratio.")
    add("39A", "indirectly_relevant" if LEGAL_AID.search(text) else "not_applicable",
        "A Directive Principle: the State is to secure equal justice and free legal aid. It cannot be sued upon, but it is the basis "
        "of the Legal Services Authorities Act; a party who cannot afford a lawyer can approach the legal services authority."
        if LEGAL_AID.search(text) else "A Directive Principle about legal aid; nothing described calls for it.")
    return {"nature": nature, "state_actor_indicated": state, "public_law_remedy_indicated": public,
            "articles": [v.dict() for v in sorted(views, key=lambda v: (v.relevance != "relevant", v.relevance == "not_applicable", v.article))],
            "requires_review": any(v.requires_review for v in views),
            "note": "Triage by fixed rules from the description. Whether a body is 'the State' and whether a constitutional remedy "
                    "lies are questions for a lawyer. No constitutional Article is applied by this system to decide a private dispute."}
