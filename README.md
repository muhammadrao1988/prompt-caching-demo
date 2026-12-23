# Prompt caching: pay once, reuse many times

A small demo that goes with my LinkedIn post on prompt caching.
The slides and the post text are in [`post/`](post/).

## The idea

An app often sends the same long text with every request: the instructions, a
handbook, the tool list. With prompt caching, the model service saves that
part after the first request. Later requests reuse it, so they are cheaper.

## What the demo does

`demo.py` sends the same shop handbook (about 1,400 tokens) three times, each
time with a different short question. A marker after the handbook tells the
service "save everything up to here":

```python
system = [
    {"text": handbook},
    {"cachePoint": {"type": "default"}},
]
```

## Result of a real run (18 December 2026)

```
call  seconds  normal input  written to cache  read from cache  output
   1     1.19            10              1381                0      24
   2     1.22            10                 0             1381      16
   3     1.18            17                 0             1384      15
```

- Call 1 writes the handbook to the cache.
- Calls 2 and 3 read it from the cache. Only the short question is normal input.

## What it does not show

- **No speed-up here.** All three calls took about 1.2 seconds. With a text
  this small, caching saves money, not time.
- **No prices.** The demo prints tokens, not money. Cache reads are billed at
  the model's cache-read rate; look up the current numbers on the Bedrock
  pricing page.
- **A hit is not guaranteed.** The cache lives for 5 minutes on this model, and
  a request served by another server can write a new entry and not read one.
- **There is a minimum size.** Below about 1,000 tokens this model saves nothing.

## Run it yourself

**The easy way, one command:**

```
./run.sh             # with caching
./run.sh --no-cache  # without, to compare
```

It starts what is needed, runs the demo and cleans up. The steps below do the same by hand.

1. Get an Amazon Bedrock API key.
2. Put it in a file **outside** this project, `~/.config/ai-demos/bedrock.env`:

   ```
   AWS_BEARER_TOKEN_BEDROCK=your-key
   AWS_REGION=eu-west-1
   ```

3. Run:

   ```
   python3 demo.py              # with caching
   python3 demo.py --no-cache   # without, to compare
   ```

No packages to install. One run makes 3 small calls to a cheap model
(`eu.amazon.nova-micro-v1:0`); the limit is fixed in the code.

## Learn it: 5 small experiments

Each run makes 3 small calls. Change one thing, run again, and read the table.

1. **Run it as it is.** Call 1 should write to the cache, calls 2 and 3 should read.
2. **Turn caching off:** `python3 demo.py --no-cache`. Now "normal input" is about 1,400 on every call. That is what you pay without caching.
3. **Run it twice within 5 minutes.** On the second run, call 1 should also read from the cache: the handbook is still saved.
4. **Wait more than 5 minutes, then run again.** The cache has expired, so call 1 writes again.
5. **Change one word at the top of `handbook.txt`.** The cache only matches when the text is exactly the same, so call 1 writes again.

## Read the code in this order

| Lines in `demo.py` | What to look at |
|---|---|
| The settings at the top | The model, the call limit, the answer limit |
| `ask()` | How one request is built, and where the cache marker goes |
| `main()` | The loop over the questions and the table |

The one line that turns caching on is the `cachePoint` marker in `ask()`.

## Sources

- [Prompt caching on Amazon Bedrock](https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-caching.html)
- [Use an Amazon Bedrock API key](https://docs.aws.amazon.com/bedrock/latest/userguide/api-keys-use.html)
