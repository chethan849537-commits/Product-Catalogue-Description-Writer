# Product Catalogue Description Writer • Folio Mini • AI-44

Turn a CSV of store attributes into titles, descriptions and search keywords. One page, two Python files, no database.

## Start on Windows

Extract the ZIP first. Double-click Start.bat in the folder containing app.py. Leave the terminal open. If the browser does not open, use the local URL shown there. Stop with Ctrl+C.

The launcher uses .venv in this folder or the folder immediately above it. Otherwise it creates one with Python 3.12. Internet is needed for initial package installation and Groq. The sample demo runs offline after installation.

## Try it

1. Leave Sample data selected or choose Upload CSV and upload a UTF-8 CSV with the same headings. The sample contains 60 fictional products.
2. Choose Premium or Friendly and click Generate descriptions.
3. Select a product to review its copy. Download the results before changing any settings.

## Requirements

Python 3.12, a browser and the four packages in requirements.txt. Streamlit displays the page, Pandas handles tables and counts, requests calls Groq and python-dotenv loads the optional key. VS Code is optional.

To run manually in VS Code, open this folder and use Terminal → New Terminal. Skip the first two commands if your environment is already set up here.

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
~~~

## Optional Groq setup

Get a private key from [Groq Console](https://console.groq.com/keys). Copy .env.example to .env and put the key after GROQ_API_KEY= in the file. Restart and select Groq AI under Writing mode. Try one product first. Requests consume quota. Never share your key or upload confidential data.

## How it works

app.py displays the form. writer.py checks product_id, category, brand, material, color, size, price (INR) and features (separated by semicolons). Invalid rows are skipped. In AI mode, only one product's attributes excluding its ID are sent per request to openai/gpt-oss-20b on Groq using prompts/v2.txt. Demo mode uses templates. Python checks the 70-character title limit, 60–90 words and five distinct keywords. Vocabulary checks can miss a wrong combination of facts. Verify the copy before publishing.

Run python -m unittest inside the project environment for checks. See test-log.md for results. Live Groq evaluation requires an API key.

## Share the app

1. Upload the extracted files to GitHub. Keep app.py and requirements.txt at the repository root. Include data, prompts and .streamlit. Never upload .env or secrets.toml.
2. Visit [Streamlit Community Cloud](https://share.streamlit.io/) and create an app from the repository. Select your branch, app.py and Python 3.12.
3. Deploy in Offline demo mode. For Groq mode, set GROQ_API_KEY in Streamlit Secrets and restrict access to trusted users to protect your quota.
4. Share the deployed app URL and check it on your second device.
