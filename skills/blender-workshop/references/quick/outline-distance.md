# The face line disappears as the camera pulls back

**Action:** Pause the same pose in the actual delivery camera and capture near and far at native pixels, not enlarged editor previews. Identify whether the missing feature is a silhouette, an interior mesh stroke, or a texture/alpha line. At the same far position compare the original against one change: a wider/simpler authored mark, or a padded/higher-contrast texture line.

**Pass:** The far mark remains legible without double lining, aliasing or popping in a short near→far→near sweep. Inspect lid and skin at native size. If the runtime has mesh LOD, disable it in a control capture to separate simplification from subpixel coverage; inspect mips/filtering for image lines. A thicker hull cannot restore an interior line lost in a texture.

**If it fails:** Check occlusion/z-fighting at the close pose, projected pixel width against the background, then LOD/alpha/mip settings. Keep full-size readability and distance policy separate. See [game budget](../game-assets.md#game-budget).
