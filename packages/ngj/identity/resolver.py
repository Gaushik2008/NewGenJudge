"""Party Identity Resolver.

A deterministic, provenance-bearing model of *who is who* in a dispute.

Why it exists (stage-1 case F14 and the W13 audit):

* A shop's trading name on an invoice does **not**, by itself, prove who owns the shop.
  The old rule nevertheless expected a document to name the respondent's legal name, so a
  case in which nobody disputed who sold a phone was blocked because "Party B" was not
  tied to "Pink City Mobiles".
* At the other extreme, a representative's own receipt was treated as proof that he had
  authority (W13).  Identity and authority are separate questions: this module resolves
  identity and relationships; :mod:`ngj.authority.engine` decides authority.

Method (all deterministic, every conclusion carries a source passage):

1. Extract named persons and organisations and the relationships the documents state
   (proprietor, partner, director, employee/agent, guarantor, signer, addressee).
2. Read the two contract roles off the operative document (seller/buyer, owner/tenant,
   lender/borrower) and work out which role Party A occupies from its own statement.
   The respondent is then the counterparty, **unless** the respondent's own statement
   shows it is only a disclosed representative, a guarantor, or the identity is genuinely
   conflicting (C6).
3. Distinguish express admission, conduct admission (a party's own documents/words perform
   the contract), pleading admission (merits defence without an identity denial), silence
   and a mere unchallenged allegation.  Never merge two names without evidence.

A trading name establishes the trading entity as the named counterparty; its legal owner
is a separate relationship that is left provisional when unsupported.
"""
from __future__ import annotations

import re
from typing import Any, Literal

from pydantic import BaseModel, Field

from ngj.evidence_refs.resolver import ReferenceResolver, SourceDoc, build_record

Status = Literal["established", "admitted", "disputed", "unknown"]

# --------------------------------------------------------------------------- cues
LEGAL_SUFFIX_RE = re.compile(
    r"\b(?:Pvt\.?\s*Ltd\.?|Private Limited|Limited|\bLtd\.?\b|LLP|LLC|Inc\.?|Incorporated|Corporation|Corp\.?|Company|Co\.)\b", re.IGNORECASE)
ORG_WORD_RE = re.compile(
    r"\b(?:pvt|limited|ltd|llp|llc|inc|corporation|corp|company|co|firm|enterprises?|traders?|trading|textiles?|mills?|"
    r"garments?|mobiles?|ceramics|plywoods?|foundries|logistics|printers?|caterers?|shop|store|centre|center|agency|"
    r"works|industries|clinic|hospital|club|society|bank|academy|studios|solutions|services|motors|tractors|house)\b", re.IGNORECASE)
PERSON_TITLE_RE = re.compile(r"\b(?:Mr|Mrs|Ms|Miss|Shri|Smt|Kumari|Dr)\.?\s+([A-Z][A-Za-z]{1,}(?:\s+[A-Z]\.?)?(?:\s+[A-Z][A-Za-z]+){0,2})")
LEAVER_RE = re.compile(r"([A-Z][A-Za-z]+(?:\s+[A-Z]\.?)?(?:\s+[A-Z][A-Za-z]+){0,2})\s+(?:has|have|had)?\s*(?:left|quit|stopped|is no longer|was no longer)", re.IGNORECASE)
I_NAME_RE = re.compile(r"\bI\s*,\s*([A-Z][A-Za-z .]{2,60}?)\s*,")
BUYER_FIELD_RE = re.compile(r"\b(?:Buyer|Customer|Consignee|Purchaser|Tenant|Lessee|Borrower|Client)\s*:\s*([^\n.;]{2,90})", re.IGNORECASE)
SELLER_FIELD_RE = re.compile(r"\b(?:Seller|Supplier|Vendor|Landlord|Owner|Lessor|Lender|Proprietor)\s*:\s*([^\n.;]{2,90})", re.IGNORECASE)
BILLED_TO_RE = re.compile(r"\b(?:Billed to|Bill to|Invoice to)\s*:?\s*([^\n.;]{2,90})", re.IGNORECASE)
TO_PARTY_RE = re.compile(r"\b(?:invoice|bill|statement)\s+[^.\n]{0,40}?\bto\s+([A-Z][^\n.;]{2,80})", re.IGNORECASE)
FROM_SENDER_RE = re.compile(r"\bfrom\s+([A-Z0-9][^.\n:]{1,80}?)\s*(?:to all|to the|to each|to [A-Z]|,|\.|$)", re.IGNORECASE)
HEADER_FROM_TO_RE = re.compile(r"\bfrom\s+([A-Z0-9][^.\n:]{1,90}?)\s+to\s+([A-Z0-9][^.\n:]{1,90}?)\s*[:,\n]")
ON_BEHALF_RE = re.compile(r"\bon behalf of\s+([A-Z][A-Za-z0-9 &.\-]{2,80})", re.IGNORECASE)
FOR_ORG_RE = re.compile(r"\bfor\s+(?:and on behalf of\s+)?([A-Z][A-Za-z0-9 &.\-]{2,80}?)(?:[.\n]|$)")
EMPLOYED_BY_RE = re.compile(r"(?:my|our|the)\s+(?:employer|company|firm|principal|client)\s*,?\s*([A-Z][A-Za-z0-9 &.\-]{2,70})", re.IGNORECASE)
AS_ROLE_OF_RE = re.compile(r"\bas\s+(?:a\s+|the\s+)?(director|partner|proprietor|manager|employee|agent|officer|stores officer)\s+of\s+([A-Z][A-Za-z0-9 &.\-]{2,70})", re.IGNORECASE)
LEFT_SERVICE_RE = re.compile(r"[^.\n]*(?:has|have|had)?\s*(?:left|quit|stopped working for|no longer (?:with|our agent|authorised|authorized))[^.\n]*\.", re.IGNORECASE)
AUTHORISED_RE = re.compile(r"\b([A-Z][A-Za-z .]{2,50}?)\s+is\s+(?:hereby\s+)?(?:authorised|authorized)\s+to\b", re.IGNORECASE)
GUARANTEE_RE = re.compile(r"\bpersonally\s+guarantee\b|\bdeed of guarantee\b", re.IGNORECASE)
GUARANTEED_DEBTOR_RE = re.compile(r"\bdue from\s+([A-Z][A-Za-z0-9 &.\-]{2,80})", re.IGNORECASE)
TRADING_AS_RE = re.compile(r"\b(?:trading as|doing business as|d/b/a|carrying on business as)\s+([A-Z][A-Za-z0-9 &.\-]{2,70})", re.IGNORECASE)
BETWEEN_RE = re.compile(r"\bbetween\s+(.{2,120}?)\s+and\s+(.{2,120}?)\s*[,(\n]", re.IGNORECASE | re.DOTALL)
PAREN_ROLE_RE = re.compile(r"([A-Z][A-Za-z0-9 &.\-]{1,70}?)\s*\(\s*(?:the\s+)?(Owner|Landlord|Tenant|Lessee|Seller|Supplier|Buyer|Purchaser|Customer|Borrower|Lender|Director|Partner|Proprietor)\s*\)", re.IGNORECASE)

IDENTITY_DENIAL_RE = re.compile(
    r"\b(?:never dealt|not dealt|no dealing|not me\b|not mine\b|not our (?:company|firm|shop|store|business)|"
    r"someone else|another (?:person|company|firm|party)|not (?:the )?(?:buyer|seller|owner|tenant|borrower)|"
    r"no authority|not authorised|not authorized|without authority|had no authority|"
    r"only (?:collected|signed|ordered|acted)|acted only for|"
    r"on behalf of (?:my|the) (?:employer|company|firm|principal)|"
    r"my employer|as (?:a |the )?(?:director|partner|proprietor|stores officer|employee|agent) of)\b", re.IGNORECASE)
MERITS_CUE_RE = re.compile(
    r"\b(?:defect|defective|repair|replacement|refund|reject|rejected|rejection|shade|quality|delivery|delivered|"
    r"payment|paid|unpaid|rent|deposit|arrears|damage|damaged|settlement|invoice|bill|goods|consignment|lot|lots|"
    r"tiles|phone|handset|warranty|clause|agreement|contract|order|supply|supplied|service|counter|wardrobe)\b", re.IGNORECASE)
WE_RE = re.compile(r"\b(?:we|our|us|ourselves)\b", re.IGNORECASE)

# Words that show a captured "name" is actually a sentence.
_NON_NAME_WORDS = {"is", "are", "was", "were", "has", "have", "had", "no", "not", "our", "your", "the", "a", "an",
                   "and", "or", "to", "of", "in", "on", "for", "that", "this", "it", "be", "been", "will", "would",
                   "from", "with", "as", "at", "by", "today", "yesterday", "he", "she", "they", "his", "her", "their"}

ROLE_LEXICON = {
    "buyer": ("buyer", "customer", "purchaser", "consumer", "bought", "ordered", "order", "paid the price", "goods"),
    "seller": ("seller", "supplier", "vendor", "sold", "supply", "delivered", "invoice", "price", "consignment", "mill", "trader", "goods"),
    "tenant": ("tenant", "lessee", "rent", "lease", "vacated", "house", "premises", "deposit"),
    "landlord": ("landlord", "owner", "lessor", "rent", "tenant", "premises", "deposit"),
    "borrower": ("borrower", "loan", "lent", "repaid", "interest"),
    "lender": ("lender", "loan", "lent", "advanced", "interest"),
}
# Which contract role each claimant role sues as, and the counter-role of the respondent.
COUNTER_ROLE = {"buyer": "seller", "tenant": "landlord", "borrower": "lender",
                "seller": "buyer", "landlord": "tenant", "lender": "borrower"}


class Provenance(BaseModel):
    source: str = Field(description="stable document ordinal / legacy ref / 'statement A'")
    span_id: str = ""
    quote: str
    note: str = ""


class Entity(BaseModel):
    id: str
    kind: Literal["natural_person", "company", "partnership", "trading_name", "legal_name", "unknown"] = "unknown"
    name: str
    aliases: list[str] = Field(default_factory=list)
    provisional: bool = True
    provenance: list[Provenance] = Field(default_factory=list)


class Relationship(BaseModel):
    id: str
    kind: Literal[
        "contracting_party", "trading_as", "proprietor_of", "partner_in", "director_of",
        "employee_or_agent_of", "representative_of", "guarantor_of", "principal_of",
        "addressee_of", "signer_of", "unknown",
    ]
    from_entity: str
    to_entity: str
    status: Status = "unknown"
    admission: Literal["", "express", "conduct", "pleading", "silence", "unchallenged_allegation", "document"] = ""
    provisional: bool = True
    provenance: list[Provenance] = Field(default_factory=list)
    note: str = ""


class PartyBinding(BaseModel):
    side: Literal["A", "B"]
    entity_id: str | None = None
    display_name: str = ""
    role: str = ""
    confidence: Literal["established", "admitted", "provisional", "unknown"] = "unknown"
    basis: str = ""
    provenance: list[Provenance] = Field(default_factory=list)


class CapacityPosture(BaseModel):
    side: Literal["A", "B"]
    bound_as: Literal[
        "own_capacity", "personal_guarantor", "disclosed_representative", "contracting_entity",
        "not_bound_shown", "ambiguous", "unknown",
    ] = "unknown"
    capacity_in_issue: bool = True
    identity_denial: bool = False
    admission_kind: str = ""
    summary: str = ""
    review_flags: list[str] = Field(default_factory=list)


class IdentityResolution(BaseModel):
    entities: list[Entity]
    relationships: list[Relationship]
    bindings: list[PartyBinding]
    posture: dict[str, CapacityPosture]
    contract_parties: dict[str, str] = Field(default_factory=dict, description="role -> entity id")
    seeds: dict[str, dict[str, Any]] = Field(default_factory=dict)
    review_flags: list[str] = Field(default_factory=list)
    provisional_assumptions: list[str] = Field(default_factory=list)

    def binding(self, side: str) -> PartyBinding | None:
        return next((b for b in self.bindings if b.side == side), None)


# --------------------------------------------------------------------------- name helpers
def core_name(raw: str) -> str:
    s = re.sub(r"\([^)]*\)", " ", raw)
    s = re.split(r"[,;]", s)[0]
    s = re.sub(r"\b(?:Mr|Mrs|Ms|Miss|Shri|Smt|Dr)\.?\s*", " ", s, flags=re.IGNORECASE)
    s = LEGAL_SUFFIX_RE.sub(" ", s)
    s = re.sub(r"[^A-Za-z0-9 &.\-]", " ", s)
    s = re.sub(r"^\s*(?:and|the|of|to)\s+", " ", s, flags=re.IGNORECASE)
    return re.sub(r"\s+", " ", s).strip(" .-&")


def is_org_name(name: str) -> bool:
    return bool(LEGAL_SUFFIX_RE.search(name)) or bool(ORG_WORD_RE.search(name))


def looks_like_name(candidate: str) -> bool:
    """Reject a greedy field capture that is actually a sentence."""
    c = candidate.strip(" .,:;-")
    if not (2 <= len(c) <= 70):
        return False
    words = re.findall(r"[A-Za-z]+", c)
    if not words:
        return False
    low = {w.lower() for w in words}
    if len(low & _NON_NAME_WORDS) >= 2:
        return False
    # a real name/org is mostly capitalised, or is an all-caps org token
    cap = sum(1 for w in words if w[:1].isupper())
    return cap >= max(1, len(words) - 1) or is_org_name(c)


def name_tokens(name: str) -> set[str]:
    stop = {"the", "of", "and", "co", "company", "pvt", "ltd", "limited", "private", "firm", "m", "s", "ms"}
    return {t for t in re.findall(r"[a-z0-9]+", name.lower()) if t not in stop and len(t) > 1}


class _Graph:
    def __init__(self, index: ReferenceResolver):
        self.index = index
        self.entities: list[Entity] = []
        self.rels: list[Relationship] = []
        self._by_key: dict[str, Entity] = {}
        self._rel_n = 0
        self._ent_n = 0

    def prov(self, doc: SourceDoc | None, quote: str, note: str = "") -> Provenance:
        span_id = ""
        source = doc.ordinal if doc else ""
        if doc is not None and quote:
            hits = self.index.find(quote, doc.ordinal)
            if hits:
                span_id = hits[0].span_id
        return Provenance(source=source, span_id=span_id, quote=" ".join(quote.split())[:400], note=note)

    def entity(self, name: str, kind: str = "unknown", doc: SourceDoc | None = None, quote: str = "") -> Entity | None:
        if not name or not name.strip():
            return None
        core = core_name(name)
        if len(core) < 2:
            return None
        key = core.lower()
        if key in self._by_key:
            e = self._by_key[key]
            clean = name.strip()[:120]
            if clean and clean != e.name and clean not in e.aliases:
                e.aliases.append(clean)
            if kind != "unknown" and e.kind == "unknown":
                e.kind = kind  # type: ignore[assignment]
            if doc is not None and quote and not any(p.quote[:60] == quote[:60] for p in e.provenance):
                e.provenance.append(self.prov(doc, quote or name))
            return e
        self._ent_n += 1
        if kind == "unknown":
            kind2 = "company" if is_org_name(core) else "natural_person"
        else:
            kind2 = kind
        e = Entity(id=f"E{self._ent_n}", kind=kind2, name=core[:120],
                   aliases=[name.strip()[:120]] if name.strip() and name.strip() != core else [],
                   provenance=[self.prov(doc, quote or name)] if doc is not None else [])
        self.entities.append(e)
        self._by_key[key] = e
        return e

    def find(self, text: str) -> Entity | None:
        if not text:
            return None
        low = text.lower()
        best: tuple[int, Entity] | None = None
        for e in self.entities:
            for nm in [e.name, *e.aliases]:
                cn = core_name(nm)
                if len(cn) >= 3 and cn.lower() in low and (best is None or len(cn) > best[0]):
                    best = (len(cn), e)
        return best[1] if best else None

    def rel(self, kind: str, a: Entity | None, b: Entity | None, status: Status = "established",
            admission: str = "document", doc: SourceDoc | None = None, quote: str = "", note: str = "",
            provisional: bool = True) -> Relationship | None:
        if a is None or b is None:
            return None
        self._rel_n += 1
        r = Relationship(id=f"R{self._rel_n}", kind=kind, from_entity=a.id, to_entity=b.id, status=status,  # type: ignore[arg-type]
                         admission=admission, provisional=provisional,
                         provenance=[self.prov(doc, quote)] if doc is not None and quote else [], note=note)
        self.rels.append(r)
        return r


# --------------------------------------------------------------------------- extraction
def _extract_graph(g: _Graph) -> None:
    for d in g.index.docs:
        if d.kind == "statement":
            continue
        if d.author and looks_like_name(d.author):
            g.entity(d.author, "company" if is_org_name(d.author) else "natural_person", d, d.author)
        if d.addressee and looks_like_name(d.addressee):
            g.entity(d.addressee, "company" if is_org_name(d.addressee) else "natural_person", d, d.addressee)
        for s in d.signers:
            if not looks_like_name(s["name"]):
                continue
            e = g.entity(s["name"], "natural_person", d, f"Signed: {s['name']} {s.get('role','')}".strip())
            org = None
            if s.get("org_hint"):
                org = g.find(s["org_hint"]) or g.entity(s["org_hint"], "company", d, f"for {s['org_hint']}")
            if org is None and d.author:
                org = g.find(d.author)
            if org is not None and e is not None:
                role = (s.get("role") or "").lower()
                kind = ("proprietor_of" if "proprietor" in role else "partner_in" if "partner" in role
                        else "director_of" if "director" in role else "employee_or_agent_of")
                g.rel(kind, e, org, doc=d, quote=f"Signed: {s['name']}, {s.get('role','')}".strip())
        text = d.text
        for rx in (BUYER_FIELD_RE, SELLER_FIELD_RE, BILLED_TO_RE):
            for m in rx.finditer(text):
                cand = m.group(1).strip()
                if looks_like_name(cand):
                    g.entity(cand, "company" if is_org_name(cand) else "natural_person", d, m.group(0))
        for m in PAREN_ROLE_RE.finditer(text):
            if looks_like_name(m.group(1)):
                g.entity(m.group(1), "company" if is_org_name(m.group(1)) else "natural_person", d, m.group(0))
        m = BETWEEN_RE.search(text)
        if m:
            for grp in (m.group(1), m.group(2)):
                nm = re.sub(r"\([^)]*\)", " ", grp).strip(" .,\n")
                if looks_like_name(nm):
                    g.entity(nm, "company" if is_org_name(nm) else "natural_person", d, m.group(0))
        for m in I_NAME_RE.finditer(text):
            if looks_like_name(m.group(1)):
                g.entity(m.group(1), "natural_person", d, m.group(0))
        for gm in GUARANTEE_RE.finditer(text):
            im = I_NAME_RE.search(text)
            dm = GUARANTEED_DEBTOR_RE.search(text)
            if im and looks_like_name(im.group(1)):
                guarantor = g.entity(im.group(1), "natural_person", d, text[im.start(): im.start() + 220])
                debtor = g.entity(dm.group(1), "company", d, dm.group(0)) if dm and looks_like_name(dm.group(1)) else None
                g.rel("guarantor_of", guarantor, debtor, doc=d, quote=text[im.start(): min(len(text), im.start() + 220)],
                      provisional=False)
        for am in AUTHORISED_RE.finditer(text):
            if looks_like_name(am.group(1)):
                person = g.entity(am.group(1), "natural_person", d, am.group(0))
                org = g.find(text[: am.start()]) or (g.find(d.author) if d.author else None)
                g.rel("employee_or_agent_of", person, org, doc=d, quote=am.group(0))
        for fm in list(ON_BEHALF_RE.finditer(text)) + list(FOR_ORG_RE.finditer(text)):
            if looks_like_name(fm.group(1)):
                org = g.entity(fm.group(1), "company" if is_org_name(fm.group(1)) else "unknown", d, fm.group(0))
                if d.signers:
                    se = g.entity(d.signers[-1]["name"], "natural_person", d, f"Signed: {d.signers[-1]['name']}")
                    g.rel("representative_of", se, org, doc=d, quote=fm.group(0))
        for tm in TRADING_AS_RE.finditer(text):
            if looks_like_name(tm.group(1)):
                trade = g.entity(tm.group(1), "trading_name", d, tm.group(0))
                owner = g.find(text[: tm.start()])
                g.rel("trading_as", owner, trade, doc=d, quote=tm.group(0))
        lm = LEFT_SERVICE_RE.search(text)
        if lm:
            org = g.find(d.author) if d.author else None
            if org is None:
                sm = FROM_SENDER_RE.search(text[:400])
                org = g.find(sm.group(1)) if sm else None
            # link only the person the notice says left, not every name (e.g. the customer "Dear Mr Sharma")
            for lm2 in LEAVER_RE.finditer(text):
                person = g.entity(lm2.group(1), "natural_person", d, lm2.group(0))
                g.rel("employee_or_agent_of", person, org, doc=d, quote=lm.group(0).strip(),
                      note="employment/agency stated to have ended")


# --------------------------------------------------------------------------- contract roles
def contract_parties(g: _Graph) -> tuple[dict[str, Entity], SourceDoc | None]:
    """Return role -> Entity for the strongest operative contract/invoice/lease and its doc."""
    best: tuple[int, SourceDoc] | None = None
    for d in g.index.docs:
        if d.kind == "statement":
            continue
        low = f"{d.title} {d.text[:600]}".lower()
        score = 0
        for key, w in (("lease agreement", 6), ("tenancy agreement", 6), ("lease", 5), ("agreement", 4),
                       ("purchase order", 4), ("contract", 4), ("invoice", 3), ("tax invoice", 3), ("deed of guarantee", 4),
                       ("guarantee", 2), ("job sheet", 2), ("delivery note", 1), ("challan", 1), ("receipt", 1)):
            if re.search(r"(?<![a-z])" + re.escape(key) + r"(?![a-z])", low):
                score += w
        if re.search(r"\bbetween\b", low):
            score += 3
        if score and (best is None or score > best[0]):
            best = (score, d)
    if best is None:
        return {}, None
    d = best[1]
    doc_kind = _doc_kind(d)
    parties: dict[str, Entity] = {}

    def put(role: str, raw: str) -> None:
        if raw and looks_like_name(raw):
            e = g.entity(raw, "company" if is_org_name(raw) else "natural_person", d, raw)
            if e and role not in parties:
                parties[role] = e

    # 1) precise parenthetical roles: "Mr X (Owner)", "Y Pvt Ltd (the Customer)"
    for m in PAREN_ROLE_RE.finditer(d.text):
        role = m.group(2).lower()
        mapped = {"owner": "landlord", "lessor": "landlord", "supplier": "seller", "purchaser": "buyer",
                  "customer": "buyer", "director": "director", "partner": "partner", "proprietor": "proprietor"}.get(role, role)
        put(mapped, m.group(1))
    # 2) labelled fields
    for rx, role in ((BUYER_FIELD_RE, "buyer"), (BILLED_TO_RE, "buyer"), (SELLER_FIELD_RE, "seller")):
        m = rx.search(d.text)
        if m:
            put(role, m.group(1))
    # 3) "between X and Y": create the entities; assign roles only from a parenthetical attached to each
    m = BETWEEN_RE.search(d.text)
    if m:
        for grp in (m.group(1), m.group(2)):
            nm = re.sub(r"\([^)]*\)", " ", grp).strip(" .,\n")
            if looks_like_name(nm):
                g.entity(nm, "company" if is_org_name(nm) else "natural_person", d, grp)
    # 4) header from/to, direction depending on the document kind
    head = d.text[:800]
    fm = HEADER_FROM_TO_RE.search(head)
    if fm:
        sender = g.find(fm.group(1)) or g.entity(fm.group(1), doc=d, quote=fm.group(0))
        receiver = g.find(fm.group(2)) or (g.entity(fm.group(2), doc=d, quote=fm.group(0)) if looks_like_name(fm.group(2)) else None)
        if sender and receiver:
            if doc_kind in ("invoice",):
                parties.setdefault("seller", sender)
                parties.setdefault("buyer", receiver)
            elif doc_kind == "purchase_order":
                parties.setdefault("buyer", sender)
                parties.setdefault("seller", receiver)
    # 5) invoice "of X" (issuer = seller) and invoice "to X" (buyer)
    m = re.search(r"\binvoice\s+(?:no\.?\s*[\w-]+\s+)?of\s+([A-Z0-9][^\n.,]{2,80})", head, re.IGNORECASE)
    if m and looks_like_name(m.group(1)):
        e = g.find(m.group(1)) or g.entity(m.group(1), doc=d, quote=m.group(0))
        if e:
            parties.setdefault("seller", e)
    m = TO_PARTY_RE.search(head)
    if m and looks_like_name(m.group(1)):
        e = g.find(m.group(1)) or g.entity(m.group(1), doc=d, quote=m.group(0))
        if e:
            parties.setdefault("buyer", e)
    # 6) role-aware author/addressee fallback (never force a role on a neutral email/notice)
    low = d.text[:500].lower()
    tenancy = bool(re.search(r"\b(?:tenant|tenancy|lease|rent|landlord|vacat)", low))
    if d.author and looks_like_name(d.author):
        e = g.find(d.author)
        if e:
            if doc_kind == "invoice":
                parties.setdefault("seller", e)
            elif doc_kind == "purchase_order":
                parties.setdefault("buyer", e)
            elif doc_kind == "lease" or tenancy:
                # the author of a lease is usually the owner/landlord; parentheticals above are authoritative
                parties.setdefault("landlord", e)
    if d.addressee and looks_like_name(d.addressee):
        e = g.find(d.addressee)
        if e:
            if doc_kind == "invoice":
                parties.setdefault("buyer", e)
            elif doc_kind == "purchase_order":
                parties.setdefault("seller", e)
            elif doc_kind == "lease" or tenancy:
                parties.setdefault("tenant", e)
    return parties, d


def _doc_kind(d: SourceDoc) -> str:
    blob = f"{d.title} {d.text[:260]}".lower()
    if re.search(r"\b(?:lease|tenancy|rent agreement)\b", blob):
        return "lease"
    if "guarantee" in blob:
        return "guarantee"
    if "purchase order" in blob:
        return "purchase_order"
    if re.search(r"\binvoice\b|\bbill\b", blob):
        return "invoice"
    if "notice" in blob:
        return "notice"
    if "receipt" in blob:
        return "receipt"
    if "delivery" in blob or "challan" in blob:
        return "delivery"
    if "job sheet" in blob:
        return "job_sheet"
    if "agreement" in blob or "contract" in blob:
        return "agreement"
    if "email" in blob or "message" in blob:
        return "message"
    return "other"


def detect_claimant_role(statements: dict[str, str], relief: dict[str, str], context: str,
                         parties: dict[str, Entity], g: _Graph) -> str:
    """What transaction role Party A sues in.

    Bare role nouns are unreliable ("the owner must return my deposit" makes the owner the
    *other* side), so this uses, in order: A's name matching a party, an explicit self
    description, then the claim/domain semantics (money direction + subject matter).
    """
    a = statements.get("A", "")
    relief_a = relief.get("A", "")
    # Domain may be read from the neutral case summary; the *direction* of the claim is read
    # from Party A's own statement and relief only, so a summary describing B's defence
    # ("the buyer rejected the goods") cannot flip which side A is.
    direction = f"{a} {relief_a}".lower()
    domain_blob = f"{context} {a}".lower()
    a_ent = _claimant_named_entity(statements, parties, g)
    if a_ent is not None:
        for role, e in parties.items():
            if e.id == a_ent.id and role not in ("director", "partner", "proprietor"):
                return role
    # explicit self role: "I am the tenant/owner", "as a buyer"
    m = re.search(r"\b(?:i am|i'm|as a|as the|we are the)\s+(?:a\s+|the\s+)?(tenant|landlord|owner|buyer|seller|purchaser|supplier|borrower|lender|customer)\b", direction)
    if m:
        return {"owner": "landlord", "purchaser": "buyer", "customer": "buyer", "supplier": "seller"}.get(m.group(1), m.group(1))
    tenancy = bool(re.search(r"\b(?:tenan|lease|rent|landlord|vacat|premises|house)\b", domain_blob))
    sale = bool(re.search(r"\b(?:goods|consignment|cloth|tiles?|phone|handset|invoice|delivery|delivered|defect|warranty|purchase order|lot)\b", domain_blob))
    loan = bool(re.search(r"\b(?:loan|lent|borrow|interest|repaid|principal)\b", domain_blob))
    refund_claim = bool(re.search(r"\b(?:refund|return (?:of|my|the)|back my|my deposit|the deposit|advance|booking amount|money back)\b", direction))
    price_claim = bool(re.search(r"\b(?:price|invoice|fee|dues?|outstanding|payment|paid|unpaid|balance|rent|arrears)\b", direction))
    buyer_complaint = bool(re.search(r"\b(?:reject|rejected|defect|defective|not delivered|never (?:came|supplied|delivered)|did not (?:deliver|supply|repair|replace))\b", direction))
    if tenancy:
        # a deposit/advance refund claim is the tenant's; a rent/arrears claim is the landlord's
        if re.search(r"\brent\b", direction) and re.search(r"\b(?:due|owe|pay|arrears|unpaid)\b", direction):
            return "landlord"
        return "tenant" if refund_claim or not price_claim else "landlord"
    if loan:
        return "borrower" if refund_claim else "lender"
    if sale:
        if refund_claim or buyer_complaint:
            return "buyer"
        if price_claim:
            return "seller"
        return "buyer" if refund_claim else "seller"
    # generic money claim: payer vs payee
    if refund_claim:
        return "buyer"
    if price_claim:
        return "seller"
    return ""


def _claimant_named_entity(statements: dict[str, str], parties: dict[str, Entity], g: _Graph) -> Entity | None:
    a = statements.get("A", "")
    # "I, Name" or a person title in A's own statement
    for rx in (I_NAME_RE, PERSON_TITLE_RE):
        m = rx.search(a)
        if m:
            e = g.find(m.group(1))
            if e:
                return e
    # a party name appearing in A's statement
    for e in parties.values():
        for nm in [e.name, *e.aliases]:
            if core_name(nm).lower() in a.lower():
                return e
    return None


# --------------------------------------------------------------------------- B self-description
def _b_self(statement: str, g: _Graph) -> dict[str, Any]:
    represented = ""
    m = AS_ROLE_OF_RE.search(statement)
    if m:
        represented = core_name(m.group(2))
    else:
        m = EMPLOYED_BY_RE.search(statement)
        if m:
            represented = core_name(m.group(1))
        else:
            m = re.search(r"\b(?:for|on behalf of)\s+([A-Z][A-Za-z0-9 &.\-]{2,70})", statement)
            if m and is_org_name(m.group(1)):
                represented = core_name(m.group(1))
    rep_ent = g.find(represented) if represented else None
    denial = bool(IDENTITY_DENIAL_RE.search(statement))
    # a representative self-disclosure is stronger than a generic denial keyword
    rep_disclosure = rep_ent is not None and bool(
        re.search(r"\b(?:my employer|as (?:a |the )?(?:director|partner|proprietor|officer|employee|agent)|on behalf of|for my|I (?:only )?(?:collected|signed|ordered|acted))\b", statement, re.IGNORECASE))
    return {"rep_org": rep_ent, "rep_disclosure": rep_disclosure, "denial": denial,
            "merits": bool(MERITS_CUE_RE.search(statement)), "uses_we": bool(WE_RE.search(statement)),
            "quote": statement[:400]}


def _guarantor(g: _Graph) -> Entity | None:
    for r in g.rels:
        if r.kind == "guarantor_of":
            return next((e for e in g.entities if e.id == r.from_entity), None)
    return None


def _notice(g: _Graph) -> tuple[SourceDoc | None, Entity | None, str]:
    for d in g.index.docs:
        if d.kind == "statement":
            continue
        low = d.text.lower()
        if ("no authority" in low or "not authorised" in low or "not authorized" in low or "no longer our agent" in low
                or ("left our service" in low) or ("stopped" in low and "agent" in low)):
            principal = g.find(d.author) if d.author else None
            if principal is None:
                m = FROM_SENDER_RE.search(d.text[:400])
                if m and looks_like_name(m.group(1)):
                    principal = g.find(m.group(1)) or g.entity(m.group(1), "company", d, m.group(0))
            q = next((x.group(0) for x in re.finditer(r"[^.\n]*(?:no authority|not authorised|not authorized|no longer our agent|left our service)[^.\n]*\.", d.text, re.IGNORECASE)), d.text[:300])
            return d, principal, " ".join(q.split())[:400]
    return None, None, ""


def _own_contract_doc(g: _Graph, ent: Entity) -> SourceDoc | None:
    """A document the entity itself issued/signed (not merely one addressed to it)."""
    for d in g.index.docs:
        if d.kind == "statement":
            continue
        if d.author and ent.name.lower() in d.author.lower():
            return d
        if any(s["name"] and ent.name.lower().split()[0] in s["name"].lower() for s in d.signers):
            return d
        # signature block naming the entity
        if re.search(r"(?im)^\s*(?:for and on behalf of|for)\s+" + re.escape(ent.name.split()[0]), d.text):
            return d
    return None


def _admission_passage(g: _Graph, ent: Entity | None, b_statement: str) -> tuple[str, str]:
    """Best respondent-side admission passage and its source."""
    if ent is not None:
        d = _own_contract_doc(g, ent)
        if d is not None:
            # prefer a sentence with first-person business words or an obligation
            for sent in d.spans:
                if WE_RE.search(sent.text) or re.search(r"\b(?:we will|we confirm|we offer|our policy|received|promise|agree)\b", sent.text, re.IGNORECASE):
                    return d.ordinal, sent.text
            return d.ordinal, d.text[:300]
    if b_statement and MERITS_CUE_RE.search(b_statement):
        return "statement B", b_statement[:300]
    return "", ""


# --------------------------------------------------------------------------- main
def resolve_identity(documents: Any, statements: dict[str, str] | None = None, *,
                     context: str = "", relief: dict[str, str] | None = None,
                     party_names: dict[str, str] | None = None,
                     index: ReferenceResolver | None = None) -> IdentityResolution:
    statements = statements or {}
    relief = relief or {}
    idx = index or build_record(documents, statements)
    g = _Graph(idx)
    _extract_graph(g)
    parties, contract_doc = contract_parties(g)
    a_role = detect_claimant_role(statements, relief, context, parties, g)
    bself = _b_self(statements.get("B", ""), g)
    guarantor = _guarantor(g)
    notice_doc, notice_principal, notice_quote = _notice(g)

    review: list[str] = []
    assumptions: list[str] = []
    seeds: dict[str, dict[str, Any]] = {}
    bindings: list[PartyBinding] = []
    posture: dict[str, CapacityPosture] = {}

    for side in ("A", "B"):
        nm = (party_names or {}).get(side)
        if nm:
            e = g.entity(nm, "company" if is_org_name(nm) else "natural_person")
            bindings.append(PartyBinding(side=side, entity_id=e.id if e else None, display_name=core_name(nm),
                                         confidence="established", basis="party record name supplied by the case"))

    # ---- claimant binding
    a_ent = _claimant_named_entity(statements, parties, g)
    if a_ent is None and a_role in parties:
        a_ent = parties[a_role]
    if not any(b.side == "A" for b in bindings):
        bindings.append(PartyBinding(side="A", entity_id=a_ent.id if a_ent else None,
                                     display_name=a_ent.name if a_ent else "", role=a_role or "claimant",
                                     confidence="admitted" if a_ent else "unknown",
                                     basis="claimant statement and contract role",
                                     provenance=a_ent.provenance[:2] if a_ent else []))
    posture["A"] = CapacityPosture(side="A", bound_as="own_capacity", capacity_in_issue=False,
                                   summary="Claimant recorded for the graph; the capacity gate concerns the respondent.")

    # ---- respondent decision list
    b_post = CapacityPosture(side="B")
    b_ent: Entity | None = None
    b_role = COUNTER_ROLE.get(a_role, "")
    counter = parties.get(b_role) if b_role else None
    if counter is None and len(parties) >= 2:
        # unknown claimant role: the non-claimant contract party
        a_id = a_ent.id if a_ent else None
        others = [e for r, e in parties.items() if e.id != a_id]
        counter = others[0] if len(others) == 1 else None

    # 1) personal guarantee
    if guarantor is not None:
        b_ent = guarantor
        b_post.bound_as = "personal_guarantor"
        b_post.capacity_in_issue = False
        b_post.admission_kind = "document"
        b_post.summary = "An admitted deed names the respondent as personal guarantor (Contract Act ss.126-128); the guarantee binds that person."
        seeds["P2"] = _seed("P2", "established", guarantor, g, "personally guarantee",
                            "admitted guarantee deed: personal undertaking")

    # 2) disclosed representative of a named principal the contract names
    elif bself["rep_disclosure"] and bself["rep_org"] is not None and _contract_names(g, bself["rep_org"]):
        principal = bself["rep_org"]
        actor = _actor_named(statements.get("B", ""), g) or _signer_of(g, principal)
        b_ent = actor
        b_post.bound_as = "disclosed_representative"
        b_post.capacity_in_issue = False
        b_post.identity_denial = True
        b_post.admission_kind = "pleading"
        b_post.summary = (f"The respondent states it acted only for {principal.name}, and admitted documents name {principal.name} "
                          "as the contracting party; no personal undertaking is shown (Contract Act s.230).")
        n1 = _seed("N1", "established", principal, g, principal.name,
                   "respondent acted only for a disclosed principal named in admitted documents")
        seeds["N1"] = n1
        seeds["P1"] = {"id": "P1", "status": "not_established", "extent": "none", "contradicted": True,
                       "source": n1["source"], "passage": n1["passage"],
                       "why": "the contracting party is the disclosed principal, not the respondent in its own name",
                       "deterministic": True, "basis": "identity resolver: disclosed representative (s.230)"}

    # 3) pre-dealing notice that the actor lacked authority: respondent is the principal giving notice
    elif notice_doc is not None:
        principal = notice_principal or counter or _principal_from_docs(g)
        b_ent = principal
        b_post.bound_as = "contracting_entity"
        b_post.capacity_in_issue = False
        b_post.identity_denial = True
        b_post.summary = ("An admitted notice told the claimant before the dealing that the actor lacked authority; the "
                          "authority engine applies Contract Act s.208 (notice to the third party) and s.237.")
        seeds["N2"] = {"id": "N2", "status": "established", "extent": "whole", "contradicted": False,
                       "source": notice_doc.ordinal, "passage": notice_quote,
                       "why": "admitted pre-dealing notice of the actor's lack of authority",
                       "deterministic": True, "basis": "identity/authority: notice (s.208)"}

    # 4) ordinary counterparty: the respondent is the contract party opposite the claimant
    elif counter is not None:
        b_ent = counter
        identity_denied = bself["denial"] and not _is_authority_denial_only(statements.get("B", ""))
        if identity_denied and _conflicting_identity(g, counter):
            b_post.bound_as = "ambiguous"
            b_post.capacity_in_issue = True
            b_post.identity_denial = True
            b_post.summary = "The respondent denies being the counterparty and the documents name conflicting parties; identity is unresolved."
            review.append("respondent identity disputed with conflicting documentary names")
        else:
            b_post.bound_as = "contracting_entity"
            b_post.capacity_in_issue = False
            b_post.identity_denial = bool(bself["denial"])
            b_post.admission_kind = "conduct" if (bself["uses_we"] or bself["merits"]) else "document"
            b_post.summary = (f"The operative document names {counter.name} as the counterparty in the role opposite the claimant; "
                              "the respondent's own words and defence are consistent with that role. The legal form of any trading "
                              "name and an owner's personal liability remain separate questions.")
            # seed P1 only from a document the counterparty itself issued/signed, or a signed contract
            own_doc = _own_contract_doc(g, counter) or (contract_doc if _doc_binds_party(contract_doc, counter) else None)
            if own_doc is not None:
                src, quote = _doc_party_passage(own_doc, counter)
                seeds["P1"] = {"id": "P1", "status": "established", "extent": "whole", "contradicted": False,
                               "source": src, "passage": quote,
                               "why": "an admitted document issued or signed by the respondent names it as the contracting party",
                               "deterministic": True, "basis": "identity resolver: own-name contract document"}
            src, quote = _admission_passage(g, counter, statements.get("B", ""))
            if quote:
                seeds["P4"] = {"id": "P4", "status": "established", "extent": "whole", "contradicted": False,
                               "source": src, "passage": quote,
                               "why": "the respondent's own statement or document treats the dealing as its own",
                               "deterministic": True, "basis": "party admission (conduct/pleading)"}
                seeds["P5"] = {**seeds["P4"], "id": "P5"}

    # 5) cannot fix identity
    else:
        b_post.bound_as = "ambiguous" if _conflicting_identity(g, None) else "unknown"
        b_post.capacity_in_issue = True
        b_post.summary = ("The record does not fix the respondent's identity or capacity: names conflict or the only support "
                          "is the parties' own statements. Left unresolved for human review.")
        review.append("respondent identity/capacity is ambiguous or unsupported; no identity seed was set")

    if b_ent is not None and not any(b.side == "B" for b in bindings):
        bindings.append(PartyBinding(side="B", entity_id=b_ent.id, display_name=b_ent.name,
                                      role=b_role or "respondent",
                                      confidence="admitted" if not b_post.capacity_in_issue else "provisional",
                                      basis=b_post.summary, provenance=b_ent.provenance[:3]))
    posture["B"] = b_post

    # trading-name caution: a business style without a legal suffix (Pvt Ltd/LLP/...) and without a
    # linked proprietor/partner/director identifies the trading entity, not the natural person who owns it.
    for e in g.entities:
        trading_style = e.kind == "trading_name" or (
            e.kind in ("company", "unknown") and bool(ORG_WORD_RE.search(e.name)) and not LEGAL_SUFFIX_RE.search(e.name))
        if not trading_style:
            continue
        owners = [r for r in g.rels if r.kind in ("proprietor_of", "partner_in", "director_of") and r.to_entity == e.id]
        if not owners:
            assumptions.append(f"'{e.name}' is a shop/trading name; its legal owner is not established by the name alone")
            review.append(f"legal owner behind trading name '{e.name}' not established")

    cp = {role: e.id for role, e in parties.items()}
    return IdentityResolution(entities=g.entities, relationships=g.rels, bindings=bindings, posture=posture,
                              contract_parties=cp, seeds=seeds, review_flags=review,
                              provisional_assumptions=assumptions)


# --------------------------------------------------------------------------- small helpers
def _contract_names(g: _Graph, org: Entity) -> bool:
    for d in g.index.docs:
        if d.kind == "statement":
            continue
        if org.name.lower() in d.text.lower() or any(len(a) > 4 and a.lower() in d.text.lower() for a in org.aliases):
            return True
    return False


def _actor_named(statement: str, g: _Graph) -> Entity | None:
    m = PERSON_TITLE_RE.search(statement) or I_NAME_RE.search(statement)
    return g.find(m.group(1)) if m else None


def _signer_of(g: _Graph, org: Entity) -> Entity | None:
    for r in g.rels:
        if r.to_entity == org.id and r.kind in ("employee_or_agent_of", "representative_of"):
            return next((e for e in g.entities if e.id == r.from_entity), None)
    return None


def _principal_from_docs(g: _Graph) -> Entity | None:
    for d in g.index.docs:
        if d.author and looks_like_name(d.author) and is_org_name(d.author):
            return g.find(d.author)
    return None


def _is_authority_denial_only(statement: str) -> bool:
    """'I never dealt; Hari's acts are his own' denies authority, not that the speaker is the principal."""
    low = statement.lower()
    return ("never dealt" in low or "not dealt" in low or "his business" in low or "her business" in low) and \
           not re.search(r"\b(?:i am not|not me|not mine|someone else|another (?:person|company|firm))\b", low)


def _conflicting_identity(g: _Graph, chosen: Entity | None) -> bool:
    buyers = set()
    for d in g.index.docs:
        if d.kind == "statement":
            continue
        for rx in (BUYER_FIELD_RE, BILLED_TO_RE):
            m = rx.search(d.text)
            if m and looks_like_name(m.group(1)):
                e = g.find(m.group(1))
                if e:
                    buyers.add(e.id)
    if chosen is not None and chosen.id in buyers:
        buyers.discard(chosen.id)
    return len(buyers) >= 1 and chosen is None or len(buyers) >= 2


def _doc_binds_party(d: SourceDoc | None, ent: Entity) -> bool:
    if d is None:
        return False
    low = d.text.lower()
    if ent.name.lower() not in low:
        return False
    # signed by the party or "between ... ent ..."
    return bool(re.search(r"signed", low)) or bool(BETWEEN_RE.search(d.text))


def _doc_party_passage(d: SourceDoc, ent: Entity) -> tuple[str, str]:
    for sp in d.spans:
        if ent.name.lower().split()[0] in sp.text.lower() and len(sp.text.split()) >= 4:
            return d.ordinal, sp.text
    return d.ordinal, d.text[:300]


def _seed(cid: str, status: str, ent: Entity | None, g: _Graph, quote_hint: str, why: str) -> dict[str, Any]:
    source, passage = "", quote_hint
    if ent is not None:
        for p in ent.provenance:
            if p.quote:
                source, passage = p.source, p.quote
                break
    if (not passage or passage == quote_hint) and quote_hint:
        hits = g.index.find(quote_hint)
        if hits:
            m = hits[0]
            d = g.index.by_ordinal[m.ordinal]
            source = d.legacy_ref or d.ordinal
            sp = next((s for s in d.spans if s.span_id == m.span_id), None)
            passage = sp.text if sp else quote_hint
    return {"id": cid, "status": status, "extent": "whole" if status == "established" else "none",
            "contradicted": status == "not_established", "source": source,
            "passage": " ".join(passage.split())[:400], "why": why,
            "deterministic": True, "basis": "identity resolver"}
