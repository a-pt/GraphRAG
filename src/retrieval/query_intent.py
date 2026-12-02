
def classify_query(query: str) -> dict:
    """
    Identify the user's question intent and return
    the graph relationships most relevant to it.
    """

    text = query.lower()

    # 1. Exemption-related questions
    if any(term in text for term in [
        "without approval",
        "exempt",
        "exemption",
        "waived",
        "not required to obtain approval",
    ]):
        return {
            "intent": "EXEMPTION",
            "preferred_predicates": [
                "EXEMPT_FROM",
                "AUTHORIZED_TO_USE",
            ],
        }

    # 2. Ownership-related questions
    if any(term in text for term in [
        "maintain",
        "maintains",
        "maintained",
        "owner",
        "ownership",
        "responsible for",
        "who manages",
    ]):
        return {
            "intent": "OWNERSHIP",
            "preferred_predicates": [
                "MAINTAINS",
            ],
        }

    # 3. Approval-related questions
    if any(term in text for term in [
        "approval",
        "permission",
        "manager",
        "need authorization",
        "require approval",
    ]):
        return {
            "intent": "APPROVAL",
            "preferred_predicates": [
                "REQUIRES",
                "EXEMPT_FROM",
            ],
        }

    # 4. Authorization-related questions
    if any(term in text for term in [
        "authorized",
        "allowed",
        "access",
        "use the platform",
        "use the system",
    ]):

        if "department" in text:
            predicates = [
                "APPLIES_TO",
                "AUTHORIZED_TO_USE",
            ]
        else:
            predicates = [
                "AUTHORIZED_TO_USE",
                "APPLIES_TO",
            ]

        return {
            "intent": "AUTHORIZATION",
            "preferred_predicates": predicates,
        }

    # 5. Governance-related questions
    if any(term in text for term in [
        "governed",
        "governs",
        "which policy",
        "policy applies",
    ]):
        return {
            "intent": "GOVERNANCE",
            "preferred_predicates": [
                "GOVERNED_BY",
                "APPLIES_TO",
            ],
        }

    # 6. Default fallback
    return {
        "intent": "GENERAL",
        "preferred_predicates": [],
    }
