# AI-44 verification

Seven automated test groups passed on Python 3.12. Streamlit launched in the test environment. Chromium generated a Premium batch and downloaded a CSV containing 60 records.

| Input or scenario | Result |
|---|---|
| 60 Premium template rows | Pass |
| 60 Friendly template rows | Pass |
| Two attributes only | Pass, flagged |
| 130-character brand | Pass, shorter title |
| Empty, missing headers, malformed row, invalid encoding and header-only files | Pass, rejected |
| Duplicate IDs | Pass, flagged |
| 71-character title | Pass, blocked |
| Short description | Pass, blocked |
| Repeated keywords | Pass, blocked |
| Added waterproof attribute | Pass, blocked |
| Unsupported clinical claim | Pass, blocked |
| Changed price | Pass, blocked |
| Empty choices, HTTP 401 and 429 | Pass, mocked errors handled |

## Qualitative review

Assistant review of offline descriptions FW-101 through FW-110, alternating Premium and Friendly. The bag, notebook, T-shirt, backpack and mug had repetitive Premium closing advice. Revised that template and rechecked those five. The bottle, cushion cover, planter, lamp and scarf used direct reader address. All ten reflected the source material, size, price and features. Templates still share wording. Human review of live AI descriptions is pending.

## Prompt experiment

The only change in v2 was to target 72 words within the 60–90 range. Both prompt paths passed the same mocked response test. This tests request construction only. No Groq credentials were available, so the effect on live output is unknown. Compare validation failures, lengths and factual accuracy for the ten matched pairs.
