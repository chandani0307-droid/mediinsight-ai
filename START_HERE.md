# Start Here - Run the Dashboard in 5 Minutes

1. Extract the zip and open this folder in VS Code:
   `mediinsight-ai-final-english`

2. Open the terminal in VS Code (Terminal > New Terminal) and run:

```
python -m pip install -r requirements.txt
```

3. Run the cleaning code:

```
python clean_data.py
```

You should see: `30-day readmission rate: 11.39%`

4. Start the dashboard:

```
python -m streamlit run app.py
```

The browser will open automatically. If it does not, open
`http://localhost:8501` in your browser.

## Demo flow (show these pages in order)

1. **Overview** - 101,766 encounters, 71,518 patients, 11.39% readmission
2. **Analysis** - key findings with charts and an example SQL query
3. **High-Risk Patients** - follow-up list with CSV download
4. **AI Risk Checker** - move the sliders and click "Check risk"
5. **AI Insights** - automatic findings and recommended actions
6. **Ask AI (Text-to-SQL)** - choose a question and click "Ask"
7. **About** - project summary

## Notes

- A virtual environment is optional. Without it, libraries install into
  your main Python, which is fine for this demo.
- Always use `python -m pip` and `python -m streamlit` on Windows.
  The plain `pip` and `streamlit` commands can be blocked by
  Application Control.
- If you see "No such file or directory: requirements.txt", you are in
  the wrong folder. Run `dir` to check, and use
  `cd mediinsight-ai-final-english` if needed.
