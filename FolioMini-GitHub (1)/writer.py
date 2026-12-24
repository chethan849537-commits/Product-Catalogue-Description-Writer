import json
from pathlib import Path
import re

import pandas as pd
import requests
import csv
from io import StringIO

FIELDS = "product_id category brand material color size price features".split()
CLAIMS = r"(?i)\b(?:best|guaranteed|clinically proven|number one|unmatched|perfect|finest|superior)\b"


def read_products(raw):
    try:
        stream = StringIO(raw.decode("utf-8-sig"), newline="")
        reader = csv.reader(stream, strict=True)
        header = [x.strip().lower() for x in next(reader, [])]
        if not header:
            raise ValueError("Empty file. Choose a CSV with a header and product rows.")
        if len(header) != len(set(header)):
            raise ValueError("Duplicate column names. Use each heading once.")
        missing = pd.Index(FIELDS).difference(header)
        if not missing.empty:
            raise ValueError("Missing columns — " + ", ".join(missing))
        records = []
        for row in reader:
            if not row:
                continue
            if len(row) != len(header):
                raise ValueError(
                    f"Check the number of fields near line {reader.line_num}."
                )
            records.append(row)
    except (UnicodeError, csv.Error) as exc:
        raise ValueError("Choose a valid UTF-8 CSV with comma separators.") from exc
    frame = pd.DataFrame(records, columns=header)[FIELDS].apply(lambda s: s.str.strip())
    if frame.empty:
        raise ValueError("Add product rows below the header.")
    issues = pd.Series("", index=frame.index)
    for name in FIELDS:
        issues.loc[
            frame[name].str.fullmatch(r"(?i)(?:n/a|na|null|none|[-;\s]*)")
        ] += f"Missing {name}. "
    issues.loc[frame.product_id.duplicated(False)] += "Duplicate ID. "
    issues.loc[~frame.price.str.fullmatch(r"\d+(?:\.\d{1,2})?")] += "Check INR price. "
    issues.loc[
        frame.apply(lambda s: s.str.contains(CLAIMS)).any(axis=1)
    ] += "Remove unverifiable claims. "
    issues.loc[
        frame.apply(lambda s: s.str.match(r"[=+@-]")).any(axis=1)
    ] += "Check formula prefix. "
    frame["issue"] = issues.str.strip()
    return frame


def counts(frame):
    return frame.assign(
        title_chars=frame.title.str.len(),
        description_words=frame.description.str.split().str.len(),
    )


def export(frame):
    return frame.to_csv(index=False).encode("utf-8-sig")


MODEL = "openai/gpt-oss-20b"
ROOT = Path(__file__).resolve().parent
WORDS = """a an the this that these those comes come in to from of with by as and also
is are it its has have at for on your you if looking look choose meet take here
here’s find will can see get like want prefer about each one just there includes
include featuring features feature details design designed made crafted brings together
pairs combines combines presents offers offered available shown version option listed
price priced INR size colour color material finish measures measuring dimensions
alongside while adds complete completes complete with gives product piece further
note details include comes finished form part selection select consider notice
first next then another more closer into make up final out stands define defines
give their particular model edition combination key detail find specifications options coloured s presented three followed they comparing sizes
when choosing yours check before adding cart compare against what need"""
TOKEN = r"\w+(?:[.,]\d+)*"


def tokens(text):
    return set(re.findall(TOKEN, text.casefold()))


def attributes(row):
    return {k: row[k] for k in FIELDS[1:]}


def validate(row, output):
    if not isinstance(output, dict):
        raise ValueError("Expected a JSON object.")
    title, desc, keys = (output.get(k) for k in ("title", "description", "keywords"))
    if not isinstance(keys, list) or not all(
        isinstance(s, str) for s in [title, desc, *keys]
    ):
        raise ValueError("Expected title, description and a list of keyword strings.")
    title, desc = title.strip(), desc.strip()
    keys = pd.Series(keys, dtype=str).str.strip()
    if keys.size != 5 or keys.str.casefold().nunique() != 5 or keys.eq("").any():
        raise ValueError("Need five distinct keywords.")
    data = counts(pd.DataFrame([dict(title=title, description=desc)])).iloc[0]
    if not 1 <= data.title_chars <= 70:
        raise ValueError("Title must have 1–70 characters.")
    if not 60 <= data.description_words <= 90:
        raise ValueError(f"Description has {data.description_words} words. Need 60–90.")
    source = tokens(" ".join(attributes(row).values()))
    for line in [title, *keys, desc]:
        if re.search(CLAIMS, line) or re.match(r"[=+@-]", line) or not tokens(line):
            raise ValueError("Unsafe text or unsupported claim.")
        extra = tokens(line) - source
        if line == desc:
            extra -= tokens(WORDS)
        if extra:
            raise ValueError("Unverified words — " + ", ".join(sorted(extra)[:5]))
    for line in (title, desc):
        if row["category"].casefold() not in line.casefold():
            raise ValueError("Include the product category.")
    return {**row, **data.to_dict(), "keywords": "; ".join(keys)}


def demo(row, tone):
    brand, cat, color, mat, size, price, features = (
        row[k] for k in "brand category color material size price features".split()
    )
    parts = [x.strip() for x in features.split(";") if x.strip()]
    detail = ", ".join(parts[:-1]) + " and " + parts[-1] if len(parts) > 1 else parts[0]
    titles = pd.Series([f"{brand} {cat} — {color} — {size}", f"{cat} — {color}", cat])
    title = titles[titles.str.len() <= 70]
    if title.empty:
        raise ValueError("Shorten the category to fit the title.")
    if tone == "Premium" and len(parts) == 3:
        desc = (
            f"Presented in {color}, the {cat} from {brand} is made from {mat}. "
            f"Three details define the design of this piece. These include {parts[0]}, "
            f"{parts[1]} and {parts[2]}. "
            f"For those comparing sizes, the size listed for this version of the {cat} is {size}. "
            f"The listed price for this particular combination of size, material and colour is INR {price}."
        )
    elif tone == "Premium":
        desc = (
            f"The {cat} from {brand} pairs {mat} with the colour {color}. "
            f"This version brings together {detail}. "
            f"The size listed for this particular model is {size}. "
            f"Priced at INR {price}, this {cat} is offered in {color}. "
            "Consider the material, size and design details together when choosing from the available options."
        )
    else:
        desc = (
            f"Looking for a {cat} in {color}? Meet the {brand} {cat}, made from {mat}. "
            f"Here’s what you get with this one: {detail}. "
            f"This version comes in {size} and is priced at INR {price}. "
            "Before adding it to your cart, check the size and features against what you need. "
            "Take a closer look at the colour and material as you choose."
        )
    if (
        counts(pd.DataFrame([dict(title="", description=desc)])).description_words.iloc[
            0
        ]
        < 60
    ):
        desc += " Check the listed size and price before choosing this option."
    keys = (
        pd.Series([cat, brand, mat, color, *parts, size, f"{color} {cat}"])
        .drop_duplicates()
        .head()
    )
    return dict(title=title.iloc[0], description=desc, keywords=keys.tolist())


def groq(row, tone, key, version="v2"):
    prompt = (ROOT / "prompts" / f"{version}.txt").read_text(encoding="utf8")
    payload = dict(
        model=MODEL,
        response_format={"type": "json_object"},
        reasoning_effort="low",
        messages=[
            dict(role="system", content=prompt.format(tone=tone, words=WORDS)),
            dict(role="user", content=json.dumps(attributes(row))),
        ],
    )
    try:
        response = requests.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers={"Authorization": "Bearer " + key},
            json=payload,
            timeout=45,
        )
        if response.status_code in (401, 403):
            raise RuntimeError(
                "Groq rejected access. Check your API key and model access."
            )
        if response.status_code == 429:
            raise RuntimeError("Groq rate limit reached. Wait before resuming.")
        if not response.ok:
            raise RuntimeError(
                f"Groq returned HTTP {response.status_code}. Check the model and retry."
            )
        return json.loads(response.json()["choices"][0]["message"]["content"])
    except (ValueError, IndexError, KeyError, TypeError) as exc:
        raise ValueError(
            "Groq returned empty or invalid JSON. Retry this row."
        ) from exc
    except requests.RequestException as exc:
        raise RuntimeError(
            "Cannot reach Groq. Check your connection and resume."
        ) from exc
