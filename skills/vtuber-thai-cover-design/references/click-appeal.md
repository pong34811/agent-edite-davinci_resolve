# What Makes Viewers Click on YouTube (Thai VTuber covers)

Purpose: judge whether a cover will attract viewers in the feed and prepare it for YouTube. Evidence is graded: **[YT]** = YouTube Help Center pages (support.google.com/youtube/answer/12340300 "Thumbnail & title tips", /72431 "Add custom thumbnails", /13861714 "Test and compare"); **[Repo]** = this repo's house rules; **[Vendor]** = third-party blog statistics that are unverified and sometimes contradict each other (treat as hints, never quote as fact).

## 1. Audience decides the angle [YT]

- Subscribers respond to familiar features (the channel's own character, recurring style). Casual viewers respond to universal, relatable emotion (a shocked face, a clear event).
- Practical split for a VTuber channel: keep the avatar, colour system and hook style consistent (recognisable in the Subscriptions feed), but make the *emotion and situation* readable by someone who has never seen the channel.

## 2. Attention checklist (what a viewer decides in about a second) [YT + Repo]

1. **One focal point.** The avatar's face with a strong emotion, or one in-game event. Not both fighting for attention.
2. **Readable at feed size.** YouTube serves a 320x180 medium thumbnail for videos (Data API docs); check at that size and at about 120 px wide for tiny placements.
3. **Short hook.** 1-4 Thai words, bigger than anything else, high contrast against its backing.
4. **Not over-complex.** YouTube warns that too much colour/composition overwhelms; apply the rule of thirds and leave breathing room.
5. **Curiosity gap.** The cover raises a question or emotion the title then answers (cover = emotion, title = context). The clip must actually deliver it.
6. **Distinct in a set.** Same layout and palette for the brand, but different pose, expression and scene so covers are not interchangeable.

## 3. Evidence quality: what to trust

- [Vendor] claims such as "faces raise CTR 20-47%", "under 4 words gives +30%", "4.5:1 contrast", "face 20-40% of frame" are repeated across blogs without primary data. One vendor study even reports faces helped finance but slightly hurt gaming. Use them as directional guidance and prefer testing your own channel.
- Never state that a cover "will" raise CTR. Say what it was designed for and how to measure it.

## 4. Measure and iterate [YT]

- Check CTR on Home and Suggested (general audience) and in the Subscriptions feed (subscribers) over the first 24 hours, and only for videos with above-average impressions.
- A/B test: up to 3 thumbnails and/or titles in YouTube Studio on desktop; the winner is chosen by watch time. Not available for Shorts, scheduled lives, or premieres (Live Archives are allowed). If any test thumbnail is below 1280x720, all are downscaled to 480p.
- So for long videos prepare 2-3 genuinely different candidates (emotion/story/minimal) rather than near-duplicates.

## 5. Delivery specs [YT]

- Recommended upload: 3840x2160 for videos and 2160x3840 for Shorts; minimum width 640 px (videos) or minimum height 640 px (Shorts); JPG or PNG; 16:9 for videos, 9:16 for Shorts.
- File size: 2 MB from the YouTube mobile app, 50 MB from a computer. This repo's 1920x1080 / 1080x1920 JPGs under 2 MB are valid for both; render larger only if the pipeline supports it.
- Aspect ratio is preserved on resize; a mismatched ratio gets black bars, so export exactly 16:9 or 9:16.
- Keep key content away from the bottom-right duration badge (landscape).

## 6. Policy and trust

- Follow YouTube's thumbnail policy; a cover that implies an event the clip does not contain is misleading and also hurts retention.
- Every claim on the cover (number, name, result) must appear in the clip; cite the subtitle time in the mapping `evidence` field.

## 7. Quick scoring pass before delivery

Rate each cover yes/no: focal point clear; emotion readable at 320x180; hook 1-4 words and evidence-backed; contrast adequate; not cluttered; distinct from siblings in the contact sheet; exact aspect ratio and size under 2 MB; no text under the badge or Shorts danger zones. Fix any "no" before packaging.
