# NLP Final Project

FinSight is an NLP pipeline for a single stock ticker. It turns price and fundamental data, financial news, and recent posts on X into a structured investment brief: a sentiment read, the numbers behind it, and a written recommendation.

This is a research and coursework tool. The brief is not financial advice.

## What it does

Given a ticker such as `NVDA`, the pipeline:

1. Pulls about a year of daily prices plus income-statement and cash-flow figures, and computes features such as 30- and 90-day volatility, a 50-day vs 200-day trend signal, returns, revenue and EPS growth, margins, free-cash-flow margin, and R&D and SG&A ratios.
2. Collects recent English news from NewsAPI and recent English posts from X (Twitter) that mention the company or its cashtag.
3. Cleans the text for word-frequency and TF-IDF analysis, then scores the original text for sentiment.
4. Summarizes each source: positive, negative, and neutral counts, mean confidence, and a signed weighted sentiment from −1 to +1.
5. Sends the features, both sentiment summaries, the five most confident news items, and the five highest-engagement posts to a language model.
6. Writes a short analyst-style note with bullish factors, risks, whether news and social sentiment agree, a verdict (`STRONG BUY`, `BUY`, `HOLD`, `SELL`, or `STRONG SELL`), and a risk level (`LOW`, `MEDIUM`, or `HIGH`).

Sample saved runs are `NVDA_investment_analysis_20260515.json` and `AAPL_investment_analysis_20260512.json`. The full pipeline lives in `stock_analysis_complete (2).ipynb`.

`backend.py` exposes the same financial features as `GET /features/<symbol>` on port 5000. The React app in `frontend/` and `home.html` are simple ticker forms that call that endpoint. Sentiment scoring and the written brief run in the notebooks, not in the web app.

## Models

**FinBERT (`ProsusAI/finbert`)** is the sentiment model. It is BERT fine-tuned on financial text and labels a headline or post `positive`, `negative`, or `neutral`, with a confidence score. News and posts are both scored with this model. It is the labeler the rest of the pipeline trusts.

**TF-IDF + logistic regression** is a baseline, not the production scorer. Text is vectorized with TF-IDF (up to 1,000 features) and a logistic regression classifier is trained on FinBERT’s labels. The point of the comparison is that a bag-of-words model, which has no financial pretraining, is weaker on this text than FinBERT.

**Qwen2.5-7B-Instruct (`Qwen/Qwen2.5-7B-Instruct`)** writes the brief. It is called through the Hugging Face Inference API and is told to act as an equity analyst, cite only numbers present in the JSON, and flag disagreement between news sentiment and posts on X. It does not score sentiment itself. An earlier notebook, `calculate.ipynb`, uses the same model on financial features alone, before news and social data were added.

`FinSight_AI_NLP_Pipeline.ipynb` is an earlier pass over the same idea: clean text, exploratory charts, the TF-IDF classifier, FinBERT labels, and a short rule-based recommendation (`bullish`, `bearish`, or `neutral`) instead of the Qwen brief.

## What it can be used for

- Screening one ticker by putting fundamentals next to what the press and retail posters are saying.
- Comparing professional news sentiment with social sentiment, and treating a split between them as a risk signal.
- Studying how a finance-specific transformer differs from a classical TF-IDF classifier on the same documents.
- Producing a repeatable brief for a class demo, a notebook report, or a starting point for further research.
- Serving the quantitative features to a small interface while the NLP steps stay in the notebook.

It is not a trading system. Coverage depends on NewsAPI and X, English text only, and a short lookback. The language model can misread a metric even when it is instructed not to invent numbers.

## Layout

| Path | Role |
| --- | --- |
| `stock_analysis_complete (2).ipynb` | End-to-end run: features, FinBERT, baseline, Qwen brief |
| `FinSight_AI_NLP_Pipeline.ipynb` | Earlier NLP notebook (clean text, EDA, classifier, FinBERT) |
| `calculate.ipynb` | Feature engineering and a Qwen pass on fundamentals only |
| `news.ipynb`, `get_ticker.ipynb` | News collection and ticker experiments |
| `backend.py` | Flask API for financial features |
| `frontend/` | React ticker form |
| `requirements.txt` | Python dependencies |

## Run the pipeline

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Fill in `.env` with a NewsAPI key, a Hugging Face token, and X API credentials. Then open `stock_analysis_complete (2).ipynb`, set `TICKER` and `COMPANY_NAME`, and run the notebook.

To serve features to the form:

```bash
python backend.py
cd frontend && npm install && npm start
```

The API is at `http://127.0.0.1:5000/features/<TICKER>`. The form is at `http://localhost:3000`.
