# Zippto Night Owl

- Report and CFO memo: [report/Zippto_Night_Owl_Report.pdf](report/Zippto_Night_Owl_Report.pdf)
- Answer table with queries: [report/answer_table.md](report/answer_table.md)
- Dashboard: https://zippto-night-owl-naqytzjgnlgtasp6pd6tam.streamlit.app

**Summary.** Night delivery loses Rs 21.52 per order (day earns Rs 97.17) because stores average 33 orders a night and need 47.
Free delivery lifted night orders 14.9% on average, but the lift faded to zero by week 16 and total margin fell.
Recommendation: end free delivery, close nights in Gurugram and Hyderabad, and trial Bengaluru and Mumbai on 3 stores with a kill gate.

## Reproduce
Put the dataset's CSV and JSON files in `data/raw/`, then:

    pip install -r requirements.txt
    python analysis/build.py
    python analysis/experiment.py
    python analysis/scenarios.py
    python analysis/bonus.py
    python analysis/verify.py
    python report/make_report.py   # needs DejaVu fonts (Linux path)
    streamlit run app.py
