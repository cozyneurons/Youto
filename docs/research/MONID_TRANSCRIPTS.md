# Monid as a YouTube transcript source (parked)

**Status:** researched 17 Dec 2026, not adopted. Kept here for further consideration.
Current plan: SerpApi as the main transcript source, Supadata as backup, fetched on demand.

## What Monid is
[Monid](https://monid.ai/) is a hosted gateway that gives one API key access to thousands of
third-party data tools ("OpenRouter for agent tools"). The CLI and connector schemas are open
source under MIT ([monid-ai/monid](https://github.com/monid-ai/monid)). The hosted layer that runs
the calls is not open source.

Calls run on Monid's servers, so YouTube's block on our EC2 IP does not apply.

## Transcript endpoint
- Free endpoint `/free/youtube/transcript`, part of the Free Social API launched around
  11 Dec 2026. Monid says it returns the spoken text with timestamps
  ([free YouTube API](https://monid.ai/lp/free-youtube-api)).
- Paid fallback: "Get YouTube Transcript" (an Apify actor) at $0.005 per video
  ([YouTube tools](https://monid.ai/tools/youtube)).

## Free tier
| Limit | Value |
|---|---|
| Per hour | 50 calls, shared with Monid's free Reddit and TikTok tools |
| Per day | 200 social calls, 300 across all free tools |
| Reset | 00:00 UTC |
| Empty results | Not counted |
| Signup | GitHub, Google or email. No card mentioned. $1 starter credit. |

For comparison: SerpApi gives 250 calls a month and Supadata 100 a month. Monid's daily limit
works out to about 6,000 a month.

## Calling it from the backend
It is a plain REST API, not limited to AI agents (MCP and CLI are optional extras):

- `POST https://api.monid.ai/v1/run` with `Authorization: Bearer <MONID_API_KEY>` and a JSON body
  of `provider`, `endpoint` and `input` (the video URL or ID, per the endpoint's schema).
- Synchronous runs return the output directly. Async runs return `202`; poll
  `GET /v1/runs/{run_id}`.
- An optional `maxCost` (USD) refuses any run estimated above that amount. Set it to `0` to
  guarantee the call stays free.
- Sources: [Apidog guide](https://apidog.com/blog/monid-free-social-api/),
  [Truto's Monid API summary](https://truto.one/integrations/detail/monid.md).

## Open questions and risks
- **Timestamps not verified.** No independent test of the transcript endpoint was found
  ([independent test of other endpoints](https://virtualuncle.com/monid-free-youtube-api/)), and
  the exact response shape isn't publicly documented. Test a real video before adopting.
- **Very new.** The project launched Sep 2026 and the free tier Dec 2026, with no stated end date
  or fair-use terms ([review](https://academy.codearia.com/en/articles/monid-agent-tool-gateway),
  [launch news](https://aicrier.com/post/pnohnk6qh5ghrw7f923u)). It could change or disappear.
- **ToS grey area.** It scrapes public YouTube data without YouTube's permission, like SerpApi
  and Supadata. No Google account of ours is involved.

## If we adopt it
1. Sign up and add `MONID_API_KEY` to `Settings` and the `.env.example` files.
2. Try Monid first in the transcript fetch, with `maxCost: 0`, then fall back to SerpApi and
   Supadata.
3. Add tests with a recorded response, and count calls against the 50/hour and 200/day limits.
