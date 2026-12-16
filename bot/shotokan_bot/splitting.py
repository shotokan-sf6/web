"""Split a reply into Discord messages (2000 characters each), on paragraph boundaries where possible."""
LIMIT = 2000
FENCE = "```"


def _cut(text, limit):
    """Where to cut text (<= limit): the last paragraph break, else line break, else space, else hard."""
    for sep in ("\n\n", "\n", " "):
        i = text.rfind(sep, 0, limit + 1)
        if i > limit // 3:              # don't make a tiny chunk just to land on a separator
            return i
    return limit


def split_message(text, limit=LIMIT):
    """Chunks of at most `limit` characters. A code block cut in two is closed and reopened so both halves render."""
    text = (text or "").strip()
    if not text:
        return []
    chunks, carry = [], ""
    room = limit - len(FENCE) - 1       # space for a closing fence
    while text:
        text = carry + text
        if len(text) <= limit:
            chunks.append(text)
            break
        i = _cut(text, room)
        chunk, text = text[:i].rstrip(), text[i:].lstrip("\n ")
        if chunk.count(FENCE) % 2:      # inside a code block: close it here, reopen in the next chunk
            lang = chunk[chunk.rfind(FENCE) + 3:].split("\n", 1)[0].strip()
            chunk += "\n" + FENCE
            carry = FENCE + lang + "\n"
        else:
            carry = ""
        chunks.append(chunk)
    return chunks
