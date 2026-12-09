import json
import re
from urllib.request import Request, urlopen

SOURCES = {
    "MH-101": "Send rescheduling requests to intake through the portal. Include two available times.",
    "MH-102": "The portal appointment confirmation contains the video link and a device check.",
}


def citation_matches(draft, source_id):
    citations = re.findall(r"\[(MH-[^\]]+)\]", draft)
    return bool(citations) and set(citations) == {source_id}


def generate_local(case):
    source_id = case["source"]
    if source_id not in SOURCES:
        raise ValueError("This case requires staff review.")
    payload = {
        "model": "qwen2.5:0.5b",
        "stream": False,
        "options": {"temperature": 0, "num_predict": 180},
        "messages": [
            {"role": "system", "content": (
                "Draft a brief administrative reply using only the clinic policy supplied. "
                "Do not give clinical advice or infer extra policies. "
                "End with the policy citation in square brackets."
            )},
            {"role": "user", "content": (
                f"Policy [{source_id}]: {SOURCES[source_id]}\nRequest: {case['request']}"
            )},
        ],
    }
    request = Request("http://127.0.0.1:11434/api/chat", json.dumps(payload).encode(),
                      {"Content-Type": "application/json"})
    with urlopen(request, timeout=45) as response:
        return json.load(response)["message"]["content"].strip()
