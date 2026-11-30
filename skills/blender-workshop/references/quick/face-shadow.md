# Keep a graphic face shadow under art direction

**Action:** Paint a Non-Color UV threshold field for the original face; keep eyes/lashes and hair on separate materials. Transform the vector **face → designated key light** into the head-local basis. Use horizontal frontness to sweep the threshold, blend between opposing UV masks near the centerline, and mix your own lit/shadow palettes. Use an explicit overhead fallback. This is an authored effect, not a reconstructed Koikatsu shader or a cast shadow.

**Pass:** Lock the camera. Turn only the head under a fixed key, then restore the head and turn only the key. Both alter the mask; equal head/key rotation keeps the same local decision. The eye marks travel with the eye and the hair highlight follows the lock, not the screen. Check adjacent frames through the center at delivery size.

**If it pops:** Display the mask alone. Check the key sign/space, the UV mirror and side blend before widening the edge. See [controls and limits](../character-surfaces.md#face-shadow-controls).
