# One-word replies

How often @elonmusk answers with a single word, and a collage of every one of those posts.

As of Dec. 3, 2026: **3,310** of his 11,744 replies and quote posts in 2026 were one word (28.2%): 2,229 replies and 1,081
quote posts. The full list is in `one-word-posts-2026.csv`, with a link to each post.

## What counts

A reply or quote post whose own text, after removing @-mentions and links, holds exactly one word. Punctuation, emoji
and flags beside the word don't count against it ("Yup 😂" is in), and numbers count as words ("1000%"). Retweets and
standalone posts are out. So are posts with no words at all (2,024 in 2026: emoji, links or tags only) and posts in
Japanese, Chinese or Korean script (2), whose word boundaries can't be counted the same way.

The tracker gets posts from GetXAPI, a scraping-based service, which can miss posts. Treat the count as a floor.

## Re-running it

From the repo root, with `SHEET_ENDPOINT` and `SHEET_SECRET` set (or `--rows` pointing at a saved export):

```bash
python one_word/find.py --year 2026
```

```bash
node one_word/render.js one_word/out/one_word.json one_word/out/shots 8
```

```bash
python one_word/collage.py
```

```bash
python one_word/video.py
```

`render.js` screenshots X's own embed of each post at 2x with the parent thread hidden (about 4 posts a second; re-run it
to retry any that failed). `collage.py` lays them out oldest first and writes `out/musk-one-word-<year>-collage.jpg` plus
`out/site/`, the files behind the interactive wall. `index.html` is that page; its headline figures are written in, so
update them when the numbers change. `video.py` renders a 60-second 1080p video, `out/musk-one-word-<year>-video.mp4`: the
posts build into a wall in the order he posted them, growing out from the first one, then the finished wall lights up
every "True", "Yes" and "Wow". `PREVIEW="5,20,48"` saves stills at those seconds instead of encoding. Pass the period's
total of replies and quote posts as its argument if it isn't 11,744. Everything under `out/` is ignored by git.
