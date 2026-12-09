# Mental health intake drafts

This portfolio demo explores generative AI for administrative intake at a fictional mental health clinic. It compares an editable draft with the relevant policy excerpt and routes a sample clinical request to staff. The demo uses only fixed fictional requests.

![Running demo with policy and editable reply](screenshot.png)

## Run locally

Follow the [root setup](../README.md#run-the-portfolio) and run:

```sh
python -m streamlit run mental-health-ai/app.py
```

**Saved example** works offline after installing the app dependencies. For live generation, install [Ollama](https://ollama.com/), start its local server, and run `ollama pull qwen2.5:0.5b`. Select **Local Ollama model** and click **Generate draft**. The app sends the selected request and policy to the Ollama process on localhost.

## Interview walkthrough

1. Open the virtual intake example. Point to the policy excerpt and the policy ID in the reply. Explain how the model prompt restricts the context to that excerpt.
2. Remove the citation to see the warning. A correct citation ID alone cannot establish that the draft accurately reflects the policy, so an agent reads and edits it.
3. Select the treatment-plan case to show the staff handoff. Routing uses the fictional case's preassigned metadata. It makes no clinical assessment and sends no messages.
