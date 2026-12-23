# The providers boundary

Moved here word for word from CLAUDE.md's "Language & stack" on 2026-11-23
(step 3 of the plan), to keep CLAUDE.md under its size cap;
CLAUDE.md keeps the bullet's first clause and points here.

- LLM calls: the OpenAI chat-completions shape through the official `openai`
  SDK, to one row of a closed providers table (`providers.py`, like
  `RUNNERS`): OpenRouter by default, or OpenAI, Anthropic, Google Gemini,
  xAI, DeepSeek, Mistral, Groq, or `local` for any OpenAI-compatible base
  URL. One documented exception (2026-10-13, the plan):
  the Gemini row goes to Google's native `generateContent` API, because its
  OpenAI-compatibility layer documents no way to force one named function
  -- the same neutral body, translated by `gemini.py` and read back as a
  `ChatCompletion`, over `httpx2`, the SDK's own HTTP library; the row's
  `wire` column says so and `proposer.make_client` is the one reader of
  it. `SAMT_PROVIDER` names the row; unset, the row chosen at `samt setup`,
  else the single stored key's, else the single exported key's (since
  2026-10-21), else OpenRouter; the model
  comes from `SAMT_MODEL`, else the destination the user chose at `samt
  setup` for the project, else the measured default -- the best standing on
  the row (`measure.rank_key`: plain fine on every run, then the lowest
  observation precision, then failed replies, then cost) that the
  provider's free list still shows (`proposer.resolution`, the list read
  once per process and never kept) -- else a refusal naming `samt setup`.
  **No row names a default model** (decided 2026-10-10,
  the plan): five of eight typed into the table broke
  within weeks, and a default written there is a fact about a provider on
  one day. The price line says `(the measured default)` beside a derived
  model; a model chosen at setup is never switched by Samt, and one note
  line says when the measured default outranks it. **Structured output is
  enforced by strict function calling — never "please return JSON"
  prompting** — on every row; what `strict` means on each wire is a column
  of the table, said by `samt doctor` (on the Gemini wire there is no
  `strict` field: `functionCallingConfig` mode `ANY` forces the one name,
  and the word is `unknown`), and the gate judges every claim the
  same whatever the wire enforced. Only OpenRouter's responses carry a
  price; on any other row the price is the one the user typed at `samt
  setup` for that row and model (`trust.Price`, USD per million tokens,
  counted on the provider's token counts and marked an estimate), and
  without one automatic paid work there is refused before the call; a
  typed run goes. Never a price table of Samt's own: it would drift, and a
  wrong number under a hard limit is worse than none.
- **A row may name the models its list offers that samt cannot use**
  (`Provider.not_chat`, since 2026-12-22): pieces of an id, matched
  without case, for a list that says nothing of what each model does --
  on Groq `whisper`, `orpheus`, `tts`, `prompt-guard`, `llama-guard` and
  `safeguard` (speech, text to speech, safety classifiers). Such a model is
  not offered by setup's list (`setup.candidates`) and stays typeable by
  name; nothing else reads the column.
- **A reply the provider refused as the wrong shape is one line**
  (`proposer.WRONG_SHAPE`, `wrong_shape`, since 2026-12-22): a 400 whose
  words say the provider checked the model's tool call against the schema
  and refused it (Groq's `Tool call validation failed`, seen live with
  `openai/gpt-oss-120b`) says which model replied in the wrong shape and
  names the measured default on the row, or that nothing is measured
  there, in place of the provider's page of schema errors.
