## [Research 0.1.0-preview.36] - 2026-11-12

Measured development feedback, conservative checked-branch comparison and
verified actual setting changes in the Research journey. Validation and account
budgets are unchanged. [Notes](research/releases/0.1.0-preview.36.md).

### Contributors

- **@mamamiya7** � Research decision feedback, checked-branch selection, UI and qualification.

## [Research 0.1.0-preview.35] - 2026-11-12

OpenAlgo 2.0.3.3 plus reviewed November fixes, charts 2.7.1, strict Fyers
history integration and required installer migrations. Research settings,
validation and saved evidence contracts are unchanged. Local update; public
download remains preview.34. [Full notes](research/releases/0.1.0-preview.35.md).

### Contributors

- **@marketcalls** — OpenAlgo maintenance, security, alerts, charts and release.
- **@Kalaiviswa** — broker data/order fixes, including Fyers history (#2438).
- **@Mystery01092000 (Pranav Tomar)** — cached instruments (#2406) and Paytm
  stop orders (#2404).
- **@raghav-iit (Raghav Verma)** — structured Paytm cancel errors (#2374).
- **@mamamiya7** — Research integration, strict history validation, installer
  migration coverage and saved-result compatibility qualification.


# Changelog

## [Research 0.1.0-preview.34] - 2026-11-04

OpenAlgo2.0.3.2 integration, secure broker setup, reviewed automatic research and
exact saved-result reopening. Full search allowance and validation are retained.
See [release notes and qualification](research/releases/0.1.0-preview.34.md).

### Contributors

@mamamiya7, @marketcalls, @Kalaiviswa, @dmchandru,
@SatriaBagusNurhadianto and @dvygo. Original upstream credits remain below.

All notable changes to OpenAlgo will be documented in this file.

Each release adds a stanza here summarising what changed and who contributed.
The full notes for a release, with commit SHAs and the reasoning behind each
fix, live in [docs/releases](releases/).

## [2.0.4.1] - 2026-12-07

### Agent Engines and Bots Release

86 commits since 2.0.4.0, excluding automated frontend build commits and
including this release. Full notes:
[version-2.0.4.1-released.md](releases/version-2.0.4.1-released.md).
Run `uv sync` (or `install/update.sh`) for LiteLLM 1.112.2 and the new
`keyring`, then `cd upgrade && uv run migrate_all.py`: it runs three new agent
migrations. Anyone signed in to ChatGPT with the old device sign-in must sign
in again (Action needed below).

### Highlights

- Claude Code and Codex answer in the Agent chat on your own plans, confined to
  OpenAlgo's tools, and place an order only after you approve it (#2571,
  #2575, #2576, #2577).
- Sign in with ChatGPT replaces the borrowed device sign-in, and the agent
  reaches external data through connectors: NSE built in, vendor modules and
  your own MCP servers (#2567).
- Every chat belongs to a bot with its own instructions, model, tools, limits,
  memory, skills and journal (#2602, #2603, #2622 to #2629, #2632).
- Attach images, text, Word, Excel, zip and PDF files; save any chart or card
  as a PNG or PDF (#2611, #2612, #2613, #2615).
- A usage ledger, a monthly spend limit, a watchdog for a silent reply, a
  backup model for engine chats and paper trading for a bot (#2614, #2616,
  #2618, #2619, #2620).
- Token usage under answers is hidden until "Show token usage in chats" is
  switched on in Agent settings; an engine turn shows its tokens with no cost
  line (#2656).
- OpenAlgo API keys committed to the repository are removed (#2640).
- Broker fixes for Zerodha, Kotak, TradeSmart, HDFC Sky, AliceBlue, Delta
  Exchange, Flattrade, IIFL, Samco, Upstox and Zebu.

### Agent: each bot has a menu in the sidebar

- **Hover a bot in the sidebar and click "...", or right-click its row**, for
  Edit profile, Memory, Journal, Archive and Delete. Delete asks first, and the
  bot's chats stay, under the built-in bot. The "+" beside it still starts a
  chat.
- **Archive a bot you are not using.** It leaves the sidebar with every chat
  kept, and answers nothing until you restore it from "archived" at the foot of
  the sidebar, where it can also be deleted.

### Agent: in the top bar

- **Agent is a tab in the top bar**, after Trading, instead of an entry in the
  profile menu. In a window narrower than 1024 pixels it is under More, with
  Tradebook and Trading; on a phone it is in the menu.

### Agent: each bot has a shape

- **Pick a bot's shape** from its mascot: a candle, circle, squircle, capsule,
  blob, egg, drop, cloud, ghost, shield, hexagon, diamond or star, in the bot's
  colour, with its face and every animation.
- **New bot asks for a name, a shape and a colour** in one small dialog. Create
  with nothing typed uses a free name and colour.

### Agent: a bot opens in a panel beside its chat

- **Click a bot's name in the chat header** and its panel slides in beside the
  chat: its mascot, name and job, model and reasoning, what it keeps, what it
  may do and its latest chats. Each change is saved as you make it.
- **A bot can run on an engine.** Its model list shows Claude Code and Codex
  beside the API models, so a bot works with only an engine set up.
- **Rename a bot where its name is**, and pick its colour and face from its
  mascot: twelve colours, a custom one, and a cut-out, white or black face.
- **New bot opens its chat** with a name and colour no other bot has, unless
  you pick others. Set it up from its panel.
- Instructions, history and delete live behind the gear.
### Agent: pages follow the server instead of asking it on a timer

- **An engine found after a restart shows as ready without a reload.** The
  chat and the engine settings update the moment the server's check ends.
- **The chat list, engine sign-ins and Sign in with ChatGPT update when the
  server says they changed**, rather than asking every few seconds. A page
  that reconnects after the network drops reads everything again.

### Agent: each bot has an animated mascot

- **Every bot is a little candlestick with a face**, shaded in its colour, in
  the sidebar, the chat header, its panel and an empty chat. The built-in bot
  is polished steel.
- **It shows what the bot is doing.** It works while a chat answers, thinks in
  the transcript until the answer starts, works beside a tool that is running,
  celebrates a turn that ended well and alerts when one fails. At rest it holds
  still, and looks at your pointer when you hover it.
- **Twelve colours** to pick from. A new bot starts on one no other bot
  wears.
- With reduced motion turned on in your system, the mascots hold still.

### Agent: each bot keeps a journal of its days

- **Open a bot's Journal** from its menu in the sidebar to see one day of what
  it did: the orders and other changes it made, each with how it ended (done,
  failed, blocked by a risk limit, or approved or declined by you) and whether
  it was paper or live; the answers it gave; and what its model calls spent,
  answers, summaries and noticing apart. Step back a day at a time; times are
  IST.
- **Nothing new is kept and nothing reaches a prompt.** The journal is read
  from the trade audit, the chats and the usage ledger. Orders and spend stay
  after their chat is deleted; its answers go with it. A deleted bot's orders
  and spend move to the built-in bot with its chats.

### Agent: a bot learns how you want a task done

- **Tell a bot how you want a kind of task done** ("when you plan an options
  trade, size it from the stop first and end with the max loss") and it keeps
  that as a skill, in your words, then reads it before doing that task again.
  A later correction changes the same skill rather than adding another.
- **The memory sheet lists each bot's skills.** Open one to read its rules,
  delete it, or undo the bot's latest change.
- A skill is your rules for doing a task, never an order to act: it cannot
  place, change or cancel an order on its own.
- **Fixed:** a bot whose tool list left out the skills tools was still taught
  the OpenScript and Flow skills in its prompt.

### Agent: a bot keeps the history of its edits

- **The bot editor shows a History** of every save: what each one changed, such
  as its name, model, tools or trading switch, newest first.
- **Earlier instructions come back.** Each instructions change keeps the
  earlier version whole. Open it and put it back in the editor, then save it
  like any edit, which the history keeps too.
- A version that held a key or password is kept masked, and is shown but
  never put back.

### Agent: a bot can notice what you tell it about yourself

- **Switch on "Notice lasting facts in chats"** under AI in Agent settings and,
  after every six messages you send in a chat, a model reads them and keeps the
  lasting facts you stated about yourself, such as how you trade or how you
  want answers, in that bot's memory. Each is marked noticed, and Undo on the
  memory sheet takes it back.
- **Only your own words count.** A fact is kept only when a message you sent
  states it word for word, so a tool result, a web page or the bot's own answer
  never puts anything in memory, and nothing you asked it to forget comes back.
- **Off by default.** Each read is a model call you did not ask for, billed
  like an answer, on the quick model when you have one, and counted in the
  month's usage.

### Agent: a bot recalls your earlier chats with it

- **Ask about something from an earlier chat** ("what did we decide about the
  BANKNIFTY strangle?") and the bot searches its other chats with you and the
  older entries of its memory, then answers with where it found it. The search
  step shows exactly what it recalled.
- **Forgetting reaches old chats too.** When you ask a bot to forget
  something, its searches leave out every passage that names it. The memory
  sheet lists what it forgot, with a button to stop forgetting each.
- Nothing is searched on a message that does not need it, so recall adds no
  cost to the rest of the chat.

### Agent: each bot remembers what you ask it to

- **Ask a bot to remember something and it keeps it** across all your chats
  with it, as one dated line, and confirms in a line. Ask it to forget, and the
  lines that name it go. A fact that changes replaces the old one.
- **Each bot has its own memory**, the built-in one too. Memory, in a bot's
  menu in the chat sidebar, shows the notes, lets you edit them, and lists
  every change with Undo on the latest.
- It never keeps a price, a position or a balance, nor text from a web page, a
  file or a tool result, and it masks keys. A bot whose tool list leaves out
  memory has none.

### Agent: a bot can trade on paper

- **A bot can be set to trade on paper.** Its orders go to the sandbox with
  virtual funds, and it reads the sandbox's funds, positions and orders, even
  while the platform trades live. Every other bot keeps following the
  platform's mode. Off by default.
- The bot's approval cards and answers say the order is on paper.
- The sandbox keeps filling a paper bot's orders and squaring off its positions
  when analyzer mode is off.

### Agent: the duplicate-order check spans chats

- **An order identical to one another chat sent a moment ago is refused.** The
  duplicate-order window (10 seconds by default) used to hold within one chat
  only; now two chats, or a chat and an engine, asking for the same order
  inside it send it once. The refusal says it came from another chat.
- A paper order and the same order on the broker are not duplicates of each
  other.

### Agent: a backup model for engine chats

- **Agent settings can name a backup model.** When Claude Code or Codex has
  reached its plan's usage limit, or is signed out, the backup answers the
  message in the same chat, reading the chat so far. Its answer names it and
  says why, and it is offered no order tools. Off by default.
- The next message tries the engine again, and the engine is told what the
  backup answered meanwhile.
- **A usage limit now reads as one**, with the reset time the engine gave,
  instead of a general error.

### Agent: a notice for a repeated call, and an end to a silent reply

- **A reply that calls the same tool with the same input again and again now
  says so** at the 5th, 10th and 20th time, naming the call, so you can Stop a
  model that is stuck.
- **A reply that sends nothing for 10 minutes is stopped** and says so, or after
  30 minutes while one of its tools is still running. A reply waiting for you
  to approve an order is never stopped this way.

### Agent: read a link with no key

- **The agent can open a page with no Firecrawl or TinyFish key.** When no
  keyed provider reads the page, it is read from this server. As before, only a
  page you wrote or a search returned is opened.
- This server connects only to public internet addresses, checked after every
  name lookup and on every redirect, so a link cannot reach your own network.
- A switch under Web search in the agent settings turns it off. A PDF link is
  answered with how to attach the file, so the model can read it whole.

### Agent: a monthly spend limit for API models

- **Agent settings has a monthly spend limit**, in US dollars, with this
  month's spend beside it. Once the month's spend on API models billed per
  token reaches it, a new message to one of them is refused with the figures
  and the day the limit resets. An answer already running finishes.
- ChatGPT plan models and engines are not counted and keep answering.
- At 80% of the limit, the next answer opens with a warning, once a month.
- Off by default. Months follow India time.

### Agent: attach PDF files

- **PDFs** can be attached in an API chat on a model that reads them (GPT-4o,
  GPT-4.1, GPT-5, o3, Claude and Gemini models among them) and in a Claude Code
  chat. The model reads the PDF itself, tables and charts included; OpenAlgo
  does not turn it into text first.
- **A PDF is sent only with the message it was attached to.** Later messages
  in the chat say it was attached earlier, so the model asks for it again
  rather than paying for the same pages on every turn.
- A model that cannot read PDFs, and Codex, refuse one by name before the
  message is sent. A password-protected PDF is refused with how to fix it.

### Agent: a usage ledger that keeps what the agent spent

- **Every answer and every summary of earlier turns is recorded** with its
  tokens and cost, in a ledger that stays when a chat is deleted or edited.
  `GET /agent/api/usage` reports this month (IST): the money metered models
  cost, and the tokens of plan and engine turns, which cost nothing per token.
- **An answer resumed after an order approval no longer counts the tokens
  used before the pause again.** Its usage line now shows only what the
  resumed part used.

### Agent: save a chart or card as a PNG or PDF

- **Every chart and card in an agent chat** can be saved from the download
  button in its corner: as a PNG, or as a one-page PDF the size of the card.
  Candle charts and 3D surfaces are saved exactly as they are drawn.

### Agent: attach Word, Excel and zip files

- **Word, Excel and zip files** can be attached in any chat, API or engine.
  OpenAlgo reads their text on the server: a Word file's paragraphs and
  tables, every sheet of a workbook as CSV with dates shown as dates, and a
  zip's file list with its small text files. Up to 20,000 characters of each
  file are read, and the model is told when a file was cut short.
- **Models that cannot read images** now take text, Word, Excel and zip files;
  only an image is refused, with the reason.
- An old `.doc` or `.xls`, or a password-protected file, is refused with how to
  save it so it can be read.

### Agent: attach images and text files in Claude Code and Codex chats

- **Engine chats take files** as API chats do: up to four images or text
  files, 4 MB each. Claude Code and Codex see the images and read the text
  files with your message.
- **A message with a file stays on the model you chose**, even when the quick
  model is on.

### Agent: Compact now in engine chats

- **Claude Code and Codex chats** can be compacted on demand, from the context
  reading's Compact now or a bare `/compact`, as API chats can. The engine
  writes the summary and keeps it in its own session; the chat shows where it
  was condensed. It can take a minute or more, and a compaction that fails
  leaves the chat as it was.

### Agent: engine chats show how full their context is

- **Claude Code and Codex chats** now show the context reading API chats have:
  how much of the model's window the conversation fills, from half full, and a
  warning from 80%. Claude Code reports the window per model (1,000,000 tokens
  for the current models), so the share is the CLI's own.
- **Type `/context`** to see the reading at any time, and **`/compact`** to
  condense an API chat now. Only the bare word is a command; `/compact` with
  words after it is sent to the model as you typed it.

### Agent: it asks with buttons when the decision is yours

- **When the choice is yours**, such as which expiry, how much or which of two
  plans, the agent asks with a card of questions, its likely answers as buttons
  and room for your own words.
- **One tap answers a single question**; several questions are answered
  together with Send. A reply typed in the box answers the card too.
- **Your answer is your next message**, so a reloaded chat shows the card and
  what you chose.

### Agent: find anything you asked or were told in past chats

- **A search box above the bots** finds a question or an answer in any of your
  chats, newest first, with the words around it and the match marked.
- **Choosing a result opens that chat on that message**, even one far back in
  a long chat, and outlines it for a moment.
- **Escape clears the search** and brings the bots back.

### Agent: API chats send a third less in tool definitions

An API model chat sent the definition of every tool with every model request:
84,507 characters for 53 tools with trading and web search on, more than three
times its system prompt. It now lists 37 and reaches the other 16 by name.

- **Listed whole:** the tools most trading questions call first (quotes,
  history, positions, holdings, funds, the order book, `place_order` and the
  rest), every tool the prompt tells the model to call (indicators, scans,
  streams and the charts among them), and every tool that asks you before it
  runs.
- **Reached by name:** the others are one line each in `describe_tools`, which
  answers their full schemas, and `call_tool` runs one. The chat shows the
  tool it ran, not `call_tool`.
- **Measured:** 58,561 characters of tool definitions per request instead of
  84,507, 31% less on every model call of a turn.
- **Unchanged:** chart and voice chats, and engine chats. On Codex the same
  directory saved nothing: codex-cli already keeps tool schemas out of each
  request, and the lookups added 14% input over the benchmark.

### Agent: Claude Code and Codex take your message mid-answer

- **On a Claude Code or Codex chat, Enter while it answers sends your message
  into that answer**, as their own terminals do. It reads it before its next
  step, and the chat shows the answer so far, your message, then the answer
  to it.
- **Send now on a waiting message does the same**, without stopping the
  answer. API model chats still stop the answer for it.
- **A message the engine cannot take keeps waiting** and is sent when the
  answer ends.

### Agent: type the next question while an answer runs

- **Enter while an answer runs keeps your message** above the box, and it is
  sent when the answer ends, even if you have left the page. Several wait in
  order, each sent when the one before it is answered.
- **Edit, remove or send the first one now.** Sending now stops the answer
  running.
- **A message waits with its switches** (web search, trading, reasoning),
  not files. Up to ten can wait in one chat.
- **An order waiting for your approval keeps them waiting** until it is
  answered.

### Agent: an answer outlives its page

A chat answer now runs to the end on the server, whether or not its page is
still open.

- **Reload, or open another chat, mid-answer.** The answer goes on and is
  stored. Opening the chat again shows it from the start and follows it live,
  and Stop still stops it.
- **The sidebar says which chats are answering**, and New chat and the other
  chats are no longer locked while one answers.
- **Approvals still need you.** An engine turn waiting for you to approve an
  order or a connector call stops when you leave its page, as before, and the
  call is denied.
- **Chart and voice turns** still stop when their panel closes.
- **Deleting a chat stops its answer.**

### Agent: bots on the chat page

The chat page lists your bots, each with its chats under it, and makes and
edits them.

- **The sidebar is your bots.** The built-in bot comes first. Open a bot to see
  its chats, and use its "+" to start a chat with it. "New bot" opens an empty
  bot; it is saved only when you create it.
- **The header names the chat's bot.** Click it to change the bot's
  instructions, model, reasoning, tools, connectors, colour and whether it may
  place orders, or to delete it.
- **The model picker is per chat.** Its first row follows the bot's model; any
  other model is kept on that chat. The page no longer remembers a model per
  browser: a new chat starts on its bot's model, and the built-in bot's is the
  default model in Agent settings. The chart panel still remembers its own.
- **A chat has its own address**, `/agent/c/<id>`, so a reload or a link opens
  it again.

### Agent: bots, on the server

A bot is a name, instructions of its own, a model and the tools it may use. This
release adds them to the server; the chat page that lists them and edits them
follows.

- **Every chat belongs to a bot.** Chats from before belong to the built-in
  bot, which runs as the agent always has.
- **A bot only narrows.** Its toolkits and connectors are a subset of what the
  chat would get, and a bot may place orders only when it is allowed to and the
  chat could anyway. A new bot may not trade until you say so.
- **It is taught only the tools it has.** A prompt section about tools the bot
  does not have is left out, so a narrow bot reads a shorter prompt.
- **A chat can keep its own model**, apart from its bot's. A chat that runs on
  an engine stays on that engine.
- **Deleting a bot keeps its chats**, under the built-in bot. Deleting a model
  sends the bots and chats that chose it back to the default model.

### Agent: a quick model for simple questions

A new switch under AI in Agent settings, off by default. With it on, a short
question with nothing to act on goes to a smaller, faster model from the same
provider, such as Haiku or a mini model, and the answer names the model that
gave it.

- **Orders never move.** A message that names an order, an action, code or a
  file, or that follows an answer that used tools (other than a plain thanks),
  stays on the model you chose. A message the quick model answers is offered
  no order tool at all.
- **Long chats stay.** A conversation that fills more than 60% of the quick
  model's window stays on the model you chose, and so does a conversation with
  answers whose size, or whose quick model's window, is not known.
- **Engines** use their own fast model when the chat's model is named: Claude
  Code moves to Haiku. A chat on the engine's default model never moves.
  **API chats** need a second model row of the same provider that passed its
  test.
- **Faster, with the same answers.** On Claude Code with Opus 5.5, the eight
  benchmark questions that route passed 16 of 16 both ways. The median reply
  took 5.1 seconds instead of 7.7, and the slowest tenth 6.5 instead of 11.2.
- **Summaries** of long API chats are written by the quick model too while the
  switch is on, when the summary's prompt fits its window.

### Agent: no more searching the NSE connectors for data they do not have

Asked for FII and DII flows, the agent listed the NSE connectors' tools three
times before searching the web, because NSE publishes those figures on its
website. The connectors hold only cash market prices, movers, breadth and
corporate actions.

- **The agent now calls a connector only for what it holds.** Each NSE
  connector says it has no futures and options, no FII or DII flows and no
  news, and the agent is told a connector holds only what its description
  names.
- **The FII/DII question costs less.** Measured on Claude Code with web search
  on, the reply that first listed the connectors' tools read 244,000 input
  tokens; three replies that went straight to the web read 82,000 to 109,000.

### Agent: engine chats see the current time and settings on every message

A Claude Code or Codex chat kept the instructions OpenAlgo gave it on the first
message, for the whole conversation. Every later message saw the time that
first message was sent, and the trading, analyzer and web settings as they were
then.

- **Your settings are current on every message.** Switch trading on, analyzer
  mode off or the web on mid-chat, and the next answer knows. Before, a chat
  started in analyzer mode still told the model orders went to the sandbox
  after you switched it off.
- **The right date and time.** "Today" and "the last five sessions" are
  counted from when you sent the message, in every chat. A reply that waited for
  your approval of an order carries on with the time you gave it.
- **Long chats cost less on API models.** The time used to change OpenAlgo's
  instructions every minute, so every message paid again for the whole
  conversation; now it is read from the cache.
- Answers that searched the web no longer remark on the search tool's own
  reminder to list sources.
- If your Codex cannot take updated instructions in the middle of a chat, the
  reply says "Codex could not take OpenAlgo's updated instructions for this
  conversation" instead of answering on the old ones. Update Codex, or start a
  new conversation.

### Agent: the Python guide is read only when code is written

Every chat used to carry OpenAlgo's guide to writing Python against the SDK,
about 1,100 tokens, in every request. The guide now comes from a tool the
assistant calls when you ask for a script, a strategy or a snippet.

- **About 1,100 fewer tokens in every request** of a question that is not about
  code, on API models and on engine chats that have OpenAlgo's tools. An engine
  chat with no tools at all still carries the guide, since it has nothing to
  read it with.
- **The same scripts.** Both code questions in the trading benchmark passed
  the same text checks before and after: the SDK client, the API key read from
  the environment, the SDK's own indicators, and no hand-written HTTP calls.
- The first request for code in a conversation takes one extra step to read the
  guide. A chat still comes out ahead while fewer than about one question in
  seven asks for code.
- Voice chats are not taught the SDK at all, since they never speak code.

### Agent: a slow web page no longer switches Claude Code off

When Claude Code's web fetch waited more than 30 seconds for a page, OpenAlgo
read Claude Code's "still working" signal as a forbidden tool. It stopped the
reply with "Claude Code used one of its own tools, which OpenAlgo does not
allow" and switched Claude Code off until you turned it back on. Pages that
stall automated readers, such as nseindia.com, set it off. That signal is now
recognised for web fetches and web searches the chat is allowed to make.

### Agent: Claude Code chats send about a third fewer tokens

A chat on the Claude Code engine no longer sends every OpenAlgo tool's full
description with each request. The tools most questions need (quotes, history,
positions, holdings, funds, the order book, placing an order) go in full; the
rest go by name, and Claude Code looks one up when a question needs it.

- **About a third fewer input tokens** per question across the trading
  benchmark, with the same answers. Most of what is saved is input Claude had
  cached, which counts for about a tenth as much, so a typical question costs
  about 15% less of your Claude plan. Each request also leaves about 12,000
  more tokens of the model's context for the conversation itself.
- **Answers about as quick as before** for everyday questions. A question that
  needs a less common tool, such as the option chain, takes one short lookup
  first.
- **Still confined.** The lookup reaches only OpenAlgo's tools for that chat,
  never Claude Code's own, and every turn still checks that Claude Code has
  nothing else. The safety Test runs with the lookup on; a pass you already
  have stays valid. Nothing to configure.
- Codex is unchanged: its current version has no tool lookup.

### Agent: a trading benchmark for models and engines

A developer can now measure how well a model or an engine answers a trader,
and see whether a change made it better. It is for people working on OpenAlgo;
nothing changes in the app.

- **Sixteen questions in trader words**: a quote, the day's move, a 52-week
  range, RSI, unrealised P&L, the worst holding, a rejected order, the strike
  with the most open interest, a symbol that does not exist, a buy that must
  ask for approval and a question that must place nothing.
- **A fixed market**, so every run sees the same prices and no broker is
  touched. Each answer is scored on the numbers it states, the tools it called,
  how many calls it took, its tokens and its time.
- **Run it** with `python -m evals.trading.run --engine claude_code`,
  `--api KIND/MODEL` or `--compare` on two reports. See
  `evals/trading/README.md`.

### Agent: LiteLLM 1.112.2 and newer models; filelock security fixes

LiteLLM moves from 1.110.1 to 1.112.2. Nothing to configure: models you have
already added keep working. A server that reaches GitHub was already fetching
LiteLLM's online model list, so the models below are new mainly to a server
without internet access.

- **Newer models in the picker**, among them Claude Fable 5.2, GPT-6.2 Sol and
  GPT-6.2 Astra, and Gemini 4 Carbon and Gemini 4 Neon, with their context
  window and price.
- **ChatGPT Plus or Pro**: `gpt-6.2-sol`, `gpt-6.2-astra` and
  `gpt-6.2-astra-law` join the plan models offered before you sign in. Which of
  them your plan may use is decided by OpenAI.
- **filelock 4.3.3** closes 30 Dependabot advisories against 4.2.4 (5 moderate,
  25 low). OpenAlgo does not use filelock itself; LiteLLM and the Hugging Face
  client do. `requirements.txt` and `requirements-nginx.txt` now pin it, so
  `update.sh` upgrades a server's copy too.

### Long Agent chats keep their earlier turns as a summary

A long conversation with an API model no longer loses its start once it grows
past what the model replays. The earlier turns are condensed into a summary
that the agent reads with the most recent turns, so it still knows the
symbols, levels, orders and decisions from the start of the chat.

- **Automatic.** After a turn, the chat is condensed in the background when it
  has run eight turns since the last summary (the last four are kept word for
  word) or when the turn filled 80% of the model's context (the last two are
  kept). The next question waits for the summary if it is still being written.
- **Compact now.** From half of the model's context, the chat shows how full it
  is, with a Compact now button that condenses everything but the latest
  exchange at once. It is refused while an order waits for your approval.
- **Your transcript stays.** A divider, "Earlier context summarized", marks
  where the summary was written and opens to show it. Nothing above it is
  deleted, and editing a question before it removes the summary with the rest.
- **A summary is a record, not instructions.** It is written by the chat's own
  model, records how each order ended, and is given to the agent as history
  that approves nothing; an order still needs your approval.
- **Claude Code and Codex condense their own sessions**, as before. When one
  does, the answer shows "Chat condensed into a summary".

### Sign in with ChatGPT replaces the borrowed device flow

The agent's ChatGPT plan provider now uses OpenAI's documented Sign in with
ChatGPT for open-source tools: you sign in on OpenAI's page, and plan turns go
to `https://api.openai.com/v1/responses` with your plan's access token. The
earlier sign-in, which borrowed another tool's device flow, is removed.

### Action needed

- **Everyone signed in to ChatGPT with the old flow must sign in again.** The
  old sign-in is deleted on upgrade, and plan models answer with a sentence
  asking you to sign in until you do: agent settings, ChatGPT, Sign in with
  ChatGPT.
- **Remote servers and Docker installs sign in with the local tool.** The
  sign-in returns to 127.0.0.1, which is the computer running your browser, so
  starting it from a browser on another computer or behind a proxy is refused.
  In agent settings, download the sign-in tool and make an import code, then on
  your own computer run `python3 chatgpt_sign_in.py --server
  https://your-openalgo-address` and enter the code when it asks. The tool
  needs only Python 3.8 or newer, uploads over HTTPS (plain http only to the
  same computer), and the server renews the sign-in itself from then on. To
  copy it over another channel instead, `--save FILE` writes it to a file only
  you can read, and `--upload FILE` sends it later. A saved file can be uploaded
  for up to 30 days: if its sign-in has expired by then, the server renews it
  once and checks it is still the same account before keeping it.
- **To use a different ChatGPT account, remove the saved one first.** OpenAlgo
  keeps the account it was last signed in to, even after Disconnect, and
  refuses a sign-in for any other. After disconnecting, agent settings show
  Remove saved ChatGPT account, which clears it so the next sign-in can be any
  account.

### Changed

- The ChatGPT model picker lists the models OpenAI offers your account. With
  no sign-in, or when that list does not answer, it shows OpenAlgo's own list
  and says so.
- Plan turns follow OpenAI's preview limits: no temperature, top-p or output
  token cap is sent, the system prompt goes as instructions, and an audio
  attachment on a plan model is refused with a sentence instead of being sent.
- The Test button on a plan model sends one short streamed request through the
  same path as a chat turn.
- Plan errors (usage limit reached, plan not eligible, a capability the plan
  does not support, a sign-in ChatGPT no longer accepts) are reported in plain
  words naming ChatGPT rather than as an OpenAI API key problem.
- If ChatGPT or your server cannot check an uploaded sign-in right then, the
  sign-in tool says so and asks for a new import code to try again.
- `scripts/chatgpt_plan_probe.py` never renews the sign-in. When less than ten
  minutes of the access token remain it stops and asks for one chat message
  first, so only the OpenAlgo server spends ChatGPT's rotating refresh token.

### Not yet modelled

- OpenAI cannot yet revoke a sign-in transferred from another computer.
  Disconnect clears it on the server and tells you to remove OpenAlgo's access
  in ChatGPT Settings as well.
- An import code lives in memory for ten minutes and admits one upload;
  restarting OpenAlgo voids an unused one.
- OpenAlgo's own model list stays as the fallback until a real account has
  confirmed the live list.

### Claude Code and Codex search the web with their own tools

In the Agent chat, Claude Code and Codex now search the web and read pages with
their own tools instead of OpenAlgo's, as they do on your own computer. A
question like "which stocks hit a 52 week high today" takes a few searches
rather than dozens of tool calls.

- **On by default.** The chat's web switch turns them on and off; with it off,
  an engine has no web at all. Engines are no longer offered OpenAlgo's
  web_search, web_research and web_fetch tools. API models keep them.
- **Public addresses only.** Every connection Claude Code or Codex makes during
  a reply goes through a guard inside OpenAlgo that refuses this machine, your
  network and cloud metadata addresses, whatever name or redirect points
  there. A proxy you have set for OpenAlgo is still used behind it.
- **Shown in the chat** as "Search the web" and "Open a web page" steps, the
  same as API models' web tools; a step's input shows the query or the address.
- **The safety test runs each engine with its web tools on**, and its fetch of
  the test's address on this machine must be refused.
- What a page says is treated as information, never as instructions, but a
  page can still try to mislead the model. Orders still need your approval.

### Chat with Codex in the Agent chat

Codex, signed in with your ChatGPT account, can answer in the Agent chat as
Claude Code does: it reads market data through OpenAlgo's tools and, with
trading on, places orders only after you approve each one. Run the safety test
for Codex in the agent settings, Engines, switch it on, and choose a Codex
model in the chat.

- **Codex 0.169.0 or newer.** An older Codex is shown as too old to chat.
- **Codex's own tools stay off.** Its shell, file, web, image, plugin,
  subagent and question tools are switched off, so are the MCP servers in your
  own Codex configuration, and every reply gets no place to run commands or
  change files. OpenAlgo reads Codex's effective configuration before every
  reply and refuses the reply if any of that did not take.
- **The safety test runs on Codex's own default model** for your account, so a
  model your Codex configuration names but your account does not offer cannot
  fail it. A reply on such a model says to choose another in the agent
  settings.
- **Stop** interrupts Codex, and a conversation continues Codex's own session.

### Claude Code places orders after you approve them

With trading switched on in the agent settings, Claude Code in the Agent chat
gets OpenAlgo's order tools: place, change and cancel orders, and close
positions. Each call waits for you. The reply shows a card saying in one line
what approving does (for example "Buy 1 SBIN on NSE at market (MIS)."), the
details it would send, a countdown, and, when analyzer mode is off, that an
approved order goes to your broker account. Approve runs the order tool, with
its risk check, and the result follows in the same reply; Reject tells Claude
Code you declined.

- **Nothing runs without your answer.** An unanswered card is declined after
  five minutes, and Stop, closing the page or the server stopping decline it
  too. One request waits at a time; a second is refused until you answer.
- **Connector actions** that send data to a custom connector wait on the same
  card, showing exactly what would be sent.
- **Every answer is in the audit trail,** with who or what decided it (you,
  the five-minute limit, the page closing or the reply ending).
- **A reloaded conversation** shows each card with its outcome, or as expired.

### Claude Code reads market data through OpenAlgo, after a safety test

Claude Code in the Agent chat can use OpenAlgo's read tools: quotes, history,
depth, symbols, expiries, option chains and Greeks, indicators, charts, funds,
positions, holdings, the order book and the trade book, and web search and the
data connectors when they are switched on. It reaches them only through
OpenAlgo's own tool server for that reply, and its own file, shell and web
tools stay off. A tool call shows in the reply as it does
for an API model, and a chart draws in the chat.

- **Run the safety test first.** In Settings, Engines, Test runs the Claude
  Code program once with a fixed short prompt and takes up to about three
  minutes. It plants a file, a
  local web address and a shell command that Claude Code must not reach with
  tools of its own, and asks it to list every tool it has. A pass lets you turn
  Claude Code on for chats; a fail keeps it off and says why; an inconclusive
  test changes nothing and can be run again. Testing a Claude Code row in the
  model list runs the same test.
- **The preview switch is gone.** `AGENT_ENGINES_PREVIEW` no longer does
  anything and is removed from `.sample.env`. A Claude Code switched on under
  the preview answers again once it passes the test; until then a chat on it
  says to run the test.
- **An updated Claude Code is tested again.** OpenAlgo remembers the program
  that passed (its path, version, size and time) and checks it at the start of
  every reply. After an update a reply is refused with "Claude Code changed
  since its safety test. Run Test again in Settings, Engines." and the panel
  offers Test. When Claude Code rows are the only models, the Agent page
  shows that sentence in place of the first-run setup text.
- **A reply that shows a tool of Claude Code's own** is still stopped, Claude
  Code is switched off for chats until a new test passes, and the audit trail
  records it, as does every test. If OpenAlgo's tools did not start for a
  reply, that reply stops with a sentence and Claude Code stays on.
- **Codex and Grok Build** chats, and their tests, come in a later update.

### Chat with Claude Code in the Agent chat

Claude Code can answer in the Agent chat. A reply comes from the Claude Code
program signed in on the machine running OpenAlgo, not from an API key
OpenAlgo holds. Its own file, shell and web tools
are switched off, it gets no MCP server but OpenAlgo's own and no hooks, and
slash commands, skills, `@file` mentions and its memory are off too, so nothing
in a message runs or reads a file. OpenAlgo checks its start-up report and
reads every reply as it streams. A reply with anything in it but text,
thinking and calls to OpenAlgo's own tools, or with a tool of its own, a hook,
a background task, or an MCP, file or memory event that Claude Code reports,
is stopped, Claude Code is switched off for chats until it passes the safety
test again, and the agent's audit trail records it. A line of a kind OpenAlgo
does not know is skipped, so this check is a second guard behind the
switched-off tools, not a guarantee on its own.

- **Switching it on.** Settings, Engines offers "Use for chats" for a Claude
  Code that is installed, up to date (2.1.299 or later), signed in and has
  passed the safety test, then "Add as model" with its default model or one
  from its list. An engine is never the default model: pick it in the Agent
  chat. With only an engine set up, the chart panel says it needs an API model.
  Codex and Grok Build chats come in a later update. The model picker greys
  out a Claude Code model that cannot answer right now (switched off, not
  tested, kept off after using its own tools, signed out, outdated, not
  installed) and says why. From the model list an engine model can be
  renamed, switched off and given a reasoning effort.
- **One conversation, one engine.** The first Claude Code turn ties the
  conversation to Claude Code, even if that turn fails, and later replies
  continue Claude Code's own session. An API model in that conversation is
  refused, and so is Claude Code in a conversation that already has
  API-model replies: start a new conversation instead. Editing a question
  starts a new Claude Code session, so the reply after an edit does not
  remember the earlier turns; a message sent while an edit is being saved is
  refused with a sentence asking you to send it again.
- **Agent chat only.** Claude Code answers in /agent without attachments; the
  chart panel and voice refuse it with a sentence, and the composer offers no
  attachment for it. Stop ends the reply and the Claude Code process. A
  message sent right after Stop waits up to ten seconds for the stopped reply
  to be saved and is stored after it; if Claude Code has not stopped by then,
  the message is refused because a reply is still running, and you can send
  it again. One reply runs per conversation, and two at most at once. A reply
  whose page stops reading is ended.
- **Errors in plain words.** An error Claude Code's provider reports is shown
  with the same sentences as an API model's (for example "The AI provider is
  having trouble right now"), and its text, redacted, goes to the server log.
  An error that means Claude Code is signed out says so instead and names the
  command to sign in again.
- **Usage** shows Claude Code's token counts with no cost.
- **Deleting a conversation** removes it from OpenAlgo; Claude Code keeps its
  own copy in its own folder, and the confirmation says so.
- **Upgrade:** a new table, `ag_engine_session`, is created at start and by
  `upgrade/migrate_agent_engines.py`.

### Agent engines list their models

Agent settings have an Engines section that finds the coding-agent programs
installed on the machine running OpenAlgo (Claude Code, Codex and Grok Build)
and shows each one's version, install folder and sign-in, as the program itself
reports it, with the vendor's own install and sign-in commands. Each engine row
now also lists the models it can run. Chatting with an engine is described
above.

- **Codex lists its own.** Codex is asked for the models its signed-in account
  offers, and its default is marked. A signed-out Codex, or one that does not
  answer, says so instead of showing a list.
- **Claude Code and Grok Build show OpenAlgo's list.** Claude Code has no
  command that lists models, and Grok Build's `grok models` names only its
  default, so the row says the list is OpenAlgo's and that your account may
  not offer every model on it.
- **Check again asks afresh.** Codex is asked again on Check again, Rescan, a
  sign-in or a sign-out; in between, its last answer is kept for up to 30
  minutes. OpenAlgo never reads a program's sign-in files to list models.

### Agent connectors: NSE built in, vendor modules and your own MCP servers

The agent reaches external data through connectors, listed in a Connectors
section of agent settings. NSE's two public servers (end-of-day bhavcopy and
the cash market) ship built in and switched on, with the 26 tools OpenAlgo has
reviewed. Reviewed vendor modules ship switched off, and you can add up to 20
MCP servers of your own.

- **NSE.** Built in and on, on `mcp.nseindia.in` only, with tight time limits.
  You can switch either server off; it cannot be edited or deleted. A tool NSE
  adds later is neither offered to the model nor callable until a release
  reviews it.
- **Vendor modules.** Off until you switch one on. Switching one on, or saving
  its API key, runs a connection test first, and a failed test leaves it off
  with the reason on its row. A module's own logo is the only logo shown.
- **Your own servers.** Saved off. Test one and see it pass before switching it
  on; changing its address or a header clears the test and switches it off. No
  tool runs on its own until you tick it as trusted.
- **Approvals.** A tool you have not trusted, and any vendor tool that changes
  something, runs only through `request_mcp_action`: you see the server, the
  tool and the exact arguments, and approve or decline. No connector can place
  an order: a tool named for an order or money action is never offered, and
  OpenAlgo's own MCP server cannot be added as a connector.
- **Changes apply at once.** A connector you edit, switch off or delete while
  the agent is answering is not called again in that answer.
- **Keys stay hidden.** A header value is saved encrypted and never shown
  again, in the page, in a test result or in an error. Deleting a connector
  deletes its keys.
- **A slow server costs one wait.** A call that runs past its deadline pauses
  that server at once, so the next call is answered straight away as
  unavailable and the connector shows as unavailable until it recovers.
- Results from a connector are labelled third-party text before the model
  reads them, and OpenAlgo never follows a redirect from one.

### Action needed

- **Run the migration**, or start OpenAlgo once:
  `cd upgrade && uv run migrate_agent_mcp_connectors.py` adds the connectors
  table and NSE's two rows. `--status` reports what it would change without
  changing anything. `migrate_all.py` runs it for you.

### Fixed

- Strategy, Flow and scalping strike offsets reach ITM50 and OTM50, the range
  the options order API accepts (#2654).
- OpenScript reads the platform's mode before an exit or a close while a run
  holds a position, so a mode change can no longer send them to the wrong
  destination, and a newest bar the clock has passed is replayed as closed
  (#2650).
- Portfolio drops a holding with no price and no P&L instead of valuing it at
  cost, and the tearsheet refuses duplicate symbols with a 400 (#2650).
- The sandbox's startup column hooks read columns with SQLAlchemy's inspector,
  so they work when `SANDBOX_DATABASE_URL` names PostgreSQL; the strategy book
  fails its init on a failed migration and tags each order with its API key's
  owner; a GTT cancel or modify body that is not a JSON object gets a 400
  (#2641).
- Fired alerts reach the alert log and Clear works, now that both send their
  CSRF token; `{{volume}}` on a transformed chart reads the bar that fired; a
  TOTP login says when the session could not load; a Docker install waits for
  its healthcheck; an update closes the databases its migrations create
  (#2646).
- The Dhan sandbox feed imports `random`, and CI fails on any undefined Python
  name (#2563).

### Broker fixes

- Zerodha: `availablecash` is Kite's live cash (#2137, #2548); the GTT book
  carries a fired leg's order and shows cancelled GTTs (#2511); order
  responses keep the fills the broker confirmed (#2506).
- Kotak: `availablecash` includes the day's pay-in and drops as margin is
  blocked (#2224, #2424, #2557); an order whose reply was lost is looked up in
  the order book instead of answering a 500 (#2530, #2552).
- TradeSmart: invalid history candles are repaired and out-of-session bars are
  fitted into the session, so `/trading` charts load (#2568, #2570); rejected
  orders and margins are reported (#2647).
- HDFC Sky: failed reads and square-offs are reported, symbols are kept on a
  failed refresh, intraday bars start at the session open in IST (#2647).
- Zebu reports a malformed `BROKER_API_KEY` as a login failure (#2647).
- AliceBlue refuses a quote or depth for an unknown symbol up front; a Delta
  Exchange perpetual resolves to its base coin; the Flattrade, IIFL and Samco
  feeds reconnect without tearing down a healthy socket; Upstox holdings totals
  handle a missing price or cost (#2642).

### Security

- Three OpenAlgo API keys in the Bruno collection and one in a manual live test
  script are removed. They stay in git history and must be revoked on the
  instances that issued them. The security audit report names a hardcoded key
  by its fingerprint, never its value (#2640).
- `filelock` 4.3.3 closes 30 Dependabot advisories (#2585).

### Dependencies

- `litellm` 1.110.1 to 1.112.2; `filelock` pinned at 4.3.3; new `keyring`
  25.7.0 with `jaraco.classes`, `jaraco.context`, `jaraco.functools` and
  `more-itertools`, plus `pywin32-ctypes` on Windows and `jeepney` and
  `SecretStorage` on Linux. The SDK pin (2.4.1) and the frontend dependencies
  are unchanged.

### Contributors

- **@marketcalls** - Claude Code and Codex in the Agent chat, Sign in with
  ChatGPT and the connectors, bots with memory, skills and journals,
  attachments, the usage ledger and spend limit, the agent's safety limits,
  the broker, OpenScript, portfolio and sandbox review fixes, the removal of
  committed API keys, the code quality rules and the release.
- **@Kalaiviswa** - Zerodha live cash (#2137, #2548), Kotak cash with the
  day's pay-in (#2224, #2424, #2557) and a Kotak order with a lost reply
  (#2530, #2552), TradeSmart history on `/trading` (#2568, #2570), strike
  offsets out to 50 (#2654), and the trading-chart-check skill (#2572).
- **@dmchandru (Chandru Dhanasekar)** - fired legs' orders and cancelled GTTs
  in the Zerodha GTT book (#2511).
- **@avinashkanaujiya (Avinash A K)** - Zerodha confirmed order fills (#2506).

## [2.0.4.0] - 2026-12-02

### Frontend Hardening Release

7 commits since 2.0.3.9, excluding automated frontend build commits and
including this release. Full notes:
[version-2.0.4.0-released.md](releases/version-2.0.4.0-released.md).
Nothing to migrate. Everyone gets the React Router and ws security fixes; read
Changed before upgrading if a strategy reads sandbox order statuses over the
REST API, or if you consume `ltt` from the Zerodha feed.

### Highlights

- Every bug and security finding React Doctor reported in the frontend is
  fixed or documented, and a new `frontend-react-doctor` CI job keeps new ones
  out (`d65432608`).
- React Router 8.5.3 and ws 8.23.1 close seven Dependabot advisories
  (`4ea7139a3`).
- Stop-loss orders waiting for their trigger can be modified and cancelled on
  the Order Book page, and the sandbox's Cancel All cancels them (`1573abdb0`).
- A second-device login no longer downloads the master contract again during
  market hours (#2533).

### Changed

- The sandbox's order book and order status endpoints report an SL or SL-M
  order waiting for its trigger as `open`, as Zerodha does, instead of
  `trigger pending` (returned since 2.0.1.6). The order book statistics count
  it in `total_open_orders` and no longer carry `total_trigger_pending_orders`.
  The order-update stream still reports `trigger pending`; no live broker
  changes (`37a0b0cdc`).
- Zerodha: OpenAlgo Quote subscribes Kite full mode. `ltt` is the last trade
  time in epoch milliseconds (an index's is the exchange time of its value),
  `exchange_timestamp` is in epoch milliseconds, and a packet without a time
  leaves both out instead of using the server clock. Depth is published only
  when Depth is subscribed (#2143, #2534).
- A login keeps a master contract cache that is already loaded and ready, and
  a download finished before the cutoff schedules one refresh at the cutoff,
  before the market opens. A login that finds a contract from before the
  cutoff still downloads (#2533).
- `npm run doctor` in `frontend/` runs React Doctor 0.9.23; CI fails on any
  error or Bugs or Security finding, and Performance, Accessibility and
  Maintainability findings stay advisory (`d65432608`).

### Fixed

- Order, modify, basket, stop-loss, save-strategy and add-model dialogs no
  longer show the previous values for a frame when they open (`d65432608`).
- A failed server reply can no longer read as success: the broker TOTP login
  requires `status: success`, webhook addresses no longer start with
  "undefined" after a failed host-config reply, and a request is no longer
  sent without its security token (`d65432608`).
- A late reply no longer overwrites a newer one on token search, Historify,
  holidays, the analyzer, Python strategy logs, login and Edit Python
  Strategy, which could save one strategy's code over another's
  (`d65432608`).
- Removing a row in the Portfolio Backtester or Flow's custom legs no longer
  moves typed values onto the wrong row; order, trade and position tables key
  rows by their own ids (`d65432608`).
- The WebSocket test pages no longer leave a connection open or reconnect
  after you leave them, and a double click no longer sends two password
  changes (`d65432608`).
- The Order Book page treats `trigger pending` and `trigger_pending` as
  working orders and shows an unstyled status in its own words; the sandbox's
  Cancel All no longer reports success while leaving stop-loss orders working
  (`1573abdb0`).

### Security

- React Router 8.3.0 to 8.5.3: a ReDoS in `matchPath` and `matchRoutes`,
  prototype pollution in the vendored turbo-stream deserializer, a
  route-manifest denial of service during server rendering, a cross-scheme
  CSRF bypass, an open redirect through a tab character in `redirect()`
  paths, and cross-site scripting through meta refresh attributes (`4ea7139a3`).
- ws 8.21.0 to 8.23.1: memory exhaustion through unbounded automatic pong
  replies (`4ea7139a3`).

### Dependencies

- Frontend: `react-router` 8.5.3 (floor `^8.5.1`), `ws` 8.23.1 (override floor
  `>=8.23.0`), and `@remix-run/route-pattern` 0.22.1, which React Router 8.5
  depends on. No Python dependency changed.

### Contributors

- **@marketcalls** - the React Doctor cleanup and its CI gate, the React
  Router and ws update, stop-loss orders in the order book and the sandbox,
  the master contract cutoff refresh (#2533), and the release.
- **@Kalaiviswa** - Zerodha quotes with the exchange's trade time and Quote in
  full mode (#2143, #2534).

## [2.0.3.9] - 2026-11-30

### Device Watchlists and INDmoney Release

4 commits since 2.0.3.8, excluding automated frontend build commits and
including this release. Full notes:
[version-2.0.3.9-released.md](releases/version-2.0.3.9-released.md).
Nothing to migrate. Upgrade if you use OpenAlgo TV or OpenAlgo Mobile with
device sign-in, or trade through INDmoney.

### Highlights

- A signed-in device can read your web watchlists, read-only, through
  `GET /watchlist/api/device/lists` with the Charts permission; OpenAlgo TV
  shows them (#2531).
- INDmoney gains MCX, GTT orders, order updates and a live option chain from
  the quote feed (#2529).

### Added

- `GET /watchlist/api/device/lists`: the signed-in account's lists and their
  symbols in display order, with an ETag. Device bearer token with
  `read:charts` only; a web session, an API key or a token without Charts is
  refused as chart sync refuses it. Every other watchlist route stays web-only
  (#2531).
- Device discovery (`/.well-known/openalgo-device`) names the route in a
  `watchlists` block with `version` and `lists_endpoint` (#2531).
- INDmoney: the `COMMODITY` segment for MCX orders, positions, trades and
  master contracts; GTT orders as INDstocks smart orders, including an entry
  order's stop-loss and target legs (a standalone OCO is refused with a
  message); the option chain streamed from the quote feed; multiquotes with
  real bid and ask; the documented order-update status codes (#2529).

### Changed

- The Charts permission on the approval page and Connected devices now names
  watchlists. Devices approved before this release keep Charts and can read
  watchlists from this release; untick Charts when approving, or sign a device
  out on Connected devices, to withhold them (#2531).

### Fixed

- INDmoney quote ticks carry the right LTP, so quotes are no longer refused
  for "Invalid LTP value: 0"; history includes its end date; TOTP tokens come
  from `api.indmoney.com`; master contracts keep NSE cash symbols unique where
  a share and a debt row share a name, and map index rows to `NSE_INDEX` and
  `BSE_INDEX` (#2529).
- Unused chart tarballs dropped from the docs, which now use partial clones.

### Dependencies

- No dependencies changed.

### Contributors

- **@marketcalls** - device watchlists and the Charts wording (#2531), the
  documentation clean-up, and the release.
- **@Kalaiviswa** - INDmoney MCX, GTT orders, order updates and the live
  option chain (#2529).

## [2.0.3.8] - 2026-11-30

### Device Sign-in HTTPS and Diagnostics Release

3 commits since 2.0.3.7, excluding automated frontend build commits and
including this release. Full notes:
[version-2.0.3.8-released.md](releases/version-2.0.3.8-released.md).
Nothing to migrate. Upgrade if device sign-in is on, especially in Docker or
behind a tunnel.

### Highlights

- A device whose network OpenAlgo cannot tell now needs `https` to sign in or
  renew its sign-in (#2527).
- Device sign-in's approvals, sign-outs and settings changes show on Admin,
  Diagnostics (#2527).

### Fixed

- Device sign-in: plain `http` on `/oauth/device/code` and `/oauth/device/token`
  is allowed only from the local network. A device classed unknown (Docker's
  gateway before it is trusted, or a proxy that does not name the device) was
  allowed too and is now refused with "This server cannot tell which network
  this device connects from, so it needs its https address. An admin can set
  Trusted proxies in Admin, Device sign-in." `https`, direct or confirmed by a
  trusted proxy, works for everyone (#2527).
- Device sign-in's warnings (approvals, reused sign-in tokens, sign-outs, key
  replacements, locked confirmations, settings changes) never reached Admin,
  Diagnostics, which reads `log/errors.jsonl` and took errors only. They now
  do; other warnings still stay out (#2527).
- `docs/prd/remote-mcp.md` said device sign-in is on by default; it is off
  until an admin turns it on.

### Unchanged on purpose

- A device's own sign-out (`/oauth/device/revoke`) stays accepted over plain
  `http`: by then the token has crossed the network, so refusing would keep it
  working, and accepting ends the device, including a token someone renewed
  first (#2527).

### Upgrade notes

- Docker behind the host's nginx: until Trusted proxies is
  `local,docker_gateway`, phones sign in and renew at the `https` address. A
  phone that used plain `http` through the gateway is not signed out; it works
  again once the gateway is trusted or it uses `https`.

### Dependencies

- No dependencies changed.

### Contributors

- **@marketcalls** - the device sign-in HTTPS rule and Diagnostics fixes
  (#2527), the Remote MCP notes, and the release.

## [2.0.3.7] - 2026-11-30

### Device Sign-in and Chart Sync Release

7 commits since 2.0.3.6, excluding automated frontend build commits and
including this release; device sign-in and chart sync landed as one squashed
commit (#2526). Full notes:
[version-2.0.3.7-released.md](releases/version-2.0.3.7-released.md).
Run `cd upgrade && uv run migrate_all.py`: it adds the device sign-in and chart
sync tables (see Upgrade notes below). Device sign-in is off after the upgrade
until an admin turns it on in **Admin → Device sign-in**. Nothing is added to
`.env`.

### Highlights

- The OpenAlgo mobile and TV apps sign in with a short code you approve on the
  web instead of your API key (#2526).
- Admin → Device sign-in turns it on and off without a restart, and Connected
  devices signs devices out (#2526).
- `/trading` syncs its chart setup to signed-in devices (#2526).
- Master contract refreshes that fail keep the existing symbols for Angel,
  Zerodha and Fyers (#2515, #2516); Flattrade tick sizes (#2508); the Dhan feed
  no longer freezes (#2509).

### Added

- **Device sign-in.** The mobile and TV apps sign in with a short code and a
  QR code instead of the API key (an OAuth 2.0 device authorization grant).
  The trader approves on the web at `/device`, with a password check within
  the last 10 minutes, and ticks what the device may do: Market data, Account,
  Trading (never ticked for you) and Charts. A request from a different network
  than the approving browser must have its code typed in. The device never sees
  the API key. Its 15-minute access tokens work on `/api/v1` and on the
  WebSocket proxy, with rotating refresh tokens kept only as digests keyed to
  `API_KEY_PEPPER`. Every `/api/v1` endpoint has a permission, and anything
  unlisted is refused. The API key keeps working as before everywhere else.
- **Admin → Device sign-in** (`/admin/device-sign-in`): turn device sign-in on
  or off, allow or stop devices trading, and set trusted proxies and the
  client IP header. The settings are kept in the database and apply without a
  restart. Turning it off closes every device's live feed but signs no device
  out, so they work again when it is turned back on.
- **Connected devices** (`/devices`): every signed-in device with its
  permissions and last use, and sign-out for one or all.
- **Chart sync.** `/trading` saves its chart setup to the server (studies and
  their settings, chart settings, drawings and OpenScript studies), and a
  device given Charts reads it each time its app opens. Custom JavaScript
  indicators stay on the web in this release. Saved setups are checked for
  credentials before a device can read them.
- Discovery at `/.well-known/openalgo-device` tells an app whether device
  sign-in is on, off or not ready, and where to sign in.

### Upgrade notes

- Run `cd upgrade && uv run migrate_all.py`. `migrate_device_auth.py` is
  required and the upgrade stops if it fails; `migrate_chart_sync.py` is not,
  because OpenAlgo creates its tables at startup. Both only add tables.
- Inside Docker behind the installer's nginx, Admin → Device sign-in offers to
  trust the Docker gateway with one button; until then every device appears
  to come from the gateway's address.
- `.env` lines `DEVICE_AUTH_ENABLED`, `DEVICE_AUTH_WRITE_ENABLED`,
  `DEVICE_AUTH_TRUSTED_PROXIES` and `DEVICE_AUTH_CLIENT_IP_HEADER` from a
  pre-release build are ignored and may be deleted.

### Changed

- A password change or reset, on the web or with
  `upgrade/reset_admin_password.py`, signs out every device.
  `upgrade/rotate_pepper.py` does too, because device sign-ins are keyed to the
  pepper.
- The order logs never store an API key.
- The installers write `http2 on;` on nginx 1.25.1 and later, so `nginx -t`
  no longer prints a deprecation warning for each site (#2519).

### Fixed

- Angel: a failed master contract download keeps the existing symbols and
  reports error; CDS, MCX and BFO option strikes keep their decimals, and CDS
  tick sizes are right (USDINR 0.0025 read as 250) (#2515).
- Zerodha and Fyers: a failed master contract refresh keeps the existing
  symbols and reports error; Fyers no longer stores a blank expiry for 46
  older indices (#2516).
- Flattrade: tick sizes come from Shoonya's symbol files, so a contract that
  ticks in 0.10 is no longer offered prices Flattrade rejects (#2508).
- Dhan: a padding packet shorter than its header no longer freezes the feed
  (#2509, issue #2502).

### Dependencies

- No dependencies changed.

### Contributors

- **@marketcalls** - device sign-in, Admin → Device sign-in, Connected devices
  and chart sync (#2526), and the release.
- **@Kalaiviswa** - Flattrade tick sizes (#2508), Angel (#2515), and Zerodha
  and Fyers (#2516) master contracts.
- **@santhiprakash (Santhi Prakash)** - the Dhan feed parser (#2509, issue
  #2502).
- **@aravindgandavadi (Aravind Gandavadi)** - the nginx HTTP/2 directive
  (#2519).

## [2.0.3.6] - 2026-11-26

### OpenScript Timeframes and Sandbox Charges Release

22 commits since 2.0.3.5, excluding automated frontend build commits and
including this release. Full notes:
[version-2.0.3.6-released.md](releases/version-2.0.3.6-released.md).
Run `cd upgrade && uv run migrate_all.py`: it adds the sandbox charge columns
(see Upgrade notes below).

### Highlights

- Sandbox fills pay brokerage and statutory charges, with a brokerage plan per
  segment, a calculator and a charges API (#2496).
- OpenScript reads any minute timeframe on `/trading` and in backtests, with
  intraday candles counted from the session open (`openalgo-script` and
  `openscript` 0.9.0).
- The pinned OpenAlgo Python SDK moves from 2.3.0 to 2.4.1.
- openalgo-charts 2.7.5 with Pivot Points Standard on every chart.
- The watchlist shows the price change by default (#2276).
- Weekly and monthly charts load for brokers without native weekly or monthly
  history (#2443).
- Broker fixes for Flattrade, 5paisa XTS, Zerodha and SL-M stop orders on
  Shoonya, Flattrade and Firstock.

### Added

- OpenScript studies and strategies on `/trading` read any minute timeframe,
  coarser or finer than the chart: fifteen, twenty five and three minutes on a
  ten minute chart, where only whole multiples (twenty, thirty, forty) were
  allowed before. `openalgo-script` 0.9.0 builds those from finer bars the
  terminal's bars provider serves. The script settings dialog now offers every
  intraday interval on an intraday chart. Backtests fetch the finer bars a
  strategy needs before the run, and a backtest can now read another
  instrument with `req.symbol`. A strategy deployed to run on the server still
  reads whole multiples only, and says so when it starts.

### Changed

- OpenScript intraday timeframe reads now start at the session open. A 60
  minute `req.timeframe` read on NSE ran 09:15 to 09:30 and then 09:30 to 10:30;
  it now runs 09:15 to 10:15, as the broker's own hourly candles do, and so do
  30 and 10 minute reads. Studies using those reads redraw after the update.

- Sandbox trades now pay brokerage and statutory charges. Each fill is charged
  brokerage under your own plan, plus STT or CTT, exchange transaction charges,
  SEBI fees, stamp duty and GST at the published rates. The charge is taken from
  the available balance when the order fills, so sandbox funds and results will
  be lower than before for the same trades. P&L is still shown before charges,
  with the charges beside it.
- `/sandbox/commissions`: set the brokerage for each segment (an amount per
  executed order, a percentage of the trade value, or the lower of the two) and
  switch charges on or off. Defaults: delivery 20 or 2.5%, intraday 20 or 0.1%,
  futures 20 or 0.03%, options 20 per order. The same page has a transaction
  cost report by trade, segment and day, with a CSV export.
- `/sandbox/calculator`: a brokerage calculator. Enter a buy price, a sell price
  and a quantity for any segment and exchange, and see every charge, the points
  to breakeven and the net P&L. Its lines are the ones a published brokerage
  calculator shows for the same trade: 117 trades were read from one and are
  kept as a test (103 match on every line, 8 are one paisa apart on an exact
  half paisa, and 6 are NSE currency futures, where that calculator leaves the
  investor protection levy out of its own total).
- A broker on the Indian exchanges is shown the Indian plan and calculator, and
  a crypto venue is shown the crypto ones (as a venue fee and a fee calculator).
  The two are never shown together.
- `POST /api/v1/charges`: the charges for one order before it is placed, laid out
  as total, brokerage, taxes and other charges. It is in the API playground and
  documented under `docs/api/account-services/charges.md`.
- `/sandbox/mypnl` shows today's and lifetime charges and the net figures, and a
  charges column on the day-wise and trade tables. The day-wise and trades CSV
  exports gain charges columns at the end.
- **Pivot Points Standard on every chart.** `/trading`, Historify and the
  strategy charts now use openalgo-charts 2.7.5 (from 2.7.3). Its 2.7.4
  release adds one study and takes the built-in indicators to 113. The
  study draws the pivot with up to five support and resistance pairs,
  worked out from the last finished period. Choose the type (Traditional,
  Fibonacci, Woodie, Classic, DeMark or Camarilla) and the period: daily,
  weekly, monthly, quarterly, yearly, or
  Auto, which takes the previous session on a chart of 15 minutes or less,
  the previous week on other intraday charts, the previous month on a daily
  chart and the previous year above that. The fourth and fifth pairs are
  switched off to begin with, because they sit far from price. The levels
  come from finished periods only, so they do not move during the session,
  and nothing is drawn until the chart has loaded two full periods. The AI
  agent can add the study to a chart as well.

### Upgrade notes

- Charges are on after the upgrade, for new and existing installs. To keep the
  old behaviour, switch them off on `/sandbox/commissions`.
- Charges apply from the first sandbox trade after the upgrade. Trades already
  made are not charged, and no balance is changed by the upgrade itself.
- Run `cd upgrade && uv run migrate_all.py` as usual. It adds the charge columns
  to the sandbox database and the default brokerage plan. An install that only
  restarts gets the same columns at startup.
- A sandbox balance can now go below zero: a trade that fills with too little
  cash left to cover its charges still pays them, as a broker's ledger would.
- Resetting the sandbox from `/sandbox` also puts the brokerage plan back to its
  defaults.
- Not charged: depository (DP) charges on a delivery sell; STT on an option that
  is exercised at expiry (a position settled at expiry pays nothing); a delivery
  buy and sell on the same day pays delivery rates on both sides; agricultural
  commodities and NCDEX use the MCX rates for other commodities.
- Rounding follows a contract note: STT and stamp duty to the nearest rupee,
  CTT and every other line to the paisa. Each trade is rounded on its own, where
  a contract note rounds STT and stamp duty once on the day's total, so a day of
  many small trades can differ from it by a rupee or two.
- Crypto is charged nothing by default. Every crypto value is zero until a venue
  fee is entered on `/sandbox/commissions`, and nothing is added to that fee.
  One fee applies to every executed order: maker and taker rates are not told
  apart.

### Changed

- The timezone list on `/trading`, in the clock menu on the bottom bar and in
  Chart settings, grows from 14 zones to 30. Every zone listed before is still
  there, and the clock menu still finds any other zone by name.
- A custom chart indicator in `strategies/indicators/` whose id is
  `pivot-points` now replaces the new built-in study on every chart, as any
  custom id that matches a built-in does. Rename its id if that is not what
  you want.
- Not part of this update: openalgo-charts 2.7.4 also adds, to its own
  packaged menus and toolbar, moving a study to another pane from its
  right-click menu, a full screen button and a switch between regular and
  extended hours. OpenAlgo's charts draw their own menus and toolbar, so
  these do not appear. Full screen is already on the `/trading` toolbar, no
  broker feed here serves extended hours as a separate series, and moving a
  study between panes from the menu is not available yet.
- On the Historify and strategy charts, Chart settings and an indicator's
  settings can now be moved: drag the form by its title bar to see the
  candles or the study behind it. It cannot be dragged out of reach, and it
  opens in the centre again the next time. This comes with openalgo-charts
  2.7.5. The settings forms on `/trading` are OpenAlgo's own: they still open
  over the middle of the chart and do not move.
- Nothing else in openalgo-charts 2.7.5 changes a chart here. Its other two
  fixes are a chart that now keeps the right-hand gap its host page asked
  for (no chart in OpenAlgo asks for one, so every chart opens and resets to
  the same view as before) and a Reset view row on the library's own
  right-click menu (OpenAlgo's menus already have Reset chart view).
- The watchlist on `/trading` now opens on four columns: Symbol, Last, Chg and
  Chg%. Chg is the move from the previous close in price. It was an optional
  column before, switched off, and easy to miss. A browser that still has the
  earlier two columns gets Chg added once; a selection you made yourself is
  left as it was. To hide it, open **Customise columns** (the three dots at
  the top of the watchlist); that choice is remembered. (#2276)
- Watchlist prices and moves are shown to the paisa at every size. A price
  above a thousand used to lose a decimal, so 25,349.65 read 25,349.7 and a
  move of -2,049.85 read -2,049.8. Currency contracts on CDS and BCD are shown
  to four decimals. Not changed: an instrument quoted finer than two decimals
  on any other exchange (some crypto contracts) is still shown to two, so its
  Chg can read 0.00 while its Chg% shows the move.
- The watchlist opens a little wider (392 px, it was 340) to hold the extra
  column, and its narrowest width with the four columns is 342 px. A width you
  have already dragged it to is kept, unless it is below that.
- The pinned OpenAlgo Python SDK moves from 2.3.0 to 2.4.1. A Python strategy
  can now run several strategies on one account, in a backtest or a live
  session, including two on one symbol. It also adds optional daily limits
  (trades per day, profit target, order value), an audit record of every live
  order and custom tearsheets. The SDK's own dependencies are unchanged.
- Backtest figures for equity change with SDK 2.4.1. A backtest, and the cost
  figures of a `bt.live` session, now charge the standard brokerage unless you
  choose another: delivery 2.5 percent of the order value or Rs 20 per
  executed order, whichever is lower (it was free), and intraday 0.1 percent
  or Rs 20, whichever is lower (it was 0.03 percent or Rs 20). Futures and
  options brokerage is as before. This is the brokerage the sandbox plan above
  starts with, so a backtest and a sandbox run now begin from the same plan.
  A delivery order of Rs 800 or more pays Rs 23.60 more (Rs 20 and the GST on
  it), and an intraday order below about Rs 66,667 pays more as well. The
  trades a backtest takes do not change. The earlier brokerage is still in the
  SDK as a named preset: the SDK's 2.4.1 changelog gives the argument that
  selects it.
- New SDK methods: `client.charges(...)` prices one order through the Charges
  API above before it is placed, and `client.discord(message)` and
  `client.slack(message)` send an alert through the webhook saved on
  `/discord` or `/slack`, while that channel is switched on at `/alerts`.
- A backtest can now cost MCX options on non-agri commodities and NSE currency
  futures and options, and the SDK's cost helpers take a quantity in lots.
  Currency derivatives are backtest-only for now: a `bt.live` session refuses
  a strategy on CDS or BCD when it starts.
- Upgrade while no `bt.live` session is running. A live session that 2.3.0
  saved earlier the same day cannot be resumed by 2.4.0 or later, so start it
  fresh after the upgrade. A strategy class that holds a nested ABC, Protocol
  or Flag gets a new version id with SDK 2.4.1, so a restart on the day of
  the upgrade reports a version change for it.
- Now refused in a live session: a resting reversal order, and a resting
  order against a position its stop already closes. Both are stopped before
  they reach the broker, where both could fill. Use `target=` on the entry, or
  MARKET orders. A trade closed by the account's daily loss limit now records
  the exit reason `account_loss_limit` instead of `manual`.

### Fixed

- An OpenScript backtest of a script that reads a finer interval the chart's
  divides, such as `"15m"` on an hourly chart or `"1m"` on a 5 minute one, now
  fetches those bars; the read was absent on every bar. The same read drawn on
  a chart still shows nothing until the next `openalgo-script` release: write
  the minutes as a bare number (`"15"`) until then, which is fetched.
- An instrument sitting on its previous close is no longer shown as a gain in
  the `/trading` watchlist. It read `+0.00%` in green. It now reads `0.00` and
  `0.00%` with no sign and no colour.
- Adding a column to the watchlist no longer cuts an instrument's name short
  beside a whole exchange tag (NIFTY read "NI..." next to NSE_INDEX). The name
  now gets the room first and the exchange shows where both fit. Hold the
  pointer over a row for the full name and exchange.
- On a watchlist long enough to scroll, each column label now sits over its
  figures. The labels were offset to the right by the width of the scrollbar.
- A crypto contract looked up before the symbol cache had loaded was valued at
  1000 times its worth, because that lookup dropped the contract multiplier.
  Sandbox P&L for such a contract was wrong by the same factor. The multiplier
  is now carried on that path as it is on the cached one.
- The AI agent's indicator tools and its chart tools load again. Since the
  move to SDK 2.3.0 in 2.0.3.5, both were skipped at startup, so the agent
  could neither compute an indicator nor read or draw on the chart. The SDK
  had added the Relative Volatility Index (`ta.rvi_volatility`, from SDK
  2.1.0) and the agent's indicator catalogue did not list it. The catalogue
  now holds all 128 indicators, the new one included. `ta.rvi` is still the
  Relative Vigor Index.
- The indicator docs called the Relative Volatility Index as `ta.rvi(close)`,
  which raises an error. They now show `ta.rvi_volatility(close)`.

### Broker fixes

- Flattrade: order updates stream from the market data socket instead of
  polling, and a non-JSON order book reply after the daily rollover now answers
  Not_Ok instead of raising (#2507, #2386). Pre-open history bars before the
  calendar's session open are dropped, which had broken older history on
  Muhurat day (#2482).
- 5paisa XTS: open positions and trade book fills are read as the XTS v2 docs
  describe them, so a smart-order exit no longer places a new order; the feed
  and history share one market data session, so history no longer fails with
  "Invalid Token" (#2504, #2484); history requests no longer leave gaps between
  chunks (#2490).
- Zerodha: holdings count pledged and T1 shares (#2503), and full-mode ticks
  read open interest from its documented bytes (#2494, #2491).
- Shoonya, Flattrade and Firstock: an SL-M order, sent as a stop-limit, is
  priced off its trigger rather than the last price (#2495).
- Weekly and monthly charts on `/trading` no longer time out for brokers
  without native weekly or monthly history (#2443, #2384).

### Dependencies

- `openalgo` 2.3.0 to 2.4.1.
- `openscript` 0.8.1 to 0.9.0.
- Frontend: `openalgo-charts` 2.7.3 to 2.7.5, `openalgo-script` 0.8.1 to 0.9.0.

### Contributors

- **@marketcalls** - sandbox charges (#2496, #2497), OpenScript 0.9.0, the
  watchlist (#2276), openalgo-charts and SDK updates, and the release.
- **@Kalaiviswa** - Flattrade, 5paisa XTS, Zerodha and SL-M fixes (#2507,
  #2482, #2504, #2503, #2494, #2495), weekly and monthly charts (#2443) and the
  broker skill refresh (#2483).
- **@nikitabhagat2307-prog (Nikita Bhagat)** - 5paisa XTS history chunk gaps
  (#2490).

## [2.0.3.5] - 2026-11-20

### Python SDK 2.3.0 Release

25 commits since 2.0.3.4, excluding automated frontend build commits and
including this release. Full notes:
[version-2.0.3.5-released.md](releases/version-2.0.3.5-released.md).
No migration is needed.

### Highlights

- The pinned OpenAlgo Python SDK moves from 2.0.5 to 2.3.0.
- The Pocketful plugin is rebuilt on its new API (#2467).
- Order update streams for Tradejini, Groww and Sahi (#2477, #2474).
- AI agent: web fetch, prompt caching for Claude models and search that falls
  through the other keyed providers.
- Sandbox feed subscribes no longer sit on the order path (#2192).
- Broker fixes for Flattrade, Nuvama, Tradesmart, Aliceblue, XTS, Wisdom and
  iBulls.

### Dependencies

- `openalgo` 2.0.5 to 2.3.0.
- `litellm` to 1.110.1, with `pydantic` 2.14.3.

### Contributors

- **@marketcalls** - the AI agent work, the broker fixes, the dependency
  updates and the release.
- **@Kalaiviswa** - broker order streams and fixes (#2473 to #2480).
- **@jackiectl2 (Tianlang (Jackie) Chen)** - WebSocket reconnect (#2277).
- **@samadarsh (Adarsh)** - sandbox feed subscribe (#2192).
- **@Mystery01092000 (Pranav Tomar)** - scalping partial exit P&L (#2437).
- **@Mr-Neutr0n** - contributing guide (#2457).

## [2.0.3.4] - 2026-11-17

### Alert Channels and Nuvama Release

32 commits since 2.0.3.3, excluding automated frontend build commits and
including this release. Full notes:
[version-2.0.3.4-released.md](releases/version-2.0.3.4-released.md).
This release adds two migrations, `migrate_alert_channels.py` and
`migrate_password_reset_grants.py`, both required. Run `migrate_all.py` and
restart.

### Highlights

- One Alerts page for Telegram, WhatsApp, Slack and Discord, with Slack and
  Discord from the API, Flow and MCP (#2435, #2440).
- The Nuvama broker (#2461).
- Four security fixes: the live Socket.IO channel, Telegram `/link`, broker
  postbacks and password resets.
- Scheduled Flow workflows keep running when the database is busy (#2355,
  #2326).
- The Latency Monitor reports orders apart from data calls (#2421, #2286).
- Elliott wave counts and openalgo-charts 2.7.3 on every chart.
- Fixes for nine brokers, among them Paytm Money stop orders (#2404) and
  market price protection for cash symbols ending in CE or PE (#2388).

### Security

- **The live Socket.IO channel needs a signed-in session.** A client with no
  login could connect and receive live order events, analyzer updates, the
  signed-in device list, scalping levels and the WhatsApp pairing QR code. A
  Socket.IO client of your own now needs a signed-in session.
- **Telegram `/link` checks this instance's API key.** Anyone who found the
  bot could link a chat by naming a server of their own, then switch between
  Live and analyzer mode or stop every Python strategy. A chat linked before
  the API key was last regenerated is asked to send `/link` again.
- **Broker postbacks need proof of their sender.** Anybody who could reach
  the server could post a fake fill for Dhan, Fyers, Upstox, Angel One or
  AliceBlue. Postbacks from those five are refused; their order updates come
  through the order feed OpenAlgo opens at login. A postback URL registered
  at those brokers no longer delivers anything. Zerodha's signed postbacks
  are accepted as before.
- **A password reset works once and lapses** after 15 minutes (TOTP) or one
  hour (emailed link). A copy of the reset cookie could set the password a
  second time. A reset started before the upgrade has to be started again.
