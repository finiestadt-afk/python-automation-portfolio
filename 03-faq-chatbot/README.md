# FAQ chatbot

A chat widget for a small business website. It answers questions about opening hours, prices, repairs and so on, using only the text in `knowledge/faq.md`. The demo is for "Fietsenmaker Van Dam", a bike repair shop I made up.

The idea is that the owner can keep that file up to date themselves, without touching any code. If something isn't in the file, the bot says it doesn't know and gives the shop's phone number instead of making something up.

It uses the Claude API (Anthropic). The business info goes into the system prompt and is cached, so follow-up questions are cheaper. Only the last 12 messages are sent along, and answers are kept short.

```bash
pip install flask anthropic

DEMO_MODE=1 python app.py   # without an API key, http://localhost:5000
python app.py               # with the API (set ANTHROPIC_API_KEY first)
```

Demo mode doesn't use AI. It just looks up the section of the FAQ file that best matches the question. That's handy for showing the widget, but it's much dumber than the real thing.

You can change the business name with `BUSINESS_NAME`, the model with `CHAT_MODEL`, and the colour with `--accent` in `templates/index.html`.

## Limitations
- It can't book appointments or look anything up. It only answers questions.
- The conversation is kept in the browser and is gone after a refresh.
- There's no rate limiting yet, so it would need that before going on a busy site.
