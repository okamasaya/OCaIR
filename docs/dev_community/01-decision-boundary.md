---
title: "When should a tiny OCR say \"I read it\"? I set the cutoff like experimental data"
published: false
description: "Measuring the spread of template distances raised confirmed readings from 66.3% to 77.9% with no wrong confirmations on synthetic images. Reusing the same cutoff to filter training data backfired."
tags: python, machinelearning, ocr, rust
series: "Digloq Development Notes"
ai_disclosure_level: some_ai
---

When an OCR tool prints an "8", nothing on the screen tells you whether to trust it. A wrong 8 looks exactly like a right one.

If the tool prints "?" when it is unsure, a person can fix it. So how similar does a glyph have to be before the tool may claim it was read? I tried to answer that the way I would treat a measurement: look at the spread first, then draw the line.

The short version:

- Moving the line to "mean + 1.5σ" raised correct confirmations from 66.3% to 77.9%, and wrong confirmations stayed at zero (synthetic images, digits-only setup).
- Using the same line to filter training data made the results worse.
- Porting the decision to Rust made it 49 times faster, but the whole operation only got 16% shorter.

## An OCR that ships unfinished on purpose

[Digloq](https://github.com/okamasaya/OCaIR) is a small offline tool that reads letters and digits appearing in a fixed place and a fixed font, such as a game screen or a form.

Images and results stay in memory. Nothing is saved unless the user saves it, and nothing is sent anywhere. Not having to worry about leaks is the main thing I want to offer.

The cost is that no user data ever reaches me, so I cannot improve the tool by training on a large collection. My first results were weaker than I had hoped. I turned the idea around: instead of finishing the tool before releasing it, **make it stop when it is likely to be wrong, and make each correction useful next time.**

That puts a lot of weight on one question: when should it stop?

## Reading is just comparing with templates

Each character is cut out, scaled to a 20×32 black-and-white glyph, and compared with stored templates:

{% katex %}
d=\frac{\text{differing pixels}}{640}+0.35\,|\text{difference in aspect ratio}|
{% endkatex %}

Let d1 be the distance to the closest character and d2 the distance to the runner-up. The tool confirms a character when both of these hold, and prints "?" otherwise:

- close enough: d1 ≤ 0.14
- not ambiguous: d2 − d1 ≥ 0.035

The 0.14 bothered me. Why not 0.15?

## Draw the line from the spread

In a particle physics analysis, you separate the signal you want from everything else by placing a cut on some measured quantity. Moving the cut changes how much signal you keep and how much background slips in. So before placing it, you measure how the signal is distributed.

A template distance can be treated the same way. This is the distribution for 8,667 correctly matched characters, from synthetic images in 10 fonts.

![Histogram of distances for correct candidates and for the letter O read as a digit, with vertical lines at the fixed limit 0.14 and at mean plus 1.5, 2 and 2.5 sigma](https://raw.githubusercontent.com/okamasaya/OCaIR/8ab3e914f3cb62b7a9054d0724fbe4d6e4af3a41/images/digloq/boundary-dist.png)

The mean is 0.099 and the standard deviation 0.035. The shape is close to a normal distribution: 93.3% of the characters fell within mean + 1.5σ, which is also what a normal distribution predicts.

Two things stand out.

The fixed limit of 0.14 is a little strict. It sits near mean + 1.2σ and turned about 13% of the correctly matched characters into "?".

And **the orange distribution overlaps the blue one**. Orange is the letter O being read as a digit. Distance alone cannot separate "0" from "O".

## More confirmed, still none wrong

I replaced the limit with "mean + kσ". The three values of k were chosen before the comparison: 1.5 for quality, 2 as a middle setting, 2.5 for rough work. For each font, the mean and standard deviation came from the other nine fonts, to imitate meeting a font for the first time.

An item counts as confirmed only if all four of its characters pass. I also added a rule for the letter O: keep an O template, and hold any character that is almost as close to it. That rule only makes sense where digits are the only possible input.

| Limit | Correct confirmations (of 1,500) | Wrong confirmations (of 2,400) |
| --- | ---: | ---: |
| fixed 0.14 | 995 (66.3%) | 0 |
| **mean + 1.5σ** | **1,168 (77.9%)** | **0** |
| mean + 2σ | 1,289 (85.9%) | 5 |
| mean + 2.5σ | 1,363 (90.9%) | 35 |

At 1.5σ the gain is 11.5 points, with a 95% interval of 7.3 to 15.9 from resampling whole fonts.

Without the O rule the picture changes. The fixed limit already makes 20 wrong confirmations, and 1.5σ makes 27. **Loosening the line is only safe when something else handles the look-alikes.**

![Wrong confirmations against correct confirmations as the limit moves. The curve with the letter O rule lies above and to the left of the curve without it](https://raw.githubusercontent.com/okamasaya/OCaIR/8ab3e914f3cb62b7a9054d0724fbe4d6e4af3a41/images/digloq/boundary-trade.png)

The plot separates the two roles. The error estimate chooses **where to stand on the curve**. The O rule moves **the curve itself**. The ranking of candidates never changed, so the tool did not get better at telling characters apart.

### There is nothing special about 1.5σ

On this data, simply fixing the limit at 0.15 or 0.16 also gives zero wrong confirmations and similar results. The value 0.151 has no meaning of its own.

What matters is that measuring the *other* fonts was enough to get there, without looking at the answers for the font being tested. If you borrow anything from this, borrow the procedure rather than the number.

### The line has an error bar too

If I treat all 8,667 characters as independent, the standard error of the 1.5σ line is 0.0007. If I treat the font as the unit, it is 0.0031, more than four times larger.

Characters from one font share the same quirks, and adding more of them does not average those quirks away. I have something closer to 10 independent measurements than 8,667. Even with no errors in 10 fonts, the share of fonts that would produce an error could be as high as 26% (95% upper bound).

## What failed: the same line on training data

Digloq grows when users correct it: the corrected glyphs become new templates. Some corrections will be wrong, so I tried rejecting any new template that was too far from the existing ones. The line had worked for confirming, and I expected it to improve the training data as well.

I mixed 5% wrong labels into the corrections and got this:

| Filter | Items read correctly on separate images, after 160 items |
| --- | ---: |
| reject beyond 1.5σ | 32.0% |
| reject beyond 2σ | 37.8% |
| reject beyond 2.5σ | 41.4% |
| **no filter** | **48.9%** |

The stricter the filter, the worse the result, even though it caught more than nine in ten of the wrong labels.

Most of what it threw away was correct. A glyph far from every template is suspicious, but it is also a shape the tool has not learned yet. **When confirming, avoid what is far away. When learning, that is where the information is.** One line could not do both jobs.

With no wrong labels at all, the score reaches 66.5%. So the next thing I want to try is asking "are you sure?" about distant corrections instead of discarding them. I have not measured that yet.

## Near the line, rounding matters

Once there is a line, some values land right next to it, and there even floating-point rounding has a say.

0.035 has no exact binary representation. I built 20,000 pairs whose margin is exactly 0.035, and 64-bit floats judged 38% of them to be below it. Those pairs were placed on the boundary on purpose, so this is not a real-world rate. In the published data, 10 of 9,564 characters landed exactly on it.

A bigger surprise came from the JavaScript and Python versions of the same glyph-cutting step. They disagreed on 149 of 1,500 images.

The cause was the order in which luminance values were truncated. All 600 black-on-white images agreed; only colored and noisy ones differed. I had only been comparing black-on-white images, so I had never seen it.

Matching the order makes the two versions agree. **It does not automatically make them more accurate.** In a separate run on another 1,500 images, the original Python version got 809 right and the version matched to JavaScript got 789. Agreement and correctness need separate tests. [Record of that run (in Japanese)](https://github.com/okamasaya/OCaIR/tree/8ab3e914f3cb62b7a9054d0724fbe4d6e4af3a41/lab/migration/20261228/rounding)

## Speed was not the reason for Rust

I am rebuilding the core in Rust so that it can run on PCs, tablets, and phones. Writing the same step in several languages invites the kind of disagreement above. I would rather have one implementation that everything calls.

The rule for the port is simple: **the working Python version is the reference, and a part moves to Rust only once Rust does the same job.** I compare every candidate's score as well as the decision. Over 20,000 random comparisons there were no mismatches.

I measured speed as well.

![Median time for 273 decisions: Python reference 5.14 ms, packed and batched NumPy 1.54 ms, Rust with 640 bytes per glyph 0.182 ms, Rust with 80 bytes per glyph 0.105 ms](https://raw.githubusercontent.com/okamasaya/OCaIR/8ab3e914f3cb62b7a9054d0724fbe4d6e4af3a41/images/digloq/boundary-speed.png)

The decision step is 49 times faster, but that number misleads on its own:

- 49 is 3.3 × 14.6, and the 3.3 comes from packing and batching the data while staying in Python.
- With image preparation and the screen update included, 4.92 ms became 4.12 ms, a 16% reduction.
- About 9% of the original time was the Python version computing the ranking twice.

Nobody can feel the difference between 5 ms and 4 ms. For this tool, the reason to use Rust is shipping the same decision to every device. So far I have only confirmed that on Linux.

## What I cannot claim yet

- The line was evaluated on synthetic images only, with templates and inputs in the same font. I have not tried the 1.5σ line on real screens.
- The 0.035 margin and the O rule were inherited from an earlier version. I have not confirmed that they were chosen independently of this data.
- "93% fall inside 1.5σ" is not the probability that an answer is right, and I do not plan to show it as one.
- Cutting out the glyphs has not moved to Rust yet.

Next I want to test the same line on real images I have not used so far, and on many more fonts.

## Try it

The error-evaluation screen is in [Digloq Lab 0.6](https://github.com/okamasaya/OCaIR/tree/main/lab/desktop) (Japanese interface). Unzip it, open the HTML file in Chrome or Edge, and you can change k and the O rule and watch the confirmed and wrong counts move. The Lab computes its line from all fonts together, so its counts at 1.5σ differ slightly from the table here.

The equations, the breakdowns, and the full list of failures are in a 4-page letter and a 7-page paper, in Japanese, along with the scripts. [Papers and scripts](https://github.com/okamasaya/OCaIR/tree/main/report)

If you have seen an OCR tool fail on a fixed screen, I would like to hear what turned into what, and in what situation. A description is enough; please don't send the image itself.
