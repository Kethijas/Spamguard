# SpamGuard Mobile Web Application

A phone-friendly Streamlit application for an MCA project. Open it in a mobile browser; no APK is required.

## 1. Install
Install Python 3.10 or later. Open a terminal in this folder:

```bash
python -m pip install -r requirements.txt
```

## 2. Add datasets
### SMS
Download the UCI SMS Spam Collection:
https://archive.ics.uci.edu/dataset/228/sms+spam+collection

Save the original tab-separated file as `data/sms_spam.csv`, or use a CSV with `v1`,`v2` columns or `label`,`text` columns.

### Email
For real email classification evaluation, add a licensed labelled email dataset as `data/email_spam.csv` with `label` and `text` columns. Labels should be `spam` and `ham` (or `not spam`). Do not claim email performance from SMS-only training.

### URL phishing (optional)
Add `data/url_dataset.csv` with columns `url` and `label`; labels should be `phishing` and `legitimate`. Use a reputable dataset, check its licence and provenance. Do not visit suspicious links.

## 3. Train
```bash
python train.py
```
This generates `models/text_model.joblib`. If a suitable URL dataset exists, it also generates `models/url_model.joblib`. Training prints actual evaluation metrics. Do not invent accuracy figures.

## 4. Run locally
```bash
streamlit run app.py
```
Streamlit prints a local URL, usually `http://localhost:8501`. Open it on your computer.

## 5. Open on your Android phone
For a quick same-Wi-Fi demonstration, run:
```bash
streamlit run app.py --server.address 0.0.0.0
```
Find your computer's local IP address and open `http://COMPUTER-IP:8501` in Chrome on the phone. Both devices must be on the same trusted Wi-Fi network. Do not expose this development server to the public internet.

For access from anywhere, deploy to a suitable hosting service. Include the trained model files and datasets as permitted, and use a secure deployment. Streamlit Community Cloud documentation: https://docs.streamlit.io/deploy/streamlit-community-cloud

## 6. Privacy and limitations
- Users manually paste message text; this app does not read the phone's SMS inbox or email account.
- History is stored in a local SQLite database in this demo deployment. Hosted filesystems may be ephemeral and shared deployments need proper user authentication and database isolation.
- A “not spam” or “no simple warning” result does not prove safety.
- Do not submit confidential messages or personal information to an unapproved deployment.
