# AskAgent

An agentic retrieval-augmented (RAG) assistant for Pakistani citizen services: passports, CNIC, driving licences and income tax. It routes each question, retrieves from a corpus of 35 documents, calculates fees and dates with tools, verifies the answer and cites its sources.

CS5004 Advanced Generative AI, Fall 2026, FAST-NUCES Lahore.

## Versions compared

- **V1:** standalone LLM
- **V2:** agentic RAG with query rewriting, tools and answer verification
- **V3:** V2 with HyDE retrieval

## Results (30 questions)

| Metric | V1 | V2 | V3 |
|---|---|---|---|
| Acceptable correctness (LLM judge) | 40.0% | 90.0% | 83.3% |
| Faithfulness (mean, out of 2) | 0.23 | 2.00 | 2.00 |
| Hit@4 (18 retrieval questions) | N/A | 88.9% | 94.4% |
| Correct action rate | 93.33% | 90.00% | 86.67% |

The action rate only checks whether the system answered or abstained at the right time, not whether the answer was right. HyDE improved retrieval but not end-to-end results. See `report.pdf` for the analysis and limitations.

## Files

- `AskAgent.ipynb`: pipeline and evaluation
- `generate_tools_data.py`: rebuilds `data/tools_data.json` from the documents
- `data/`: corpus, tool data and test questions
- `results/`: answers, metrics, LLM judgments and human evaluation
- `report.pdf`: project report

The LLM judge code is not included; its scores are in `results/`.

## Run in Google Colab

Needs Python 3.12 or later and a Gemini API key.

1. Add a Colab secret named `GEMINI_API_KEY`.
2. In a new cell, run:
   ```
   !git clone https://github.com/Kiran-code-commits/AskAgent.git
   %cd AskAgent
   !pip install -q -r requirements.txt
   ```
3. Open `AskAgent.ipynb` from GitHub in Colab and run the cells in order.

LLM outputs vary between runs, so results may differ slightly from those reported.

## Contributions

- **Kiran Fatima:** RAG pipeline, agent graph, HyDE extension, evaluation, failure analysis, report and passport documents
- **Saba Firdous:** CNIC documents
- **Arisha Zahid:** income tax documents
- **Noor-ul-Ain:** driving licence documents
