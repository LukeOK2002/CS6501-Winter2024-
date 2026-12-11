# French reel: voiceover

`reels/reel_fr.mp4` is the finished French reel without a voice (1080×1920, 60 s, silent audio track).
Every slide is timed for a natural, brisk read of the script below. `reels/reel_fr.srt` holds the same lines as
captions, at the same times.

## The script

| File name | Starts | Ends by | Line |
|---|---|---|---|
| `s1_0` | 0:00.2 | 0:01.6 | On est tous passés par là. |
| `s1_1` | 0:01.7 | 0:03.4 | Un pote paie la tournée… |
| `s1_2` | 0:03.5 | 0:07.9 | …et le lendemain matin, la demande Lydia tombe. |
| `s2_0` | 0:08.2 | 0:12.5 | Venue des États-Unis, la demande de paiement s'est installée dans plusieurs pays d'Europe… |
| `s2_1` | 0:12.6 | 0:14.7 | …dont la France. |
| `s3_0` | 0:15.0 | 0:17.1 | En France, Lydia est devenue un réflexe. |
| `s3_1` | 0:17.2 | 0:22.2 | Un demi-million d'utilisateurs en 2016… huit millions en 2024. |
| `s4_0` | 0:22.5 | 0:26.1 | Le problème ? Avec Lydia, les riches ponctionnent les pauvres. |
| `s4_1` | 0:26.2 | 0:30.2 | 72 % des demandes viennent de la personne la plus aisée du groupe. |
| `s5_0` | 0:30.5 | 0:32.5 | Ça rapporte de l'argent… mais ça fait des dégâts. |
| `s5_1` | 0:32.6 | 0:36.7 | Moins de confiance, plus de matérialisme, d'individualisme… et de cupidité. |
| `s6_0` | 0:37.0 | 0:42.7 | Ne pas payer ses demandes Lydia, c'est plus de liberté financière. |
| `s6_1` | 0:42.8 | 0:45.7 | Soit 213 euros libérés chaque mois. |
| `s7_0` | 0:46.0 | 0:50.6 | Avec Lydia, on fait payer le prix de l'amitié à ses potes les plus modestes. |
| `s7_1` | 0:50.7 | 0:54.9 | Alors refusons-les, et vivons plus pleinement ! |
| `s8_0` | 0:55.2 | 0:59.9 | Avec l'argent économisé, offre-toi un de nos nouveaux T-shirts. Lien en bio ! |

Read it like you're telling a friend, not like an ad: relaxed, a bit amused, falling pitch at the end of each
sentence. Each line should fit before the next one starts; a little early is fine, late is not.

**Pronunciation:**
- *Lydia* is said the French way: "lee-dya".
- *72 %* is "soixante-douze pour cent".
- *213 euros* is "deux cent treize euros".
- *2016* is "deux mille seize"; *2024* is "deux mille vingt-quatre".
- *ponctionnent* is "ponk-syonn".

If you use a text-to-speech tool, type these out in words.

## Getting a voice that doesn't sound synthetic (best first)

1. **A native French speaker.** This sounds far better than any synthetic voice.
   - A friend: record on a phone in a small room full of soft things (a wardrobe or car works well), about
     20 cm from the mouth. Do 2–3 takes of each line and keep the best.
   - Or hire a voice actor on a freelance marketplace, filtering for native French. A 60-second script costs
     little and comes back in a day or two. Send this file.
2. **ElevenLabs** (the free tier is for non-commercial use with attribution, which fits this reel).
   - Model: Multilingual v2 or v3.
   - Voice: from the Voice Library, filtered to *French*, a young conversational or social-media voice. Avoid
     the narration and audiobook voices.
   - Settings: stability around 40 %, style low.
   - Generate one line at a time, regenerate any that sound off, and type the numbers out as above.
3. **CapCut's built-in French text-to-speech.** It's free, and it's the voice many French reels use, so the
   audience is used to it. Add each line as a text clip at its start time, apply *Text to speech* with a French
   voice, then hide or delete the text (the slides already show it).

## Putting it on the video

- **In an editor (CapCut, InShot, Instagram's own):** import `reel_fr.mp4` and place each recording at its
  *Starts* time. Optionally import `reel_fr.srt` as captions.
- **Or automatically:** name the recordings after the *File name* column (any audio format: `s1_0.m4a`,
  `s1_1.wav`, …), put them in one folder and run:

  ```
  python3 voiceover/assemble_reel.py voiceover/script_fr.json <that folder> reel_fr_voice.mp4
  ```

  It places each line at its cue, holds a slide on its last frame if a line runs long, and masters the voice to
  Instagram's loudness. It needs Python 3 with numpy, and ffmpeg.

## Rebuilding the slides

```
REEL_LANG=fr python3 <slide>.py     # been_there american france_chart rich_poor traits budget beach tshirt
python3 voiceover/assemble_reel.py voiceover/script_fr.json - reel_fr.mp4
```
