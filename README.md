# jobtruth

What the posting does not tell you: the pay behind the band, whether the job is still open, and where the title asks for less than it says.

**Live page:** https://bytetrooper.github.io/jobtruth/

## The problem

A posting is a one-sided document. It names the role and hides the pay. It stays listed for years after the hire was made. It puts "Senior" in the title and "2+ years" in the requirements, and leaves the candidate to discover the mismatch in round five.

Three questions, all answerable from public data:

1. **What does it pay?** If the employer published a band, that number. If not, the median of comparable postings that did, with the comparables shown. If there are too few comparables, silence, stated plainly.
2. **Is it still open?** An HTTP request to the posting itself, plus how long it has been listed. A page that answers is not the same as a role someone is filling.
3. **Is the title honest?** A senior title with a junior experience ask, flagged with both numbers.

## What it found today

76 live postings across four employers, read from their own job board APIs on 19 December 2026.

- 33 publish a pay band. 41 do not. For India-based postings specifically, 9 of 47 publish one.
- Only 2 of the silent ones could be inferred with enough comparables to be honest about.
- 40 of the 76 have been listed for more than six months, and the oldest for 1,063 days.
- 4 postings have a senior title and a requirement of 4 years or fewer.
- All 76 still answered when checked. A dead posting would show its HTTP status here instead.

That last line is the point of the section: the liveness check is real and re-runnable, and on this sample nothing was dead but a third of the board was stale.

## A band is never presented as fact

| Kind | Meaning |
| --- | --- |
| `published` | The employer attached a range to the posting. The card shows it as theirs. |
| `inferred` | At least two postings in the same role family and currency publish a range. The card shows the median and lists the comparables with links. |
| `unknown` | Fewer than two comparables. The card says so. A median of one is not a market. |

The inference excludes the `other` family on purpose, requires the same currency, and requires the level to be close when years are missing. An early version compared a product marketing manager against engineers because both were filed under "other", which is how a confident number becomes a wrong one.

## Run it in one command

```bash
python3 -m jobtruth all
```

Reads `fixtures/raw/lever.json` and `fixtures/liveness.json`, writes `docs/data.json` and `docs/index.html`. Python 3.10 or newer, standard library only.

Refresh the data:

```bash
python3 -m jobtruth fetch --out fixtures/raw/lever.json     # pull the boards again
python3 -m jobtruth check --raw fixtures/raw/lever.json --out fixtures/liveness.json
python3 -m jobtruth all
```

`fetch` reads public job board APIs only. `check` makes one HTTP request per posting and stamps each result with the time it was taken.

## The platform page

`docs/hirist.html` renders from `docs/hirist.json`, real hirist MCP output pulled once with `run_sql` and
`hiring_trends` over 95,715 active jobs. The key was passed in an environment variable and is not in this repo.
Jobs, skills and salaries are real; company names in that dataset are fictional.

## What is mocked

- **Nothing in the data.** Every posting in `fixtures/raw/lever.json` came from the employer's own board, and every row carries the posting URL. The liveness readings are real HTTP results recorded at build time.
- **The liveness answer is a point in time.** A posting can close a minute after the check. The page stamps the reading rather than implying it is live.
- **Four companies, not a market.** These are the boards the build read. A salary band inferred from four companies is a small sample, and the card says how many comparables it used so a reader can weigh it.
- **The hirist MCP is not wired in here.** It would add the applicant-pool side: who applied, what they asked for, whether the company replies. That needs the credential handed out at the venue, which was not available. The seam is `jobtruth/postings.py`: any source that produces the same normalised row works.
- **No model call anywhere.** Regex, medians and HTTP status codes. Same input, same page.

## Tests

```bash
python3 -m unittest discover -s tests
```

29 tests, standard library `unittest`, no network. They cover title family and seniority, years parsing including ranges and salary lines, currency inference, the inference thresholds, the exclusion of the `other` family, the title-versus-ask rule, liveness classification for 200, 404, 500 and network failure, the render step and the CLI end to end.

## Layout

```
jobtruth/
  postings.py  normalise a posting: family, level, years, city, currency, band
  market.py    band inference with comparables, and the title-versus-ask rule
  liveness.py  one HTTP check per posting, stamped with the time
  engine.py    the market view: rows, summary, staleness
  render.py    one static page
  cli.py       fetch, check, build, render, all
fixtures/raw/  the posting dump, exactly as the boards returned it
docs/          generated data.json and index.html (GitHub Pages)
tests/         29 tests, no network
```

## License

MIT. See `LICENSE`.
