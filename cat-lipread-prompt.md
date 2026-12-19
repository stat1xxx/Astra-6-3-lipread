# Cat lip-read prompt (GPT-6.3 Astra)

This is the prompt behind the street-cat video. It gives the model frames of a cat with no usable audio and gets back imagined subtitles that follow the cat's mouth.

## 1. Pull the frames

```bash
mkdir -p frames
ffmpeg -i cat.mp4 -vf fps=5 frames/%04d.jpg
```

5 frames per second is enough for a cat's mouth. Upload the frames in order.

## 2. The prompt

```
Analyze these sequential video frames of a cat with no usable audio.
1. Track mouth, jaw and whisker movement frame by frame
2. Mark every moment the mouth opens as a speech segment
3. Read body language for each segment: ears, tail, posture, eye contact
4. Write one short imagined line per segment that matches the mouth movement and the mood
5. Output it as subtitles with timestamps, one line per segment
```

Frame number divided by 5 gives the timestamp in seconds, which is the time format the model should use.

## 3. Sync the subtitles back onto the clip

Ask the model to output the subtitles as an `.srt` file, save it as `cat.srt`, then:

```bash
ffmpeg -i cat.mp4 -vf "subtitles=cat.srt:force_style='Fontsize=28,Bold=1,Outline=2'" -c:a copy cat_subtitled.mp4
```

## Tips

- Close-ups work best. The mouth has to be clearly visible.
- Angry or yelling cats give the funniest lines, because a wide-open mouth makes a clear segment.
- If the lines come out too long, add "max 5 words per line" to the prompt.

---

<sub>For entertainment. The dialogue is imagined by the model to match mouth movement and body language. Cats do not actually speak English.</sub>
