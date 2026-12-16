"""The shape of one assistant message before it is stored."""


def reply(text: str, *, speech: str | None = None, buttons: list[tuple[str, str]] | None = None,
          cards: list[dict] | None = None, persona: str | None = None) -> dict:
    """`speech` overrides what is read aloud; `buttons` are (label, action) pairs; `persona` picks the voice."""
    return {"text": text, "speech": speech, "buttons": [{"label": l, "action": a} for l, a in buttons or []],
            "cards": cards or [], "persona": persona}
