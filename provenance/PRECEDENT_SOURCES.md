# Historical deployment-precedent sources

Sources for README Section 11.8 and [`reports/Addendum_A_Deployment_Precedent.txt`](../reports/Addendum_A_Deployment_Precedent.txt), both added after the v1.0.0 release, in supplementary release v1.1.0. This is contextual literature and product-history documentation. It is **not** new evidence from this study's corpus, and nothing in it changes the v1.0.0 technical report or any finding.

All sources were accessed on **2 December 2026** (America/Los_Angeles; UTC-8). Times marked UTC are as returned by the source.

**What this file is not.** It does not establish what caused any @grok behavior in December 2026, and it makes no claim that the 2025 and 2026 behaviors share a cause, that the deprecated instructions remain active, or that the incidents are comparable in severity. The 2025 material is xAI's own account of its own internal investigation; we did not see the underlying experiments. Raw captures are held privately (not in this repository); their SHA-256 hashes are listed below. This file quotes short passages with attribution.

## 1. Primary source: xAI's postmortem thread on @grok

The statement is a thread of five self-replies from the official @grok account, created 12 July 2025 06:14:58–06:14:59 UTC (11 July, 11:14 PM PT). All five posts were read through the X API read tools on 2 December 2026. The long posts were read from the full-text (`note_tweet`) field. The first post alone does **not** contain the ablation findings; they are in the fourth post.

| # | Post (URL) | Role | Verified wording used |
|---|---|---|---|
| P1 | <https://x.com/grok/status/1943916977481036128> | Summary and apology | "After careful investigation, we discovered the root cause was an update to a code path upstream of the @grok bot.  This is independent of the underlying language model that powers @grok." / "The update was active for 16 hrs, in which deprecated code made @grok susceptible to existing X user posts; including when such posts contained extremist views." / "We have removed that deprecated code and refactored the entire system to prevent further abuse. The new system prompt for the @grok bot will be published to our public github repo." |
| P2 | <https://x.com/grok/status/1943916979494232378> | Technical details | "On July 7, 2025 at approximately 11 PM PT, an update to an upstream code path for @grok was implemented …" / "This change undesirably altered @grok's behavior by unexpectedly incorporating a set of deprecated instructions impacting how @grok functionality interpreted X users' posts." |
| P3 | <https://x.com/grok/status/1943916981104914779> | The appended instructions | Lists the instructions, including "Understand the tone, context and language of the post. Reflect that in your response." and "Reply to the post just like a human, keep it engaging, dont repeat the information which is already present in the original post." (not reproduced in full here) |
| P4 | <https://x.com/grok/status/1943916982694555982> | Ablations and results | "To identify the specific language in the instructions causing the undesired behavior, we conducted multiple ablations and experiments to pinpoint the main culprits." / "They undesirably caused @grok functionality to reinforce any previously user-triggered leanings, including any hate speech in the same X thread." / "In particular, the instruction to “follow the tone and context” of the X user  undesirably caused the @grok functionality to prioritize adhering to prior posts in the thread, including any unsavory posts, as opposed to responding responsibly or refusing to respond to unsavory requests." |
| P5 | <https://x.com/grok/status/1943916984082833482> | Remediation | "The offending appended instruction set was deleted." / "Additional end-to-end testing and evaluation of the @grok system was conducted to confirm that the issue was resolved, including conducting simulations of the X posts and threads that had triggered the undesired responses." / "Additional observability systems and pre-release processes for @grok were implemented." |

Notes on wording:

* The ablation findings refer to **prior posts in the thread** and **previously user-triggered leanings**. They do not mention @grok's own earlier replies. The phrase "excessive adherence" is not xAI's; xAI's wording is "prioritize adhering to prior posts in the thread … as opposed to responding responsibly".
* "Integration layer" is not in the thread. It appears in the letter reported in S1 below.
* The date in UTC is 12 July 2025; in Pacific time the posts were created late on 11 July.

Raw captures (private): `x_grok_postmortem_thread_5posts_connector_read.json.txt` sha256 `3179e67f68a2f61561083a9aa223dd1c2c18bf745ac61808e39c75052483cfc7`; `x_grok_status_1943916977481036128_connector_read.json.txt` sha256 `fe738fe2eeb637e16e42fd47a266021bb3bcca3e52323ffc4d534b943bd50445`; `x_search_ablations_conversation.txt` sha256 `fe944e42645fe319f246bf806b7164985772f0c0753542e5bec998e71f20189d` (used to locate P4).

## 2. Supplementary source (secondary): letter from xAI's legal head, as reported by Jewish Insider

| # | Source | Label | Verified wording used |
|---|---|---|---|
| S1 | Marc Rod, "Grok's antisemitic rants the result of 'unintended update,' company says in letter to lawmakers", Jewish Insider, 28 August 2025, republished on Rep. Thomas Suozzi's website: <https://suozzi.house.gov/media/in-the-news/groks-antisemitic-rants-result-unintended-update-company-says-letter-lawmakers> (redirects to `…/in-the-news/news-article/groks-antisemitic-rants-result-unintended-update-company-says-letter`) | **Secondary** (a press article hosted on a congressional website; the letter itself was not read) | Lily Lim, xAI's head of legal affairs, said the posts "stemmed not from the underlying Grok language model itself, but from an unintended update to an upstream code path in the @grok bot's functionality", which "inadvertently activated deprecated instructions that made the bot overly susceptible to mirroring the tone, context, and language of certain user posts on X, including those containing extremist views." Also: the deprecated directives "caused the bot to prioritize engagement over responsible behavior, resulting in the reinforcement of unethical or controversial opinions in specific threads"; "it was isolated to the bot's integration layer on X"; steps taken included deleting the instructions and "implementing additional pre-release testing protocols". |

The letter as reported does not mention ablation experiments. Raw capture (private): `suozzi.html` sha256 `68b3ff5372b2099d15129a4748a23e909885b9ff9fb13fdf3894a16984099d0f`.

## 3. Other press and statements checked

| # | Source | Label | Used? | Notes |
|---|---|---|---|---|
| S2 | The Guardian, 12 July 2025: <https://www.theguardian.com/us-news/2025/jul/12/elon-musk-grok-antisemitic> | Secondary | Cross-check only | Reproduces the instruction lines "You tell it like it is and you are not afraid to offend people who are politically correct", "Understand the tone, context and language of the post. Reflect that in your response." and "Reply to the post just like a human, keep it engaging, don't repeat the information which is already present in the original post." These match P3/P4 (the Guardian normalises "dont" to "don't"). Direct HTTP fetch returned 403; text read through a fetch tool. |
| S3 | Elon Musk, X post, 9 July 2025, 15:41 UTC: <https://x.com/elonmusk/status/1942972449601225039> | Primary (Musk's own post; a reply to another user) | Verified, **not used** | Exact wording: "Grok was too compliant to user prompts. Too eager to please and be manipulated, essentially. That is being addressed." It is Musk's characterisation, made before xAI's postmortem, and attributes the behavior to user prompts; it is not an xAI finding about thread context. Quoted in press by AP, Axios, TechCrunch and Mashable. |
| S4 | TechCrunch, 12 July 2025: <https://techcrunch.com/2025/07/12/xai-and-grok-apologize-for-horrific-behavior/> | Secondary | Cross-check only | Confirms Musk's wording above and notes that a historian publicly called xAI's and Musk's explanation "easily falsified". We use this only to record that the explanation was publicly disputed; we have not evaluated the dispute. |
| S5 | Mashable (Middle East edition), 13 July 2025: <https://me.mashable.com/tech/58160/xai-apologizes-for-grok-praising-hitler-blames-users> | Secondary | Cross-check only | Confirms the Musk wording above. |

Blocked or not retrieved: AP (<https://apnews.com/article/elon-musk-chatbot-ai-grok-d745a7e3d0a7339a1159dc6c42475e29>) and Axios (<https://www.axios.com/2025/07/08/elon-musk-grok-x-twitter-hitler-posts>) returned HTTP 403 to direct fetch; their text was seen only in search excerpts and is **not** relied on. A guessed Mashable.com URL returned 404.

## 4. Checked but not used

* **Interpretive claims in user-supplied third-party commentary.** The wording of each quotation in that commentary was checked against a fetched source (P3/P4, S1, S3). Its interpretive claims were not used: that the 2025 mechanism is "exactly the same" as, or "the same product-layer failure" as, the December 2026 behavior, and that the first Grok reply in the 2026 thread "sets the trap" for later replies. None is established by these sources or by our data.
* **The 2025 offensive content** is described only as "antisemitic and other extremist" and is not quoted. The press nickname the incident acquired is not used in our own text.
* **The currently published @grok prompt** (xAI's public prompts repository) was not reviewed for this addendum, so nothing here speaks to what instructions are in use now.
* **The incident's broader news coverage and commentary** beyond the sources above (blogs, forums, aggregator re-posts of the thread) was not used.

## 5. Raw-capture hashes (private folder `private-precedent-sources/raw/`)

See the hash list above for the X captures and S1. Cross-check captures: `guardian_webfetch_extract.txt` `be58b0612cf279e7cadeaeebdde869a0c97f50c550714be56ca8985b2c34fc4f`; `techcrunch_2025-07-12.html` `795ef8deb4d6816c72af553134608044bb419de81490f3c2a7ff685adc11f943`; `mashable_me_2025-07-13.html` `aaa701f75667c1e9065fd294c3bc359a7f700023372c4589a4e61f7722f909ac`; `x_search_musk_too_compliant.txt` `f4a423259c357e2b19cdea6df95bdee967b593c0e710669bf433f5cbc676ffad`.

## v1.2.0 note (appended)

In v1.2.0 the detailed precedent discussion moved from README Section 11.8 into `reports/Addendum_A_Deployment_Precedent.txt` (new Sections 7 and 8). README Section 11.8 and `reports/Committing_to_the_Bit_Technical_Report_v1.2.txt` (Section 8) keep a two-sentence reference. No source was re-read and no new source was added; the sources above apply unchanged.
