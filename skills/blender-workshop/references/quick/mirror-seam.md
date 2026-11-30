# Is the Mirror seam welded?

**Action:** Inspect the evaluated mesh, or apply Mirror to a disposable duplicate, not the source half. In Edit Mode use edge selection, deselect, then **Select → Select All by Trait → Non-Manifold** with **Boundaries** enabled. Check the seam, not unrelated intentional openings. Deselect and use **Select Linked** (`L` over a face, no delimiters) from one side.

**Pass:** A joined seam has two faces using each seam edge, so it is not selected as a boundary. Linked selection crosses the seam. Two coincident open halves can have **zero gap** and still show two overlapping sets of boundary edges and two separate islands. The source half is expected to be open.

**If it fails:** Check the local mirror plane or Mirror Object, enable **Merge**, and put only the matching seam vertices within its distance. **Clipping** is not a substitute for Merge. Retest on a fresh copy. See the [fixture and negative control](../modeling.md#mirror-seam-check).
