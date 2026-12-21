# Facts: How AI Actually "Thinks" (Inside Large Language Models)

| Claim | Source URL(s) | Confidence |
|---|---|---|
| GPT-3 is trained to predict the next token; 175 billion parameters (2020 paper, OpenAI) | https://arxiv.org/abs/2005.14165 | high |
| One token is roughly 3/4 of an English word (about 4 characters) | https://help.openai.com/en/articles/4936856-what-are-tokens-and-how-to-count-them | high |
| Transformer architecture introduced in "Attention Is All You Need", Google team, 2017; built on attention | https://arxiv.org/abs/1706.03762 | high |
| Training = predict hidden next token, adjust weights when wrong (gradient descent), over huge text corpora | https://arxiv.org/abs/2005.14165 | high |
| Anthropic 2025 "Tracing the thoughts of a large language model": Claude plans the rhyme word before writing a poem line | https://www.anthropic.com/research/tracing-thoughts-language-model | high |
| Same study: multi-step reasoning, Dallas -> Texas -> Austin inside the model | https://www.anthropic.com/research/tracing-thoughts-language-model | high |
| Same study: mental addition uses two parallel paths (rough estimate + exact last digit); when asked, Claude describes the school carry-the-one method instead | https://www.anthropic.com/research/tracing-thoughts-language-model | high |
| Anthropic 2024 "Mapping the mind of a large language model": millions of features found in Claude Sonnet; a Golden Gate Bridge feature | https://www.anthropic.com/research/mapping-mind-language-model | high |
| Amplifying the Golden Gate Bridge feature made the model mention the bridge in most answers and even claim to be the bridge (Golden Gate Claude) | https://www.anthropic.com/news/golden-gate-claude | high |
| Hallucination = fluent but false output; models trained to produce likely text | https://www.anthropic.com/research/tracing-thoughts-language-model | medium |
