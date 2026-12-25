# Capturing versions

The two versions must differ only in the work itself. Any other difference gets judged as if it were the work.

For every kind:

- Use a command or script, saved in `<item>/capture.md`, never a capture by hand.
- Same file names in every version (`front.png`, not `front-v2.png`): a name can give away the new one.
- Include the size at which a person really sees the work. Add a closer view only if a person can get that close.
- Keep the long side under about 1500 px. A larger picture may be shrunk when the critic reads it, and small detail is lost. Split it into the same tiles in every version.
- No text, date, version or label inside the picture, nor in its metadata, where a date gives away the new one. For PNG: `magick in.png -strip -define png:exclude-chunks=date,time out.png`.

Before round 1, open every capture yourself. Nothing may hide the subject, and nothing around it may ask to be judged. Then run the command twice and compare the files (`magick compare -metric AE a.png b.png null:`): two captures of the same version must be identical, or the noise will be judged as change.

**Image and pixel art.** Real size, plus an integer nearest-neighbour enlargement for pixel art. Put it on the background where it is used. Transparent files: flatten them on that same background.

**3D model.** Same camera, lens, light, pose, frame of the animation, background and resolution. Front, three quarters, side and back, plus the view of the real use (the game camera). If it moves, take the same frames of the same animation. Render through the engine that ships it, off the user's screen.

**Screen and interface.** Same window size, device scale, theme, data, language and scroll position. One capture per state that matters: normal, focus, empty, error, long text. Turn animations off or wait for them to end. Freeze clocks and random data. Take the narrowest supported width too.
