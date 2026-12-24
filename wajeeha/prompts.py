"""Builds prompts exactly as documented on the Dust model card."""
import json
import re

SYSTEM_PROMPT = "You are a Sandflow 3D model."


def _num(v):
    f = float(v)
    return int(f) if f == int(f) else round(f, 3)


def build_header(form="parts", joints=False, version="1.x.x", bbox=None, largest_dimension=None) -> str:
    """One-line JSON header. Key order, no spaces, integers without decimals (per the card)."""
    h = {"task": "generate", "lang": "sand3d", "version": version, "form": form, "joints": bool(joints)}
    if bbox:
        h["bbox"] = {"min": [_num(x) for x in bbox[0]], "max": [_num(x) for x in bbox[1]]}
    elif largest_dimension:
        h["largest_dimension"] = _num(largest_dimension)
    return json.dumps(h, separators=(",", ":"))


def build_text(what: str, look: str = "") -> str:
    """Text input = 'what the object is', blank line, 'what it looks like'."""
    return "\n\n".join(p.strip() for p in (what, look) if p and p.strip())


def user_message(header: str, text: str) -> str:
    return header + "\n\n" + text.strip()


def chat_messages(user: str):
    return [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": user}]


def chat_messages_images(header: str, data_urls):
    """Header, blank line, then one image per line - the structure the card shows with <image> placeholders."""
    content = [{"type": "text", "text": header + "\n\n"}]
    for i, url in enumerate(data_urls):
        if i:
            content.append({"type": "text", "text": "\n"})
        content.append({"type": "image_url", "image_url": {"url": url}})
    return [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": content}]


def raw_prompt(user: str) -> str:
    return (f"<|im_start|>system\n{SYSTEM_PROMPT}<|im_end|>\n"
            f"<|im_start|>user\n{user}<|im_end|>\n<|im_start|>assistant\n")


def clean_program(text: str) -> str:
    """The model replies with the program and nothing else; be tolerant of fences / stray tags."""
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    text = re.sub(r"^.*?</think>", "", text, flags=re.S) if "</think>" in text else text
    text = text.replace("<|im_end|>", "").replace("<|endoftext|>", "")
    m = re.search(r"```(?:python|py)?[ \t]*\n(.*?)(?:```|\Z)", text, flags=re.S)
    if m:
        text = m.group(1)
    return text.strip() + "\n"


def slugify(text: str, n=36) -> str:
    s = re.sub(r"[^A-Za-z0-9]+", "-", text.strip().lower()).strip("-")
    return (s[:n].strip("-")) or "model"
