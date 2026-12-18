# AI FAQ Chatbot for a Small Business

A chat widget for a business website that answers customer questions (opening hours, prices, services, payment) **only from the business's own information**. It doesn't make up prices or promises. When it doesn't know, it points the customer to phone or email.

Demo business: *Fietsenmaker Van Dam*, a fictional bike repair shop in Utrecht.

## Features
- Answers from one editable file (`knowledge/faq.md`). The owner updates the text and the bot follows, with no code changes.
- Replies in the customer's language (Dutch, English and others)
- Keeps track of the conversation, so follow-up questions work
- Chat widget in the bottom-right corner with suggested questions; works on mobile
- **Cost control**: the business information is prompt-cached, so repeat questions cost a fraction; history is capped; short answers
- **Demo mode** without an API key (simple keyword lookup), so you can show it anywhere
- Clear error messages for customers when the API is busy or unreachable

## Run it
```bash
pip install flask anthropic

# demo without AI:
DEMO_MODE=1 python app.py          # → http://localhost:5000

# with Claude:
ant auth login                     # or: export ANTHROPIC_API_KEY=...
python app.py
```

Settings (environment variables): `BUSINESS_NAME`, `CHAT_MODEL` (default `claude-opus-5-5`), `PORT`, `DEMO_MODE`.

## Adapting it for a client
1. Replace `knowledge/faq.md` with the client's information (opening hours, prices, policies, FAQ).
2. Set `BUSINESS_NAME` and the colour in `templates/index.html` (`--accent`).
3. Deploy, for example on Render, Railway or a small VPS, and add the widget to their site.

## How it works
`bot.py` sends the conversation to the Claude API with a system prompt that contains the full business information and the rule to answer only from it. The safety fallback (`fallbacks="default"`) automatically retries a declined request on a fallback model.
