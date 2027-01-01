# FinLens AI: Build Plan v3

Date: 2027-01-01. Replaces v2 (2026-12-30), which stays in git history.
Repo: https://github.com/Gurusharan-Fintech/Finlense
Live: https://gurusharan-fintech.github.io/Finlense/
Hosting: GitHub Pages only. Since 2027-01-01 Streamlit is no longer used to host the app.
Website: source in [site/](site/), grown from the design prototype. Build it with `python scripts/build_site.py`.

## 1. The product

FinLens helps young people understand companies and finance concepts by scrolling, reading or flicking through a pitch deck.

Tagline: "Translates Wall Street into a walk down your street."

There are two doorways. Each one offers the same three ways in.

| | Doorway 1: Companies | Doorway 2: Concepts |
| --- | --- | --- |
| The question it answers | How does this business make money, and what could go wrong? | What does this term mean, and when would I use it? |
| You arrive with | A name you know: Amazon, Tesla | A word you heard: beta, EBITDA |
| **Scroll** | Meme videos about companies, in your niche | Meme videos about concepts, in your niche |
| **Read** | Plain-English company page | Plain-English concept page, then a quiz |
| **Deck** | Pitch deck for the company | Pitch deck for the idea |
| Launch size | S&P 500 | The 210 terms already written |
| Door colour | Lime | Blue |

Scroll is the flagship. It is not a third doorway or a separate tool. It sits inside both doors, and the feed can also mix them.

## 2. Critique of v2

v2 was good at listing pages and files. It got a working site up fast. It was weak on the one thing that makes FinLens different: a feed people want to keep scrolling. These findings come from reading the main source files, opening the live app, measuring all 12 rendered videos and viewing frames from several of them.

### 2.1 Plot holes in the plan

| # | Plot hole | Evidence | Fix in v3 |
| --- | --- | --- | --- |
| 1 | **There is no doomscroll.** v2 never mentions a feed. | Analogies is a form: pick a niche, pick a target, then watch one video. | Section 5: a full-screen feed is the first thing built. |
| 2 | **The videos are not memes.** | All 12 are a text card over moving shapes. No characters, footage, music or joke. | Section 6: the analogy must be acted out on screen. |
| 3 | **A new niche cannot look like anything.** Each one needs new Python drawing code. | 8 niches are active, 4 have artwork. The other 4, and all 3 proposals, crash for companies and get a blank background for concepts. | Section 6.2: niches are asset packs, not code. |
| 4 | **"Trending" is not connected to any trend.** | `refresh_niches.py` rotates a fixed list of formats typed into the file. Nothing schedules it. Its "why trending" text has no source. | Section 6.4: a weekly trend board with a link and date for every entry. |
| 5 | **"Any niche" does not multiply.** | 710 targets x 8 niches = 5,680 videos. At $0.05 to $0.40 a second for 30 seconds, full AI video costs about $8,500 to $68,000 for one take each. | Section 6.2: make footage once per niche and reuse it. |
| 6 | **Doorways are organised by tool.** | The menu is Analogies, PPT Generator, Concepts, Dashboard. "Companies" is not on it. | Section 4: the menu is Companies and Concepts. |
| 7 | **The doors do not lead to the videos.** | The concept page has a disabled "coming later" video button, even for the 6 terms with a video. The company dashboard has no video link. | Every target page has Watch, Read and Deck. |
| 8 | **Pokemon and Doraemon belong to someone.** v2 has no rights rule. | Disney and Universal sued Midjourney over AI output. Nintendo said it would take "necessary action" after AI spoofs. | Section 7.1. |
| 9 | **The platform fights the product.** | Streamlit puts free apps to sleep after 12 hours without traffic. The live app was asleep when reviewed. It also reruns the page on each tap, and pages cannot be shared by link. | Section 8. |
| 10 | **The AI is not in the app.** | All 12 scripts are marked `source: rule`. Gemini was unreachable from the build machine. | Section 8.3: test providers from where the job will run. |
| 11 | **Videos go stale.** | Market cap, P/E and daily price move are baked into the picture. | Section 6.3: no daily numbers in a video. |
| 12 | **No definition of success.** | Phase 3 was "done" at 12 videos. Nobody had to watch one. | Section 9: each phase ends with a test on real students. |
| 13 | **No safety rules for a young audience.** | Only a footer disclaimer. | Section 7.2. |
| 14 | **Decks are fact sheets, not pitches.** | Eight slides of figures with no story, rivals or opposing case. Phone users get a file they may not be able to open. | Section 5.3. |

### 2.2 Bugs found on the way

Fixed on 2027-01-01, with tests in `tests/test_phase0.py`: registry wipe, debt figure, growth label, admin notes, and the disabled video buttons from 2.1 row 7. The AAPL, MSFT and AMZN videos still show the old growth wording until they are rendered again. The rest of this table is open.

| Bug | Where | Effect |
| --- | --- | --- |
| Captions run ahead of the voice | `core/video_render.py`, the audio rebuild and the per-segment padding | In all 12 videos the picture ends about 1.8 seconds before the sound. |
| Batch run wipes the registry | `scripts/generate_videos.py` rewrites `data/videos.json` from scratch | `--limit 2` leaves 2 videos registered. Any YouTube ids are erased. |
| Debt is shown 100 times too high | `core/ppt.py` and `core/concept_ppt.py`, "Debt to equity" row | Yahoo sends a percentage. The dashboard divides by 100. The deck does not, so one slide shows both values. |
| Quarter labelled as a year | "Revenue growth" in `core/metrics.py` and `core/video_script.py` | Yahoo's figure is the latest quarter against the same quarter a year before. The app says "last year". |
| DCF formula is wrong on screen | `_CONCEPT_SLOTS` in `core/video_script.py` | "Future cash divided by one plus WACC" drops the power of the year. It is only right for year one. |
| Titles give the wrong length | `build_script` | "Apple in 24 seconds" runs for 30. |
| Name is mangled | `_company_facts` | The Amazon video says "Amazoncom". |
| Students see admin notes | `pages/1_Analogies.py` | The public page tells visitors to run a Python script to approve niches. |
| Fonts only exist on Windows | `core/video_render.py` | Videos made on a Linux job would fall back to a basic font. |
| One file exists twice | `core/ppt.py`, `core/concept_ppt.py` | 882 near-identical lines. Every deck fix must be made twice. |
| No tests | Whole repo when v2 was reviewed | None of the above was caught. |

### 2.3 What to keep

- `data/terms.json`: 210 terms and 630 quiz questions, with no broken links between terms.
- The stock list, ticker search and plain-label metrics.
- Facts first, script second. The AI may only use numbers it is given.
- Your approval before any niche goes live.
- Batch video production, never on demand.

## 3. Who it is for

Primary: students aged 16 to 24, on a phone, with no finance background.

Three moments to design for:
1. **Bored.** Opens the feed, picks Cars, scrolls for five minutes.
2. **Curious.** Hears "Tesla's P/E is crazy" and wants it explained now.
3. **Pressed.** Has a class or interview tomorrow and needs a deck tonight.

Not for now: trading, portfolios, price alerts, Indian stocks, user uploads, comments.

## 4. Structure

Four places in the menu: **Home, Companies, Concepts, Saved.**

| Address | Screen |
| --- | --- |
| `/` | The two doors |
| `/companies`, `/concepts` | Search and browse one door |
| `/company/amzn`, `/concept/beta` | One target, with Watch, Read, Deck |
| `/scroll?door=companies&niche=cars` | The feed |
| `/saved` | Clips saved on this device |

Every screen has its own address. A shared link is how the app spreads, so a shared clip must open on that clip.

What happens to the old pages:

| v2 page | v3 |
| --- | --- |
| Analogies | The feed, plus the Watch tab |
| PPT Generator | The Deck tab |
| Professional Dashboard | The company Read tab |
| Concepts | The Concepts door and its Read tab |
| Quiz | Cards in the feed, and the end of each concept page |
| Niche proposals | Moves to the private studio |

## 5. Screens

### 5.1 Home

Two doors fill the screen, stacked on a phone and side by side on a laptop. Each has one line of text and two buttons: **Scroll videos** and **Find a company** (or **Find a concept**). There is nothing else on the page.

### 5.2 The feed

- One video fills the screen. Swipe for the next. Each swipe lands on exactly one clip.
- Top left: Companies and Concepts filters. Neither selected means both.
- Top right: niche picker, with a picture for each niche.
- Under the clip: **Read it**, **See deck**, **Save**, **Share**.
- A quiz card follows every fifth clip, about something the viewer just watched.
- Sound starts off because phones block autoplay with sound. Captions are always on. One tap turns sound on for the session.
- The next clip loads early. Only the clip on screen plays.
- Order: chosen niche first, then unseen clips, alternating doors when both are on. No recommendation engine until there are enough clips to need one.
- When clips run out, say so and offer another niche. Never repeat silently.

**Niche choices at launch:** Cars, Perfume, Pocket monsters (original characters) and Memes. A viewer can also type any niche they want. That counts as a vote and decides which pack is made next. It does not promise an instant video.

### 5.3 Target page

**Watch.** The clip, what it means in two sentences, and a link to more in that niche.

**Read.** About 200 words, at a reading level a 14-year-old can follow.
- Company: what it does, how it earns, is it growing, what does it cost, what could go wrong. Then the price chart and eight key figures, each with a plain sentence and a date.
- Concept: in plain English, an example with numbers, the formula, the common mistake, then a three-question quiz.

**Deck.** Swipe the slides on the page. Download as PowerPoint or PDF.

| Slide | Company pitch | Concept pitch |
| --- | --- | --- |
| 1 | The company in one line | The idea in one line |
| 2 | The problem it solves | The problem it solves |
| 3 | What it sells | How it works |
| 4 | How it earns | Picture of the analogy |
| 5 | Who it competes with | Worked example |
| 6 | The numbers, over four years | The formula, in words |
| 7 | What the price expects | Where professionals use it |
| 8 | The hopeful view | Where it helps |
| 9 | The worried view | Where it fails |
| 10 | Three things to watch | Quick check |

Company decks always give the hopeful and worried views equal space and never end with a recommendation.

### 5.4 Design rules

The website in `site/` is the reference. Open it on a phone-sized window first.

1. **Each door owns a colour.** Lime is always Companies. Blue is always Concepts. Neither is used for decoration.
2. **A hard shadow means "tap me".** Cards, notes and figures do not get one. In v2 almost everything had one, so nothing looked tappable.
3. **Three surfaces.** Near-black behind video, white for reading, door colour for headers. The cream background goes.
4. **Colour and character come from the niche art,** not from the interface around it.
5. **One typeface:** Public Sans, bundled with the site. Body text is at least 16px.
6. **One main decision per screen.** On a laptop, the meaning sits beside the video.
7. Buttons are at least 44px tall. Everything works by keyboard. With reduced motion on, a clip shows its finished frame.
8. No admin text, phase names or "coming soon" on public pages.

## 6. The video engine

### 6.1 What makes a clip good

A clip passes only if all five are true.
1. **The analogy does the explaining.** Mute it, hide the captions, and the picture still shows the idea. Two cars on one road, one bouncing 1.3 times as high, is beta.
2. **The first two seconds are a reason to stay,** not a title.
3. **One idea.** Not five metrics.
4. **It is true.** Sizes and movement match the numbers.
5. **A student laughs or sends it to someone.**

Length: 15 to 30 seconds.

### 6.2 Niche packs

This is what makes "any niche" affordable. A video has two halves that are made separately.

- **Lesson** (one per target): the idea, the numbers and the relationship to show, such as "bigger swing", "small part of a whole", "layers add up" or "pay a lot for a little".
- **Niche pack** (one per niche): about 25 short clips of original footage, 8 reaction shots, 3 music beds, a voice, a caption style, and one scene for each relationship.

The renderer matches the lesson's relationship to the pack's scene and adds numbers, voice and captions. About 10 relationships should cover the library. That figure is an estimate to test in Phase 1.

| | Full AI video for everything | Niche packs |
| --- | --- | --- |
| Footage to generate | 5,680 videos x 30 s | 8 packs x 150 s |
| One take at $0.05 to $0.40 a second | about $8,500 to $68,000 | about $60 to $480 |
| Adding a niche | 710 new videos | One pack |

Expect several takes for each usable clip, so budget three times the pack figure. Prices are list prices found in December 2026. Check them before buying.

### 6.3 Production steps

1. **Facts.** Load the target's facts with a source and date.
2. **Script.** The AI writes three hooks and one script from those facts.
3. **Checks.** Code rejects any number that is not in the facts, any buy or sell wording, and any caption over 8 words.
4. **Review.** You approve, edit or reject in the studio.
5. **Render.** FFmpeg joins scene, voice and captions. Word timings come from the voice, so captions cannot drift.
6. **Publish.** Upload the file, then add its entry to the registry. Never rewrite the registry.

Rules:
- No market cap, share price, P/E or daily move in a concept or evergreen clip. If a company clip needs such a figure, it carries an "as of" date and expires after 90 days.
- The registry keeps the script, sources, pack version, reviewer and expiry date.

**Voice:** the current `edge-tts` package uses Microsoft Edge's read-aloud service without a commercial agreement. It is fine for a prototype. Choose a licensed voice before public launch.

### 6.4 The Memes niche

This is the "latest memes" feed. It moves weekly, not every 14 days.

1. **Collect.** Once a week, spend 20 minutes on TikTok Creative Center, Instagram Reels trends and Know Your Meme. Log five formats with link, date and why they work. Start by hand: these sources do not offer a dependable free feed.
2. **Choose.** Pick two whose joke already contains a finance relationship.
3. **Remake.** Use the format with original pictures and words. Never repost the clip, its sound or a person's face.
4. **Retire.** Meme clips leave the feed after 30 days. If the lesson is good, remake it in a lasting niche.

Automate collection only when the manual routine has run for four weeks and proved useful.

## 7. Rules we do not break

### 7.1 Rights

| Want | Do | Do not |
| --- | --- | --- |
| Pokemon, Doraemon | Original pocket monsters, or an original robot helper with gadgets | Their names, characters, look, logos or music |
| Cars, perfume | Original, unbranded designs | Real badges, bottles or advert footage |
| Viral clips | Remake the format. Link to the original | Download and repost |
| Trending sounds | Music licensed for this app | Platform sounds outside that platform |
| Companies | Name them in text, as the subject | Suggest they endorse FinLens |

If a fan-favourite niche matters enough, ask for a licence. This table is a working rule, not legal advice.

### 7.2 Young users

- No accounts, names, emails or ads at launch. Saved clips and quiz results stay on the device.
- Never say buy, sell, hold or "good investment". Never show a price target.
- Every company clip and page includes something that could go wrong.
- Label AI-made video as AI-made.
- After 20 clips, show a stopping point with what was learned.
- Each clip has a "this looks wrong" link.

### 7.3 Data

- **Company accounts:** SEC EDGAR. Official filings, at most 10 requests a second, and each request must identify the app with a contact address.
- **Prices:** TradingView's free chart on the website, about 15 minutes behind. No free plan we checked clearly allows showing prices ourselves, so the site has no P/E or market value. Twelve Data ($149 a month) allows public display when that is worth paying for.
- **Yahoo:** removed from the website on 2027-01-01 because its terms do not allow this use. The old Streamlit pages still use it. They are no longer hosted, so do not publish them as they are.
- **AI video:** the Gemini API has no free tier for video. Google Flow gives 50 free credits a day (one 10-second 720p clip), made by hand. Use it for one reusable clip per niche.
- Every figure shows its period and date.

## 8. Technology

### 8.1 The decision

**FinLens publishes content. It does not compute it live.** Terms, videos, decks and daily company figures can all be made ahead of time. So the public app can be a plain website with no server.

| | Streamlit for the public app | Static website |
| --- | --- | --- |
| Full-screen swipe feed | Needs a custom component in a frame | Native browser feature |
| First visit after a quiet night | Asleep, needs a button press | Opens normally |
| Links to one clip | Extra work | Built in |
| Reuse of current Python | All | All of `core/` except page code, run as batch jobs |
| Cost at launch | Free | Free on Cloudflare Pages, within its limits |

v3 recommends the static website and keeps Streamlit as your private studio for reviewing scripts and approving niches. This changes v2's locked decision 1, so it needs your yes. If you prefer to keep Streamlit for everything, sections 1 to 7 still hold, and the feed becomes a custom component inside it.

### 8.2 How it fits together

```
Batch jobs (Python, reusing core/)          Public site (HTML, CSS, JS)
  facts      -> data/companies/*.json   ->   Read tab
  decks      -> .pptx and .pdf          ->   Deck tab
  videos     -> MP4 in object storage   ->   Feed and Watch tab
  registry   -> data/videos.json        ->   Feed order
Studio (Streamlit, private): review scripts, approve niches, see reports
```

- **Site:** plain HTML, CSS and JavaScript, grown from the prototype. Add a framework only when the plain version hurts.
- **Video storage:** Cloudflare R2. 10 GB is free and there is no charge for downloads, which is where a video app would otherwise pay. YouTube embeds are dropped: they bring their own controls, branding and suggestions into the feed.
- **Scheduling:** GitHub Actions. Daily for figures. Decks rebuild when a new filing arrives.
- **Git:** videos stop being committed. The 12 current files move to storage.

### 8.3 AI provider

Keep the wrapper in `core/ai.py`. Before Phase 1, run one real script request from the place the job will run. Gemini could not be reached from the development machine, and failures were silent. Choose a provider that is officially available there. A failed AI call must stop the job with a message. It must not publish fallback text as if nothing happened.

### 8.4 File changes

```
site/                   public website, grown from the prototype
studio/app.py           Streamlit review tool, from the old pages
core/                   kept; ppt.py and concept_ppt.py merged
  facts.py              facts with source and date
  scenes.py             relationship to scene matching
packs/<niche>/pack.json clip list, voice, caption style, credits
scripts/                build_companies, build_decks, build_videos
tests/                  one check per rule in section 6.3, one per bug in 2.2
```

Delete once replaced: `pages/`, `ui/`, `data/terms_core.json`, `data/terms_ib_pe_quant.json` and `data/terms_other.json`. The last three are only source pieces of `terms.json`, and no code reads them. Keep `ui/` if the studio still uses it: all the old pages load their styling and menu from it.

## 9. Phases

Each phase ends with a test on people, not a file count. The targets are starting guesses. Adjust them after the first test.

**Phase 0: Repair and decide**
- Fix the bugs in 2.2 that affect the live app: debt figure, growth label, admin text, disabled video buttons, registry wipe.
- Decide section 8.1. Run the provider test in 8.3.
- *Done when:* the fixes are live with tests, and both decisions are written in section 11.

**Phase 1: Prove the flagship**
- Build the Cars and Pocket monsters packs.
- Make 20 clips: 10 companies, 10 concepts.
- Put them in the real feed on a phone.
- Show it to 10 students who have not seen FinLens.
- *Done when:* at least 6 of 10 watch five clips without being asked, and at least 6 of 10 can explain one idea correctly afterwards.
- *If not:* fix the clips and test again. Do not start Phase 2.

**Phase 2: Open both doors**
- Home, door pages, target pages and search.
- All 210 concept pages. Company pages for the S&P 500.
- New decks, on the page and as downloads.
- *Done when:* a new user goes from Home to an explanation of a company they chose in under 30 seconds, for 8 of 10 testers.

**Phase 3: Widen the feed**
- Perfume and Memes packs. Weekly meme routine.
- 100 clips, starting with the targets people search for most.
- Quiz cards, saving, sharing and niche votes.
- *Done when:* half of the testers come back within a week without a reminder.

**Phase 4: Launch**
- Licensed voice and music. Replacement for Yahoo prices if the app goes beyond a student project.
- Accessibility check, speed check on a mid-range phone, README screenshots.
- *Done when:* every rule in section 7 has been checked and signed off.

Later, only if people ask: accounts, Indian stocks, all US stocks, more languages, personalised order.

## 10. What we measure

Anonymous counts only.

| Question | Measure | First target |
| --- | --- | --- |
| Is it fun? | Clips per visit | 8 |
| Is the clip good? | Share of viewers who reach the end | 50% |
| Does it teach? | Quiz answers right after watching, against not watching | 20 points higher |
| Do both doors work? | Visits by door | Neither below 30% |
| Does it spread? | Shares per 100 clips watched | 3 |

Rework or remove the weakest fifth of clips each month.

## 11. Decisions

Kept from v2:
- The tagline, and both doors.
- Facts first, AI second. Human approval before publishing.
- 210 terms, deepest in investment banking, private equity and quant. Add Personal Finance and Economics first, since beginners start there.

Changed from v2:

| v2 | v3 |
| --- | --- |
| Analogies, PPT and Dashboard are pages | They are Watch, Deck and Read inside each door |
| Template graphics with text | Acted-out analogies from niche packs |
| Niches refresh every 14 days | Lasting niches change by vote. Memes change weekly |
| YouTube unlisted embeds | Own storage and player |
| All US stocks | S&P 500 first |
| Cream background, shadows everywhere | White, black and door colours. Shadow means tappable |

Decided on 2027-01-01: **the public app is a static website.** It starts on GitHub Pages because the code is already on GitHub and no new account is needed. Move to Cloudflare Pages and R2 when video files arrive. The Streamlit app stays public and unchanged until the website replaces it.

Waiting for your decision:
1. **Footage budget for Phase 1.** Two packs cost about $15 to $120 for one take, or $45 to $360 for three.
2. **Supabase.** Recommended: leave it unused until accounts are needed.

## 12. Working rules

- Test before pushing. Never leave main broken.
- Every change gets a `log.md` entry: date, request, what changed, files, why, how to see it.
- Update the README when a feature lands, and this plan when a decision changes.
- Nothing is called done because a file exists. Someone has to have used it.

## 13. Sources

Taken from search results on 1 January 2027. The pages themselves were not opened, so open each one before spending money or relying on a limit.

- Streamlit sleep: https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app
- AI video prices: https://invideo.io/blog/ai-video-model-pricing and https://apiframe.ai/blog/ai-video-api-pricing-2026
- Cloudflare R2: https://developers.cloudflare.com/r2/pricing
- Cloudflare Pages: https://developers.cloudflare.com/pages/platform/limits
- Gemini regions: https://ai.google.dev/gemini-api/docs/available-regions
- SEC access rules: https://www.sec.gov/os/accessing-edgar-data
- Yahoo data terms, as described by the project: https://github.com/ranaroussi/yfinance
- Disney and Universal v. Midjourney: https://www.yahoo.com/news/disney-universal-sue-midjourney-alleging-173439890.html
- Nintendo on AI spoofs: https://www.nme.com/news/nintendo-vows-necessary-action-over-ai-mario-spoofs-sora-2-openai-3897495
