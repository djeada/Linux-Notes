# A match proposal in the contract style of Chapter "Contracts".
# The local AI may send a proposal only if make_proposal accepts it.
# No name, no address, no inference: a category, a window, a place, an overlap.

ALLOWED = {"volunteer", "interest"}          # categories this person opted into


def make_proposal(category, start_hour, end_hour, place, overlap, group_size):
    # --- preconditions: what the person has agreed to and what makes sense
    assert category in ALLOWED, "not a category this person opted into"
    assert 0 <= start_hour < end_hour <= 24, "a real time window"
    assert isinstance(place, str) and len(place) <= 40, "a place name, not an address"
    assert 3 <= group_size <= 8, "small groups only: not a pair, not a crowd"
    assert all(isinstance(tag, str) for tag in overlap), "overlap is a few plain tags"
    assert len(overlap) <= 5, "no profile leaves the box; five tags at most"

    proposal = {
        "category": category,
        "window": (start_hour, end_hour),
        "place": place,
        "overlap": sorted(overlap),
        "size": group_size,
    }

    # --- postconditions: what the proposal must not contain
    assert "name" not in proposal and "location" not in proposal
    assert len(str(proposal)) < 400, "a proposal is one sentence, not a dossier"
    return proposal


def explain(p):
    """Every match is explainable in one sentence, or it is not proposed."""
    hours = f"{p['window'][0]}:00--{p['window'][1]}:00"
    tags = ", ".join(p["overlap"]) or "no particular overlap"
    return f"{p['size']} people free {hours} for {p['category']} at {p['place']}; shared: {tags}."


p = make_proposal("volunteer", 9, 11, "Weber Point", {"gardening", "birds"}, 4)
print(explain(p))

try:
    make_proposal("dating", 20, 23, "a bar", set(), 2)
except AssertionError as e:
    print("refused:", e)
